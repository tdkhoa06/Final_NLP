"""Secondary Clean-Reference Evaluation Audit (non-destructive).

Computes metrics against a watermark-stripped copy of `reference_detail` (removing `hoc10.vn`
boilerplate) alongside raw reference scores to quantify how much of the minor post-Guard dip
stems solely from uncleaned scan watermarks inside raw test references.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import re
from src.evaluate_metrics import evaluate_subset


_WM_CLAUSE_RE = re.compile(r"[^.!?]*?(?:đọc sách tại\s+)?(?:www\.)?hoc10\.vn[^.!?]*[.!?]?", re.IGNORECASE)


def _clean_ref(text: str) -> str:
    # Remove only hoc10.vn watermark sentences while preserving trailing page numbers like "trang 83"
    cleaned = _WM_CLAUSE_RE.sub(" ", text or "")
    return re.sub(r"\s{2,}", " ", cleaned).strip()


def main():
    out = {}
    files = [
        ("V7_2B_controlled_raw", ROOT / "outputs/predictions/proposed_controlled.jsonl"),
        ("V7_2B_controlled_smart", ROOT / "outputs/predictions/proposed_controlled_smart.jsonl"),
        ("V2_4B_unconditioned_raw", ROOT / "outputs/predictions/v2_proposed_unconditioned.jsonl"),
        ("V2_4B_controlled_raw", ROOT / "outputs/predictions/v2_proposed_controlled.jsonl"),
        ("V2_4B_controlled_smart", ROOT / "outputs/predictions/v2_proposed_controlled_smart.jsonl"),
    ]
    print("=== RAW vs CLEAN-REF (hoc10.vn stripped from ref copy only) ===")
    for name, path in files:
        if not path.exists():
            continue
        rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        preds = [r["pred_detail"] for r in rows]
        raw_refs = [r["reference_detail"] for r in rows]
        clean_refs = [_clean_ref(r["reference_detail"]) for r in rows]
        m_raw = evaluate_subset(preds, raw_refs, run_bertscore=False, n_boot=0)
        m_cln = evaluate_subset(preds, clean_refs, run_bertscore=False, n_boot=0)
        out[name] = {"raw_ref": m_raw, "clean_ref": m_cln}
        print(
            f"{name:26s} | RAW: B-4={m_raw['bleu4']:.2f} R-L={m_raw['rougeL']:.2f} CIDEr={m_raw['ciderD']:.3f} Num={m_raw['numeric_recall_pct']:.2f}% Q={m_raw['question_preservation_pct']:.2f}% "
            f"| CLEAN: B-4={m_cln['bleu4']:.2f} R-L={m_cln['rougeL']:.2f} CIDEr={m_cln['ciderD']:.3f} Num={m_cln['numeric_recall_pct']:.2f}% Q={m_cln['question_preservation_pct']:.2f}%"
        )

    out_path = ROOT / "outputs/metrics/clean_ref_secondary_audit.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved -> {out_path}")


if __name__ == "__main__":
    main()
