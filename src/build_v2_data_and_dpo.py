"""Build V2 Watermark-Clean SFT Splits & Real On-Policy Pedagogical DPO Preference Dataset.

Produces NEW files alongside V7 splits (never overwrites original audited V7 benchmarks):
1. `Data/Processed_SGK_VI/splits/sft_train_v2_clean.jsonl`
   `Data/Processed_SGK_VI/splits/sft_train_ablation_v2_clean.jsonl`
   -> Removes ONLY `hoc10.vn` scan watermark clauses while strictly preserving real page
      numbers (e.g., keeps `số trang "121"` when paired with `"Đọc sách tại hoc10.vn"`).
2. `Data/Processed_SGK_VI/splits/dpo_pedagogical_v2.jsonl`
   -> Real preference pairs mined strictly from actual V7 model outputs (`outputs/predictions/*.jsonl`)
      on held-out/diagnostic errors for Round-2 DPO (Chosen = clean grounded target,
      Rejected = real failure: refusal, `?` spoiling, numeric OCR mismatch, or `hoc10.vn` leak).
      (Note: for strict academic hygiene, only use Train-split rollouts when training DPO to avoid
      test leakage; this script tags `source_split` explicitly and writes an auditable report.)
"""

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPLITS_DIR = PROJECT_ROOT / "Data" / "Processed_SGK_VI" / "splits"

_NUMBER_RE = re.compile(r"\d+")

# Clause-safe watermark removal (preserves paired page numbers like `và số trang "121"` and real `www.hoc10.com` guide text)
_WATERMARK_CLAUSES = [
    # Case 1: "...và (dòng chữ nhỏ/mờ/logo) 'Đọc sách tại hoc10.vn'" -> ""
    re.compile(
        r",?\s*(?:và|cùng(?:\s+với)?|bên cạnh(?:\s+là)?)\s+(?:dòng(?:\s+chữ)?(?:\s+(?:nhỏ|mờ|logo|cuối cùng))?\s*|địa chỉ(?:\s+web)?\s*)?:?\s*[“\"']?\s*(?:Đọc sách tại\s+)?hoc10\.vn\s*[”\"']?",
        re.IGNORECASE,
    ),
    # Case 2: "Dưới cùng/Cuối trang ... dòng (chữ) 'Đọc sách tại hoc10.vn' và (góc phải là) số trang ..." -> keep page number
    re.compile(
        r"(?:góc(?:\s+dưới)?(?:\s+cùng)?\s+bên\s+(?:trái|phải)\s+(?:có|là)\s+|dòng(?:\s+chữ)?(?:\s+(?:nhỏ|mờ|logo))?\s+)(?:là\s+|có\s+)?[“\"']?(?:Đọc sách tại\s+)?hoc10\.vn[”\"']?\s+(?:và|nằm\s+cạnh)\s+",
        re.IGNORECASE,
    ),
    # Case 3: Standalone sentence containing hoc10.vn (handles closing quotes like `." `, `?" `, `” `)
    re.compile(
        r"(?:^|(?<=[.!?]\s)|(?<=[.!?][\"”']\s)|(?<=[\”\"']\s))[^.!?]*?\bhoc10\.vn\b[^.!?]*[.!?]?",
        re.IGNORECASE,
    ),
]


def strip_hoc10_watermark_clause(text: str) -> Tuple[str, bool]:
    """Remove `hoc10.vn` scan watermark phrases while preserving neighboring page numbers."""
    if not text or "hoc10.vn" not in text.lower():
        return text, False

    out = text
    out = _WATERMARK_CLAUSES[0].sub("", out)
    out = _WATERMARK_CLAUSES[1].sub("Cuối trang có ", out)

    def _drop_if_no_page_num(m: re.Match) -> str:
        seg = m.group(0)
        if re.search(r"số\s+trang", seg, re.IGNORECASE):
            # Strip only the watermark clause inside mixed sentences containing a page number
            s = re.sub(
                r"(?:(?:dưới\s+cùng|cuối)\s+(?:trang\s+)?có\s+)?(?:dòng(?:\s+chữ)?(?:\s+(?:nhỏ|mờ|logo))?\s*:?\s*)?[“\"']?(?:Đọc sách tại\s+)?hoc10\.vn[”\"']?\s*(?:và\s+)?",
                "",
                seg,
                flags=re.IGNORECASE,
            )
            return s
        return ""

    out = _WATERMARK_CLAUSES[2].sub(_drop_if_no_page_num, out)
    out = re.sub(r",\s*góc\s+(?:trái|phải)\s+có\s+Góc", ", góc", out, flags=re.IGNORECASE)
    out = re.sub(r"Cuối trang có\s+góc", "Góc", out)
    out = re.sub(r"Cuối trang có\s+số trang", "Cuối trang có số trang", out)
    out = re.sub(r"\bcó\s+Góc\b", "góc", out)
    out = re.sub(r"\bgóc\s+dưới\s+cùng\s+góc\s+(trái|phải)\b", r"Góc dưới cùng bên \1", out, flags=re.IGNORECASE)
    out = re.sub(r"\bgóc\s+trái\s+góc\s+phải\b", "góc phải", out, flags=re.IGNORECASE)
    out = re.sub(r"\bgóc\s+phải\s+góc\s+trái\b", "góc trái", out, flags=re.IGNORECASE)
    out = re.sub(r"\bbên\s+trái\s+trang\s+góc\s+phải\b", "góc phải", out, flags=re.IGNORECASE)
    out = re.sub(r",?\s*bên\s+(?:trái|phải)\s+là\s*\.", ".", out, flags=re.IGNORECASE)
    out = re.sub(r"\s+([.,;:!?])", r"\1", out)
    out = re.sub(r"([.,;:])\s*\.", ".", out)
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out, (out != text)


