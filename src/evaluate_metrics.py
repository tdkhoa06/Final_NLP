"""Scientific Evaluation Suite for Vietnamese Textbook Image Captioning.

Implements:
1. BLEU-4 (Papineni et al., ACL 2002) — corpus-level with smoothing & Vietnamese punctuation tokenization.
2. ROUGE-L F1 (Lin, 2004) — exact Longest Common Subsequence over Vietnamese tokens.
3. CIDEr-D (Vedantam et al., CVPR 2015) — exact TF-IDF n-gram (n=1..4) cosine similarity with
   Gaussian length penalty (sigma=6.0), scaled x100 for standard table readability (or x10).
4. BERTScore-F1 (Zhang et al., ICLR 2020) — optional contextual semantic similarity via `xlm-roberta-base`.
5. Pedagogical Domain Diagnostics:
   - Numeric/Symbol Recall (crucial for Math exercises & page numbers).
   - Non-Spoiling Question Preservation Rate on pages containing `?` exercises.
   - Mean Word Length & Length Ratio (Pred / Ref).
6. Paired Bootstrap 95% Confidence Intervals (B=1,000 resamples) + Slice-Based Subject Breakdown.
"""

import argparse
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple


TOKEN_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)
NUMBER_RE = re.compile(r"\d+")


def tokenize_vi(text: str) -> List[str]:
    """Unicode-aware Vietnamese syllable & punctuation tokenizer."""
    return TOKEN_RE.findall((text or "").lower().strip())


def extract_ngrams(tokens: List[str], n: int) -> Counter:
    if len(tokens) < n:
        return Counter()
    return Counter(tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1))


def compute_corpus_bleu4(preds: List[List[str]], refs: List[List[str]]) -> float:
    """Exact Corpus BLEU-4 (Papineni et al., 2002) with Chen & Cherry add-epsilon smoothing, 0-100 scale."""
    clipped_counts = [0.0, 0.0, 0.0, 0.0]
    total_counts = [0.0, 0.0, 0.0, 0.0]
    pred_len = 0
    ref_len = 0

    for p_toks, r_toks in zip(preds, refs):
        pred_len += len(p_toks)
        ref_len += len(r_toks)
        for n in range(1, 5):
            p_ng = extract_ngrams(p_toks, n)
            r_ng = extract_ngrams(r_toks, n)
            total_counts[n - 1] += sum(p_ng.values())
            for ng, cnt in p_ng.items():
                clipped_counts[n - 1] += min(cnt, r_ng.get(ng, 0))

    if pred_len == 0:
        return 0.0

    precisions = []
    for n in range(4):
        if total_counts[n] == 0:
            precisions.append(1e-9)
        elif clipped_counts[n] == 0:
            precisions.append(0.1 / total_counts[n])
        else:
            precisions.append(clipped_counts[n] / total_counts[n])

    bp = 1.0 if pred_len > ref_len else math.exp(1.0 - (ref_len / max(pred_len, 1)))
    log_avg = sum(math.log(p) for p in precisions) / 4.0
    return 100.0 * bp * math.exp(log_avg)


def lcs_length(a: List[str], b: List[str]) -> int:
    """Space-optimized O(min(N,M)) Longest Common Subsequence length."""
    if not a or not b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    prev = [0] * (len(b) + 1)
    for x in a:
        curr = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if x == y:
                curr[j] = prev[j - 1] + 1
            else:
                curr[j] = prev[j] if prev[j] >= curr[j - 1] else curr[j - 1]
        prev = curr
    return prev[-1]


def compute_rouge_l_per_sample(preds: List[List[str]], refs: List[List[str]]) -> List[float]:
    """Sentence/Page-level ROUGE-L F1 (0-100 scale)."""
    scores = []
    for p_toks, r_toks in zip(preds, refs):
        if not p_toks or not r_toks:
            scores.append(0.0)
            continue
        lcs = lcs_length(p_toks, r_toks)
        if lcs == 0:
            scores.append(0.0)
            continue
        prec = lcs / len(p_toks)
        rec = lcs / len(r_toks)
        f1 = (2.0 * prec * rec) / (prec + rec)
        scores.append(100.0 * f1)
    return scores


