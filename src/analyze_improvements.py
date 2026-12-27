"""Rigorous Gain-Attribution & Statistical Significance Analysis (CPU-only, reproducible).

Computes on the exact 468 unseen test pages across all 9 configurations (B1-B3, A1, M1/M1-C, M2/M2-C/M2-CG):
  1. Numeric OCR Precision, Recall, and F1 (exposes recall inflation via verbose rambling in B3)
  2. Verbosity / Length-Ratio statistics (mean, median, IQR, % pages > 1.5x or > 2.0x reference)
  3. Screen-reader pollution rates (Markdown syntax ** / --- / ###, meta-chatter, hoc10.vn leaks)
  4. Paired Bootstrap significance tests (B=10,000 resamples, seed=42) on key deltas (BLEU-4, ROUGE-L, NumF1)

Outputs: outputs/metrics/bonus_gain_attribution.json
"""

from collections import Counter
import json
from pathlib import Path
import re
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "outputs" / "metrics" / "bonus_gain_attribution.json"

NUM_RE = re.compile(r"\d+(?:[.,/]\d+)*")
MD_RE = re.compile(r"\*\*|###|##|^---|\n---|\n-\s", re.M)
META_RE = re.compile(r"dưới đây là mô tả|dưới đây là nội dung|tôi sẽ mô tả|sau đây là mô tả", re.I)
WM_RE = re.compile(r"hoc10\.vn", re.I)
REFUSAL_RE = re.compile(r"sorry,?\s*(?:but\s*)?i\s*can't|i cannot assist", re.I)


def extract_nums(text: str) -> Counter:
    return Counter(NUM_RE.findall(text or ""))


def sentence_bleu_like(pred: str, ref: str) -> float:
    # Fast per-page smoothed unigram..4-gram precision*BP proxy for paired bootstrap
    p = (pred or "").lower().split()
    r = (ref or "").lower().split()
    if not p or not r:
        return 0.0
    bp = 1.0 if len(p) >= len(r) else np.exp(1.0 - len(r) / len(p))
    logs = 0.0
    for n in range(1, 5):
        if len(p) < n or len(r) < n:
            logs += np.log(1e-3)
            continue
        pc = Counter(tuple(p[i:i + n]) for i in range(len(p) - n + 1))
        rc = Counter(tuple(r[i:i + n]) for i in range(len(r) - n + 1))
        hit = sum((pc & rc).values())
        tot = sum(pc.values())
        prec = (hit + 1.0) / (tot + 1.0) if n > 1 else (hit / tot if tot else 0.0)
        logs += np.log(max(prec, 1e-6))
    return float(100.0 * bp * np.exp(logs / 4.0))