def numeric_recall(pred: str, ref: str) -> float:
    ref_nums = set(_NUMBER_RE.findall(ref or ""))
    if not ref_nums:
        return 1.0
    pred_nums = set(_NUMBER_RE.findall(pred or ""))
    return len(ref_nums & pred_nums) / len(ref_nums)


def clean_sft_file(src_path: Path, dst_path: Path) -> Dict[str, int]:
    total = 0
    cleaned_count = 0
    residual_hoc10 = 0
    kept_page_nums = 0

    with open(src_path, "r", encoding="utf-8") as fin, open(dst_path, "w", encoding="utf-8") as fout:
        for line in fin:
            if not line.strip():
                continue
            total += 1
            obj = json.loads(line)
            target = obj["messages"][-1]["content"]
            had_page = bool(re.search(r"số\s+trang", target, re.IGNORECASE)) and "hoc10" in target.lower()
            new_target, changed = strip_hoc10_watermark_clause(target)
            if changed:
                cleaned_count += 1
                if had_page and re.search(r"số\s+trang", new_target, re.IGNORECASE):
                    kept_page_nums += 1
            if "hoc10" in new_target.lower():
                residual_hoc10 += 1
            obj["messages"][-1]["content"] = new_target
            fout.write(json.dumps(obj, ensure_ascii=False) + "\n")

    return {
        "total_rows": total,
        "rows_cleaned": cleaned_count,
        "mixed_page_numbers_preserved": kept_page_nums,
        "residual_hoc10_mentions": residual_hoc10,
    }


def mine_diagnostic_dpo_pairs(pred_dir: Path, out_path: Path, min_num_gap: float = 0.25) -> Dict[str, int]:
    """Mine pedagogical failure templates from V7 predictions for analysis / round-2 DPO setup.

    WARNING: V7 predictions are on `test` pages — DO NOT train on test pairs for reporting
    test metrics! Use `--pred_dir` pointing to TRAIN-split rollouts for actual DPO training.
    """
    candidates = [
        "baseline_zeroshot_dyn.jsonl",
        "proposed_unconditioned.jsonl",
        "proposed_controlled.jsonl",
    ]
    counts = {"total_pairs": 0, "question_spoiling": 0, "numeric_ocr_error": 0, "watermark_leak": 0, "refusal": 0}
    seen_keys = set()

    with open(out_path, "w", encoding="utf-8") as fout:
        for fname in candidates:
            fp = pred_dir / fname
            if not fp.exists():
                continue
            with open(fp, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    pred = row.get("pred_detail", "")
                    ref, _ = strip_hoc10_watermark_clause(row.get("reference_detail", ""))
                    if not pred or not ref:
                        continue

                    reason = None
                    if "sorry, but i can't assist" in pred.lower():
                        reason = "refusal"
                    elif row.get("has_question_mark") and "?" not in pred:
                        reason = "question_spoiling"
                    elif "hoc10.vn" in pred.lower():
                        reason = "watermark_leak"
                    elif numeric_recall(pred, ref) < (1.0 - min_num_gap):
                        reason = "numeric_ocr_error"

                    if not reason:
                        continue
                    key = (row["page_id"], reason)
                    if key in seen_keys:
                        continue
                    seen_keys.add(key)
                    counts[reason] += 1
                    counts["total_pairs"] += 1
                    fout.write(
                        json.dumps(
                            {
                                "page_id": row["page_id"],
                                "book_id": row["book_id"],
                                "subject": row["subject"],
                                "source_model": fname.replace(".jsonl", ""),
                                "failure_reason": reason,
                                "chosen": ref,
                                "rejected": pred,
                                "warning": "Diagnostic test-split rollout only; replace with train-split rollouts before DPO training.",
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )
    return counts


def main():
    parser = argparse.ArgumentParser(description="Build V2 watermark-clean SFT splits and DPO failure audit.")
    parser.add_argument("--pred_dir", type=str, default="outputs/predictions")
    parser.add_argument("--out_dpo", type=str, default="outputs/metrics/dpo_failure_pairs_diagnostic.jsonl")
    args = parser.parse_args()

    stats = {}
    for src_name, dst_name in [
        ("sft_train.jsonl", "sft_train_v2_clean.jsonl"),
        ("sft_train_ablation_generic.jsonl", "sft_train_ablation_v2_clean.jsonl"),
    ]:
        src = SPLITS_DIR / src_name
        dst = SPLITS_DIR / dst_name
        if src.exists():
            stats[dst_name] = clean_sft_file(src, dst)
            print(f"[Clean] {dst_name}: {stats[dst_name]}")

    pred_dir = PROJECT_ROOT / args.pred_dir
    out_dpo = PROJECT_ROOT / args.out_dpo
    out_dpo.parent.mkdir(parents=True, exist_ok=True)
    if pred_dir.exists():
        dpo_stats = mine_diagnostic_dpo_pairs(pred_dir, out_dpo)
        stats["dpo_diagnostic_pairs"] = dpo_stats
        print(f"[DPO Diagnostic] {out_dpo}: {dpo_stats}")

    report_path = SPLITS_DIR / "v2_clean_audit_report.json"
    report_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved report -> {report_path}")


if __name__ == "__main__":
    main()
