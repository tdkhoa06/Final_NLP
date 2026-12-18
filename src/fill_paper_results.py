"""Auto-populate ACL Short Paper LaTeX macros and print Markdown tables from evaluation_report.json.

Usage:
    python src/fill_paper_results.py --eval_report outputs/metrics/evaluation_report.json
"""

import argparse
import json
import re
from pathlib import Path


MACRO_MAP = {
    "baseline_lowres_336": {
        "short": ("BOneShortB", "BOneShortR", "BOneShortC", "BOneShortBS"),
        "detail": ("BOneDetB", "BOneDetR", "BOneDetC", "BOneDetBS", "BOneDetNum", "BOneDetQ"),
    },
    "baseline_zeroshot_dyn": {
        "short": ("BTwoShortB", "BTwoShortR", "BTwoShortC", "BTwoShortBS"),
        "detail": ("BTwoDetB", "BTwoDetR", "BTwoDetC", "BTwoDetBS", "BTwoDetNum", "BTwoDetQ"),
    },
    "ablation_lora_generic": {
        "short": ("AblShortB", "AblShortR", "AblShortC", "AblShortBS"),
        "detail": ("AblDetB", "AblDetR", "AblDetC", "AblDetBS", "AblDetNum", "AblDetQ"),
    },
    "proposed_unconditioned": {
        "short": ("PropUShortB", "PropUShortR", "PropUShortC", "PropUShortBS"),
        "detail": ("PropUDetB", "PropUDetR", "PropUDetC", "PropUDetBS", "PropUDetNum", "PropUDetQ"),
    },
    "proposed_controlled": {
        "detail": ("PropCDetB", "PropCDetR", "PropCDetC", "PropCDetBS", "PropCDetNum", "PropCDetQ"),
    },
}


def fmt(val, decimals=2):
    if val is None:
        return "--"
    return f"{float(val):.{decimals}f}"


def replace_macro(tex: str, macro_name: str, value: str) -> str:
    pattern = rf"(\\newcommand\{{\\{macro_name}\}}\{{)[^}}]*(\}})"
    return re.sub(pattern, rf"\g<1>{value}\g<2>", tex)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--eval_report", type=str, required=True)
    parser.add_argument("--tex_path", type=str, default="report_acl/main.tex")
    args = parser.parse_args()

    with open(args.eval_report, "r", encoding="utf-8") as f:
        rep = json.load(f)

    tex_path = Path(args.tex_path)
    tex = tex_path.read_text(encoding="utf-8")

    print("\n=== SUMMARY FOR SLIDES & ACL PAPER ===")
    for mode, m_spec in MACRO_MAP.items():
        if mode not in rep:
            print(f"[SKIP] {mode} not in evaluation_report.json")
            continue
        r_mode = rep[mode]

        if "short" in m_spec:
            s = r_mode["overall_short"]
            b_m, r_m, c_m, bs_m = m_spec["short"]
            bs_val = fmt(s.get("bertscore_f1"), 2) if s.get("bertscore_f1") is not None else "--"
            tex = replace_macro(tex, b_m, fmt(s["bleu4"], 2))
            tex = replace_macro(tex, r_m, fmt(s["rougeL"], 2))
            tex = replace_macro(tex, c_m, fmt(s["ciderD"], 3))
            tex = replace_macro(tex, bs_m, bs_val)
            print(
                f"[{mode}][SHORT ] BLEU-4={s['bleu4']:.2f} | ROUGE-L={s['rougeL']:.2f} | "
                f"CIDEr-D={s['ciderD']:.3f} | BERT-F1={bs_val} | Words={s['avg_pred_words']}"
            )

        if "detail" in m_spec:
            d = r_mode["overall_detail"]
            b_m, r_m, c_m, bs_m, num_m, q_m = m_spec["detail"]
            bs_val = fmt(d.get("bertscore_f1"), 2) if d.get("bertscore_f1") is not None else "--"
            tex = replace_macro(tex, b_m, fmt(d["bleu4"], 2))
            tex = replace_macro(tex, r_m, fmt(d["rougeL"], 2))
            tex = replace_macro(tex, c_m, fmt(d["ciderD"], 3))
            tex = replace_macro(tex, bs_m, bs_val)
            tex = replace_macro(tex, num_m, fmt(d["numeric_recall_pct"], 1))
            tex = replace_macro(tex, q_m, fmt(d["question_preservation_pct"], 1))
            print(
                f"[{mode}][DETAIL] BLEU-4={d['bleu4']:.2f} | ROUGE-L={d['rougeL']:.2f} | "
                f"CIDEr-D={d['ciderD']:.3f} | BERT-F1={bs_val} | NumRec={d['numeric_recall_pct']:.1f}% | "
                f"Q-Keep={d['question_preservation_pct']:.1f}% | Words={d['avg_pred_words']}"
            )

    tex_path.write_text(tex, encoding="utf-8")
    print(f"\n[DONE] Updated LaTeX macros in {tex_path}")


if __name__ == "__main__":
    main()