def lcs_f1(pred: str, ref: str) -> float:
    p = (pred or "").lower().split()
    r = (ref or "").lower().split()
    if not p or not r:
        return 0.0
    try:
        from rouge_score import rouge_scorer
        if not hasattr(lcs_f1, "_scorer"):
            lcs_f1._scorer = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=False)
        return float(100.0 * lcs_f1._scorer.score(" ".join(r), " ".join(p))["rougeL"].fmeasure)
    except Exception:
        import difflib
        sm = difflib.SequenceMatcher(None, r, p, autojunk=False)
        matches = sum(block.size for block in sm.get_matching_blocks())
        prec, rec = matches / len(p), matches / len(r)
        return float(100.0 * 2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0


def load_rows(path: Path):
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return {r["page_id"]: r for r in rows}


def analyze_system(by_id: dict, page_ids: list[str], use_clean_ref: bool = False):
    wm_clean_re = re.compile(r"[^.!?]*?(?:đọc sách tại\s+)?(?:www\.)?hoc10\.vn[^.!?]*[.!?]?", re.I)
    tp = fp = fn = 0
    num_p_list, num_r_list, num_f1_list = [], [], []
    lr_list, pred_w_list = [], []
    md_cnt = meta_cnt = wm_cnt = ref_cnt = 0
    rouge_list, b4_list = [], []

    for pid in page_ids:
        row = by_id[pid]
        pred = row.get("pred_detail", "") or ""
        ref = row.get("reference_detail", "") or ""
        if use_clean_ref:
            ref = re.sub(r"\s{2,}", " ", wm_clean_re.sub(" ", ref)).strip()

        if MD_RE.search(pred):
            md_cnt += 1
        if META_RE.search(pred):
            meta_cnt += 1
        if WM_RE.search(pred):
            wm_cnt += 1
        if REFUSAL_RE.search(pred):
            ref_cnt += 1

        pw = len(pred.split())
        rw = max(1, len(ref.split()))
        pred_w_list.append(pw)
        lr_list.append(pw / rw)

        cp, cr = extract_nums(pred), extract_nums(ref)
        hit = sum((cp & cr).values())
        sp, sr = sum(cp.values()), sum(cr.values())
        tp += hit; fp += (sp - hit); fn += (sr - hit)
        if sr > 0:
            r_i = hit / sr
            p_i = hit / sp if sp > 0 else 0.0
            f_i = 2 * p_i * r_i / (p_i + r_i) if (p_i + r_i) > 0 else 0.0
            num_r_list.append(100.0 * r_i)
            num_p_list.append(100.0 * p_i)
            num_f1_list.append(100.0 * f_i)
        else:
            num_r_list.append(np.nan)
            num_p_list.append(np.nan)
            num_f1_list.append(np.nan)

        rouge_list.append(lcs_f1(pred, ref))
        b4_list.append(sentence_bleu_like(pred, ref))

    micro_p = 100.0 * tp / (tp + fp) if (tp + fp) else 0.0
    micro_r = 100.0 * tp / (tp + fn) if (tp + fn) else 0.0
    micro_f1 = 2 * micro_p * micro_r / (micro_p + micro_r) if (micro_p + micro_r) else 0.0
    lr_arr = np.array(lr_list)
    return {
        "stats": {
            "n_pages": len(page_ids),
            "avg_pred_words": round(float(np.mean(pred_w_list)), 1),
            "median_lr": round(float(np.median(lr_arr)), 3),
            "mean_lr": round(float(np.mean(lr_arr)), 3),
            "p75_lr": round(float(np.percentile(lr_arr, 75)), 3),
            "pct_gt_1_5x": round(100.0 * float(np.mean(lr_arr > 1.5)), 1),
            "pct_gt_2_0x": round(100.0 * float(np.mean(lr_arr > 2.0)), 1),
            "pct_lt_0_5x": round(100.0 * float(np.mean(lr_arr < 0.5)), 1),
            "num_precision_micro": round(micro_p, 2),
            "num_recall_micro": round(micro_r, 2),
            "num_f1_micro": round(micro_f1, 2),
            "num_tp": int(tp), "num_fp": int(fp), "num_fn": int(fn),
            "markdown_pages": md_cnt,
            "markdown_pct": round(100.0 * md_cnt / len(page_ids), 1),
            "meta_chatter_pages": meta_cnt,
            "watermark_pages": wm_cnt,
            "refusal_pages": ref_cnt,
            "mean_page_rougeL": round(float(np.mean(rouge_list)), 2),
            "mean_page_bleu4": round(float(np.mean(b4_list)), 2),
        },
        "arrays": {
            "rougeL": np.array(rouge_list),
            "bleu4": np.array(b4_list),
            "num_f1": np.array(num_f1_list),
            "num_prec": np.array(num_p_list),
            "num_rec": np.array(num_r_list),
        },
    }


def paired_bootstrap(a: np.ndarray, b: np.ndarray, n_boot: int = 10000, seed: int = 42):
    mask = ~np.isnan(a) & ~np.isnan(b)
    diff = a[mask] - b[mask]
    obs = float(np.mean(diff))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(diff), size=(n_boot, len(diff)))
    means = diff[idx].mean(axis=1)
    ci_lo, ci_hi = float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))
    # Two-sided sign/bootstrap p-value (exact >=1/(B+1) resolution)
    p_le = float((np.sum(means <= 0) + 1) / (n_boot + 1))
    p_ge = float((np.sum(means >= 0) + 1) / (n_boot + 1))
    p_val = min(1.0, 2.0 * min(p_le, p_ge))
    return {"delta": round(obs, 2), "ci95": [round(ci_lo, 2), round(ci_hi, 2)], "p_value": p_val, "n_pairs": int(len(diff))}