def compute_cider_d_per_sample(
    preds: List[List[str]],
    refs: List[List[str]],
    sigma: Optional[float] = 6.0,
    relative_sigma: Optional[float] = None,
) -> List[float]:
    """Exact CIDEr-D (Vedantam et al., CVPR 2015) over n=1..4 with corpus IDF & length penalty.

    - Default `sigma=6.0`: original Vedantam et al. Gaussian penalty (designed for short MS-COCO captions).
    - `sigma=None` and `relative_sigma=None`: unpenalized CIDEr cosine similarity (useful long-form diagnostic).
    - `relative_sigma=0.25`: length-proportional Gaussian penalty `exp(-(Δlen / ref_len)^2 / (2*rel_sigma^2))`.

    Returns standard 0-10 scale CIDEr-D scores (multiply by 10 as defined in Vedantam et al. Sec. 2.1).
    """
    num_docs = max(len(refs), 1)
    log_ndocs = math.log(float(num_docs) + 1.0)

    # Precompute reference document frequencies across corpus for n=1..4
    doc_freqs = [Counter() for _ in range(4)]
    ref_ngrams_all = []
    for r_toks in refs:
        r_ngs = []
        for n in range(1, 5):
            ng = extract_ngrams(r_toks, n)
            r_ngs.append(ng)
            for k in ng.keys():
                doc_freqs[n - 1][k] += 1
        ref_ngrams_all.append(r_ngs)

    sample_scores = []
    for idx, (p_toks, r_toks) in enumerate(zip(preds, refs)):
        len_diff = len(p_toks) - len(r_toks)
        if relative_sigma is not None and relative_sigma > 0:
            rel_diff = len_diff / max(float(len(r_toks)), 1.0)
            gaussian_penalty = math.exp(-(rel_diff * rel_diff) / (2.0 * relative_sigma * relative_sigma))
        elif sigma is not None and sigma > 0:
            gaussian_penalty = math.exp(-(len_diff * len_diff) / (2.0 * sigma * sigma))
        else:
            gaussian_penalty = 1.0

        n_sims = []
        for n in range(1, 5):
            p_ng = extract_ngrams(p_toks, n)
            r_ng = ref_ngrams_all[idx][n - 1]
            if not p_ng or not r_ng:
                n_sims.append(0.0)
                continue

            df_map = doc_freqs[n - 1]
            dot = 0.0
            norm_p = 0.0
            norm_r = 0.0

            p_total = float(sum(p_ng.values()))
            r_total = float(sum(r_ng.values()))

            for k, r_cnt in r_ng.items():
                idf = max(0.0, log_ndocs - math.log(float(df_map.get(k, 1)) + 1.0))
                w_r = (r_cnt / r_total) * idf
                norm_r += w_r * w_r

                if k in p_ng:
                    clipped_p = min(p_ng[k], r_cnt)
                    w_p_clip = (clipped_p / p_total) * idf
                    dot += w_p_clip * w_r

            for k, p_cnt in p_ng.items():
                idf = max(0.0, log_ndocs - math.log(float(df_map.get(k, 1)) + 1.0))
                w_p = (p_cnt / p_total) * idf
                norm_p += w_p * w_p

            denom = math.sqrt(norm_p) * math.sqrt(norm_r)
            sim = (dot / denom) * gaussian_penalty if denom > 1e-12 else 0.0
            n_sims.append(sim)

        # Standard CIDEr-D scale factor = 10.0
        sample_scores.append(10.0 * (sum(n_sims) / 4.0))
    return sample_scores


def compute_numeric_recall(pred_texts: List[str], ref_texts: List[str]) -> float:
    """Percentage of ground-truth numbers (page numbers, exercise indices, quantities) recalled."""
    hit, total = 0, 0
    for p, r in zip(pred_texts, ref_texts):
        r_nums = Counter(NUMBER_RE.findall(r))
        if not r_nums:
            continue
        p_nums = Counter(NUMBER_RE.findall(p))
        for num_str, cnt in r_nums.items():
            total += cnt
            hit += min(cnt, p_nums.get(num_str, 0))
    return round(100.0 * hit / max(total, 1), 2)


def compute_question_preservation(pred_texts: List[str], ref_texts: List[str]) -> float:
    """Rate at which pages with fill-in-the-blank/questions explicitly preserve '?' or blank cues."""
    cue_re = re.compile(r"(\?|chấm hỏi|dấu hỏi|ô trống|điền số|chỗ trống)", re.IGNORECASE)
    eligible, preserved = 0, 0
    for p, r in zip(pred_texts, ref_texts):
        if "?" in r:
            eligible += 1
            if cue_re.search(p):
                preserved += 1
    return round(100.0 * preserved / max(eligible, 1), 2)


def bootstrap_ci(
    preds_tok: List[List[str]],
    refs_tok: List[List[str]],
    rouge_per_sample: List[float],
    cider_per_sample: List[float],
    n_boot: int = 1000,
    seed: int = 42,
) -> Dict[str, Tuple[float, float]]:
    """95% Bootstrap Confidence Intervals across B=1,000 resamples."""
    rng = random.Random(seed)
    n = len(preds_tok)
    b_bleu, b_rouge, b_cider = [], [], []
    for _ in range(n_boot):
        idxs = [rng.randrange(n) for _ in range(n)]
        b_bleu.append(
            compute_corpus_bleu4([preds_tok[i] for i in idxs], [refs_tok[i] for i in idxs])
        )
        b_rouge.append(sum(rouge_per_sample[i] for i in idxs) / n)
        b_cider.append(sum(cider_per_sample[i] for i in idxs) / n)

    def pct_interval(arr: List[float]) -> Tuple[float, float]:
        arr_s = sorted(arr)
        lo = arr_s[int(0.025 * len(arr_s))]
        hi = arr_s[int(0.975 * len(arr_s))]
        return (round(lo, 2), round(hi, 2))

    return {
        "bleu4_ci95": pct_interval(b_bleu),
        "rougeL_ci95": pct_interval(b_rouge),
        "ciderD_ci95": pct_interval(b_cider),
    }


def evaluate_subset(
    pred_texts: List[str],
    ref_texts: List[str],
    run_bertscore: bool = False,
    n_boot: int = 1000,
    cider_sigma: float = 6.0,
) -> Dict:
    preds_tok = [tokenize_vi(t) for t in pred_texts]
    refs_tok = [tokenize_vi(t) for t in ref_texts]

    bleu4 = compute_corpus_bleu4(preds_tok, refs_tok)
    rouge_list = compute_rouge_l_per_sample(preds_tok, refs_tok)
    cider_list = compute_cider_d_per_sample(preds_tok, refs_tok, sigma=cider_sigma)
    cider_nopen_list = compute_cider_d_per_sample(preds_tok, refs_tok, sigma=None)
    cider_rel_list = compute_cider_d_per_sample(preds_tok, refs_tok, sigma=None, relative_sigma=0.25)

    avg_pred_words = sum(len(t.split()) for t in pred_texts) / max(len(pred_texts), 1)
    avg_ref_words = sum(len(t.split()) for t in ref_texts) / max(len(ref_texts), 1)

    res = {
        "count": len(pred_texts),
        "bleu4": round(bleu4, 2),
        "rougeL": round(sum(rouge_list) / max(len(rouge_list), 1), 2),
        "ciderD": round(sum(cider_list) / max(len(cider_list), 1), 3),
        "cider_no_penalty": round(sum(cider_nopen_list) / max(len(cider_nopen_list), 1), 3),
        "cider_rel_penalty_025": round(sum(cider_rel_list) / max(len(cider_rel_list), 1), 3),
        "numeric_recall_pct": compute_numeric_recall(pred_texts, ref_texts),
        "question_preservation_pct": compute_question_preservation(pred_texts, ref_texts),
        "avg_pred_words": round(avg_pred_words, 1),
        "avg_ref_words": round(avg_ref_words, 1),
        "length_ratio": round(avg_pred_words / max(avg_ref_words, 1e-6), 3),
    }

    if n_boot > 0 and len(pred_texts) >= 10:
        res.update(
            bootstrap_ci(preds_tok, refs_tok, rouge_list, cider_list, n_boot=n_boot)
        )

    if run_bertscore:
        try:
            from bert_score import score as bert_score_fn

            P, R, F1 = bert_score_fn(
                pred_texts,
                ref_texts,
                model_type="xlm-roberta-base",
                lang="vi",
                verbose=False,
            )
            res["bertscore_f1"] = round(float(F1.mean().item()) * 100.0, 2)
        except Exception as exc:
            res["bertscore_error"] = str(exc)

    return res