def main():
    files = {
        "B1": ROOT / "outputs/predictions/baseline_lowres_336.jsonl",
        "B2": ROOT / "outputs/predictions/baseline_zeroshot_dyn.jsonl",
        "B3": ROOT / "outputs/b3_qwen3vl4b_zs/predictions/b3_qwen3vl4b_zeroshot_dyn.jsonl",
        "A1": ROOT / "outputs/predictions/ablation_lora_generic.jsonl",
        "M1": ROOT / "outputs/predictions/proposed_unconditioned.jsonl",
        "M1-C": ROOT / "outputs/predictions/proposed_controlled.jsonl",
        "M2": ROOT / "outputs/predictions/v2_proposed_unconditioned.jsonl",
        "M2-C": ROOT / "outputs/predictions/v2_proposed_controlled.jsonl",
        "M2-CG": ROOT / "outputs/predictions/v2_proposed_controlled_smart.jsonl",
    }
    loaded = {k: load_rows(p) for k, p in files.items() if p.exists()}
    common_ids = sorted(set.intersection(*(set(v.keys()) for v in loaded.values())))
    print(f"Loaded {len(loaded)} systems | Common unseen test pages: {len(common_ids)}")

    res = {}
    print("\n=== NUMERIC PRECISION / RECALL / F1 & VERBOSITY / POLLUTION (DETAIL, N=468) ===")
    for k in files:
        if k not in loaded:
            continue
        r = analyze_system(loaded[k], common_ids)
        res[k] = r
        s = r["stats"]
        print(
            f"{k:6s} | W={s['avg_pred_words']:5.1f} medLR={s['median_lr']:.2f} >1.5x={s['pct_gt_1_5x']:4.1f}% "
            f"| Num P/R/F1={s['num_precision_micro']:5.1f} / {s['num_recall_micro']:5.1f} / {s['num_f1_micro']:5.1f}% "
            f"| MD={s['markdown_pages']:3d} ({s['markdown_pct']:4.1f}%) meta={s['meta_chatter_pages']:3d} wm={s['watermark_pages']:3d}"
        )

    pairs = [
        ("B2_vs_B1_dyn_res", "B2", "B1"),
        ("M1C_vs_A1_multigran", "M1-C", "A1"),
        ("M2C_vs_B3_finetune_same_4B", "M2-C", "B3"),
        ("M2C_vs_M2_conditioning", "M2-C", "M2"),
        ("M2C_vs_M1C_gen2_upgrade", "M2-C", "M1-C"),
        ("M2CG_vs_B3_full_pipeline", "M2-CG", "B3"),
    ]
    sig = {}
    print("\n=== PAIRED BOOTSTRAP SIGNIFICANCE (B=10,000, seed=42) ===")
    for name, hi, lo in pairs:
        sig[name] = {
            "page_rougeL": paired_bootstrap(res[hi]["arrays"]["rougeL"], res[lo]["arrays"]["rougeL"]),
            "page_bleu4": paired_bootstrap(res[hi]["arrays"]["bleu4"], res[lo]["arrays"]["bleu4"]),
            "page_num_f1": paired_bootstrap(res[hi]["arrays"]["num_f1"], res[lo]["arrays"]["num_f1"]),
            "page_num_prec": paired_bootstrap(res[hi]["arrays"]["num_prec"], res[lo]["arrays"]["num_prec"]),
        }
        rl, nf, np_ = sig[name]["page_rougeL"], sig[name]["page_num_f1"], sig[name]["page_num_prec"]
        print(f"{name:28s} | dR-L={rl['delta']:+6.2f} {rl['ci95']} p={rl['p_value']:.4g} | dNumF1={nf['delta']:+6.2f} {nf['ci95']} p={nf['p_value']:.4g} | dNumP={np_['delta']:+6.2f}")

    # Clean-Ref Smart Guard paired check
    m2c_cln = analyze_system(loaded["M2-C"], common_ids, use_clean_ref=True)
    m2cg_cln = analyze_system(loaded["M2-CG"], common_ids, use_clean_ref=True)
    sig["M2CG_vs_M2C_clean_ref"] = {
        "page_rougeL": paired_bootstrap(m2cg_cln["arrays"]["rougeL"], m2c_cln["arrays"]["rougeL"]),
        "page_num_f1": paired_bootstrap(m2cg_cln["arrays"]["num_f1"], m2c_cln["arrays"]["num_f1"]),
    }

    payload = {
        "n_pages": len(common_ids),
        "systems": {k: v["stats"] for k, v in res.items()},
        "paired_bootstrap_10k": sig,
        "clean_ref_smart_guard_num_f1": {
            "M2-C": m2c_cln["stats"]["num_f1_micro"],
            "M2-CG": m2cg_cln["stats"]["num_f1_micro"],
        },
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved -> {OUT_JSON}")


if __name__ == "__main__":
    main()