def validate_prediction_rows(
    rows: List[Dict],
    pred_jsonl: Path,
    expected_count: Optional[int] = 468,
    expected_page_ids: Optional[set] = None,
    allow_empty: bool = False,
) -> set:
    """Strictly validate prediction completeness & ID integrity before scoring.

    Prevents incomplete resumed runs, duplicate page_ids, missing/empty predictions,
    or mismatched evaluation subsets from silently entering metric tables.
    """
    if not rows:
        raise ValueError(f"[VALIDATION FAIL] {pred_jsonl}: file has 0 rows.")

    required_keys = ("page_id", "pred_short", "pred_detail", "reference_short", "reference_detail")
    page_ids = []
    for i, r in enumerate(rows, 1):
        for k in required_keys:
            if k not in r or r[k] is None:
                raise ValueError(f"[VALIDATION FAIL] {pred_jsonl} row {i}: missing or null key '{k}'.")
        pid = str(r["page_id"]).strip()
        if not pid:
            raise ValueError(f"[VALIDATION FAIL] {pred_jsonl} row {i}: empty page_id.")
        if not allow_empty:
            for k in ("pred_short", "pred_detail", "reference_short", "reference_detail"):
                if not str(r[k]).strip():
                    raise ValueError(f"[VALIDATION FAIL] {pred_jsonl} ({pid}): empty '{k}'.")
        page_ids.append(pid)

    dups = [pid for pid, cnt in Counter(page_ids).items() if cnt > 1]
    if dups:
        raise ValueError(f"[VALIDATION FAIL] {pred_jsonl}: {len(dups)} duplicate page_id(s), e.g. {dups[:5]}.")

    pid_set = set(page_ids)
    if expected_count is not None and len(rows) != expected_count:
        raise ValueError(
            f"[VALIDATION FAIL] {pred_jsonl}: expected {expected_count} rows, got {len(rows)}."
        )
    if expected_page_ids is not None and pid_set != expected_page_ids:
        missing = sorted(expected_page_ids - pid_set)
        extra = sorted(pid_set - expected_page_ids)
        raise ValueError(
            f"[VALIDATION FAIL] {pred_jsonl}: page_id mismatch "
            f"(missing={len(missing)} {missing[:3]}, extra={len(extra)} {extra[:3]})."
        )
    return pid_set


def evaluate_prediction_file(
    pred_jsonl: Path,
    run_bertscore: bool = False,
    n_boot: int = 1000,
    expected_count: Optional[int] = 468,
    expected_page_ids: Optional[set] = None,
    cider_sigma: float = 6.0,
    allow_empty: bool = False,
) -> Dict:
    rows = []
    with open(pred_jsonl, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))

    pid_set = validate_prediction_rows(
        rows,
        pred_jsonl,
        expected_count=expected_count,
        expected_page_ids=expected_page_ids,
        allow_empty=allow_empty,
    )

    exp_mode = rows[0]["exp_mode"] if rows else pred_jsonl.stem

    short_metrics = evaluate_subset(
        [r["pred_short"] for r in rows],
        [r["reference_short"] for r in rows],
        run_bertscore=run_bertscore,
        n_boot=n_boot,
        cider_sigma=cider_sigma,
    )
    detail_metrics = evaluate_subset(
        [r["pred_detail"] for r in rows],
        [r["reference_detail"] for r in rows],
        run_bertscore=run_bertscore,
        n_boot=n_boot,
        cider_sigma=cider_sigma,
    )

    # Slice-based breakdown across the 4 Test Subjects (Toán, Tiếng Việt, TN&XH, Đạo đức)
    by_subject = defaultdict(list)
    for r in rows:
        by_subject[r["subject"]].append(r)

    subject_slices = {}
    for subj, sub_rows in sorted(by_subject.items()):
        subject_slices[subj] = {
            "short": evaluate_subset(
                [r["pred_short"] for r in sub_rows],
                [r["reference_short"] for r in sub_rows],
                run_bertscore=False,
                n_boot=0,
                cider_sigma=cider_sigma,
            ),
            "detail": evaluate_subset(
                [r["pred_detail"] for r in sub_rows],
                [r["reference_detail"] for r in sub_rows],
                run_bertscore=False,
                n_boot=0,
                cider_sigma=cider_sigma,
            ),
        }

    # Operational efficiency stats
    avg_lat_short = sum(r.get("latency_short_sec", 0.0) for r in rows) / max(len(rows), 1)
    avg_lat_detail = sum(r.get("latency_detail_sec", 0.0) for r in rows) / max(len(rows), 1)
    avg_vis_tok = sum(r.get("visual_tokens", 0) for r in rows) / max(len(rows), 1)

    return {
        "exp_mode": exp_mode,
        "num_test_pages": len(rows),
        "validated_page_ids_count": len(pid_set),
        "cider_sigma": cider_sigma,
        "operational": {
            "avg_visual_tokens": round(avg_vis_tok, 1),
            "avg_latency_short_sec": round(avg_lat_short, 3),
            "avg_latency_detail_sec": round(avg_lat_detail, 3),
        },
        "overall_short": short_metrics,
        "overall_detail": detail_metrics,
        "by_subject": subject_slices,
    }


def export_stratified_human_and_llm_audit_sheet(
    pred_files: List[Path], output_json: Path, per_book: int = 20, seed: int = 42
):
    """Build an 80-page stratified Accessibility Evaluation sheet (20 pages x 4 test books)
    with the 5-criterion 1-5 Rubric grounded in Zheng et al. (NeurIPS 2023) & Gurari et al. (2020).
    """
    loaded = {}
    for pf in pred_files:
        with open(pf, "r", encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
            if rows:
                mode_key = rows[0]["exp_mode"]
                if mode_key in loaded:
                    mode_key = pf.stem
                loaded[mode_key] = {r["page_id"]: r for r in rows}

    if not loaded:
        return

    first_mode = next(iter(loaded.values()))
    by_book = defaultdict(list)
    for pid, r in first_mode.items():
        by_book[r["book_id"]].append(pid)

    rng = random.Random(seed)
    selected_ids = []
    for bk, pids in sorted(by_book.items()):
        pids_sorted = sorted(pids)
        rng.shuffle(pids_sorted)
        selected_ids.extend(sorted(pids_sorted[:per_book]))

    rubric_definition = {
        "scale": "1 (Severely flawed) to 5 (Excellent / Ready for blind learners)",
        "criteria": {
            "1_ocr_faithfulness": "Accuracy of Vietnamese text, diacritics, numbers, and symbols.",
            "2_counting_and_spatial": "Accuracy of object counts and spatial positions (top/bottom/left/right).",
            "3_logical_reading_order": "Coherent sequential reading flow without jumping across exercises.",
            "4_non_spoiling_groundedness": "Zero hallucinated objects AND never fills/spoils answers inside '?' blanks.",
            "5_tts_listenability": "Natural Vietnamese prose suitable for screen-reader / TTS audio playback.",
        },
    }

    audit_items = []
    for pid in selected_ids:
        ref_row = first_mode[pid]
        entry = {
            "page_id": pid,
            "book_id": ref_row["book_id"],
            "subject": ref_row["subject"],
            "grade": ref_row["grade"],
            "reference_short": ref_row["reference_short"],
            "reference_detail": ref_row["reference_detail"],
            "systems": {},
        }
        for mode_name, map_rows in loaded.items():
            if pid in map_rows:
                entry["systems"][mode_name] = {
                    "pred_short": map_rows[pid]["pred_short"],
                    "pred_detail": map_rows[pid]["pred_detail"],
                    "scores_1_to_5": {
                        "1_ocr_faithfulness": None,
                        "2_counting_and_spatial": None,
                        "3_logical_reading_order": None,
                        "4_non_spoiling_groundedness": None,
                        "5_tts_listenability": None,
                    },
                }
        audit_items.append(entry)

    output_json.parent.mkdir(parents=True, exist_ok=True)
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(
            {"rubric": rubric_definition, "num_pages": len(audit_items), "items": audit_items},
            f,
            ensure_ascii=False,
            indent=2,
        )


def parse_args():
    parser = argparse.ArgumentParser(description="Evaluate Vietnamese Textbook Image Captioning Predictions")
    parser.add_argument("--pred_files", nargs="+", required=True, help="One or more prediction .jsonl files")
    parser.add_argument("--output_report", type=str, default="outputs/metrics/evaluation_report.json")
    parser.add_argument("--audit_sheet", type=str, default="outputs/metrics/accessibility_audit_80pages.json")
    parser.add_argument("--run_bertscore", action="store_true", default=False)
    parser.add_argument("--n_boot", type=int, default=1000)
    parser.add_argument("--expected_count", type=int, default=468, help="Expected unique test pages (set 0 to disable)")
    parser.add_argument("--expected_ids_jsonl", type=str, default="", help="Optional reference split JSONL (e.g. test_meta.jsonl)")
    parser.add_argument("--cider_sigma", type=float, default=6.0, help="CIDEr-D Gaussian penalty sigma (default 6.0 per Vedantam et al.)")
    parser.add_argument("--allow_empty", action="store_true", default=False, help="Allow empty prediction strings")
    return parser.parse_args()


def main():
    args = parse_args()
    pred_paths = [Path(p) for p in args.pred_files]
    expected_count = args.expected_count if args.expected_count and args.expected_count > 0 else None
    reference_ids: Optional[set] = None
    if args.expected_ids_jsonl:
        ref_path = Path(args.expected_ids_jsonl)
        reference_ids = {
            str(obj.get("page_id") or obj["id"]).strip()
            for line in ref_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
            for obj in [json.loads(line)]
        }
        print(f"[VALIDATION] Loaded {len(reference_ids)} expected page_ids from {ref_path}")

    all_reports = {}
    print("\n================ QUANTITATIVE SUMMARY ================")
    for pf in pred_paths:
        rep = evaluate_prediction_file(
            pf,
            run_bertscore=args.run_bertscore,
            n_boot=args.n_boot,
            expected_count=expected_count,
            expected_page_ids=reference_ids,
            cider_sigma=args.cider_sigma,
            allow_empty=args.allow_empty,
        )
        # Lock cross-model page_id alignment to the first validated file if no reference JSONL given
        if reference_ids is None:
            with open(pf, "r", encoding="utf-8") as f:
                reference_ids = {str(json.loads(line)["page_id"]).strip() for line in f if line.strip()}
        mode = rep["exp_mode"]
        if mode in all_reports:
            mode = pf.stem
            rep["exp_mode"] = mode
        all_reports[mode] = rep
        s = rep["overall_short"]
        d = rep["overall_detail"]
        print(
            f"[{mode}] (VALIDATED N={rep['num_test_pages']} pages | VisTokens={rep['operational']['avg_visual_tokens']})"
        )
        print(
            f"  SHORT : BLEU-4={s['bleu4']:.2f} | ROUGE-L={s['rougeL']:.2f} | CIDEr-D={s['ciderD']:.3f} "
            f"(no-pen={s['cider_no_penalty']:.3f}) | AvgWords={s['avg_pred_words']}"
        )
        print(
            f"  DETAIL: BLEU-4={d['bleu4']:.2f} | ROUGE-L={d['rougeL']:.2f} | CIDEr-D={d['ciderD']:.3f} "
            f"(rel0.25={d['cider_rel_penalty_025']:.3f}, no-pen={d['cider_no_penalty']:.3f}) | "
            f"NumRec={d['numeric_recall_pct']}% | Q-Keep={d['question_preservation_pct']}% | AvgWords={d['avg_pred_words']}"
        )

    out_rep = Path(args.output_report)
    out_rep.parent.mkdir(parents=True, exist_ok=True)
    with open(out_rep, "w", encoding="utf-8") as f:
        json.dump(all_reports, f, ensure_ascii=False, indent=2)

    export_stratified_human_and_llm_audit_sheet(pred_paths, Path(args.audit_sheet))
    print(f"\nSaved full metrics report -> {out_rep}")
    print(f"Saved 80-page Accessibility Rubric sheet -> {args.audit_sheet}")


if __name__ == "__main__":
    main()
