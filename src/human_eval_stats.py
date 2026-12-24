"""Inter-Rater Reliability & Statistical Summary for the 80-Page Accessibility Human Rubric.

Computes for two independent human raters (`rater_a`, `rater_b`) across the 5 rubric criteria:
1. Mean ± SD per system & per criterion (1–5 Likert scale).
2. Exact agreement (%).
3. Unweighted Cohen's Kappa (κ).
4. Quadratic Weighted Cohen's Kappa (κ_w) — standard for ordinal 1–5 accessibility ratings.

Usage:
    python src/human_eval_stats.py --self_test
    python src/human_eval_stats.py --audit_json outputs/metrics/accessibility_audit_80pages.json
"""

import argparse
import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

CRITERIA = [
    "ocr_faithfulness",
    "counting_spatial_accuracy",
    "logical_reading_order",
    "non_spoiling_groundedness",
    "tts_listenability",
]


def mean_std(vals: List[float]) -> Tuple[float, float]:
    if not vals:
        return 0.0, 0.0
    m = sum(vals) / len(vals)
    var = sum((x - m) ** 2 for x in vals) / max(len(vals) - 1, 1)
    return round(m, 3), round(math.sqrt(var), 3)


def cohen_kappa(a: List[int], b: List[int], weighted: bool = False, min_r: int = 1, max_r: int = 5) -> float:
    """Exact unweighted or quadratic-weighted Cohen's Kappa over ordinal ratings [min_r..max_r]."""
    assert len(a) == len(b) and len(a) > 0
    n = len(a)
    k = max_r - min_r + 1
    O = [[0.0] * k for _ in range(k)]
    ha = [0.0] * k
    hb = [0.0] * k
    for x, y in zip(a, b):
        i, j = x - min_r, y - min_r
        O[i][j] += 1.0
        ha[i] += 1.0
        hb[j] += 1.0

    E = [[(ha[i] * hb[j]) / n for j in range(k)] for i in range(k)]
    if not weighted:
        po = sum(O[i][i] for i in range(k)) / n
        pe = sum(E[i][i] for i in range(k)) / n
    else:
        denom_w = float((k - 1) ** 2)
        num = 0.0
        den = 0.0
        for i in range(k):
            for j in range(k):
                w = ((i - j) ** 2) / denom_w
                num += w * O[i][j]
                den += w * E[i][j]
        return round(1.0 - (num / den), 4) if den > 0 else 1.0

    return round((po - pe) / (1.0 - pe), 4) if (1.0 - pe) > 0 else 1.0


def run_self_test() -> None:
    a = [5, 4, 4, 3, 5, 2, 4, 5, 3, 4]
    b = [5, 4, 5, 3, 5, 2, 3, 5, 3, 4]
    k_u = cohen_kappa(a, b, weighted=False)
    k_w = cohen_kappa(a, b, weighted=True)
    exact = round(100.0 * sum(x == y for x, y in zip(a, b)) / len(a), 1)
    assert k_w > k_u > 0.5, f"Unexpected kappa values: {k_u}, {k_w}"
    print(f"[SELF-TEST PASS] exact={exact}% | kappa={k_u} | quadratic_weighted_kappa={k_w}")


def analyze_audit(audit_path: Path) -> Dict:
    data = json.loads(audit_path.read_text(encoding="utf-8"))
    items = data if isinstance(data, list) else data.get("pages", data.get("items", []))
    by_crit_a: Dict[str, List[int]] = {c: [] for c in CRITERIA}
    by_crit_b: Dict[str, List[int]] = {c: [] for c in CRITERIA}
    filled = 0

    for item in items:
        ra = item.get("scores_rater_a") or item.get("rater_a") or {}
        rb = item.get("scores_rater_b") or item.get("rater_b") or {}
        any_here = False
        for c in CRITERIA:
            va, vb = ra.get(c), rb.get(c)
            if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                by_crit_a[c].append(int(va))
                by_crit_b[c].append(int(vb))
                any_here = True
        if any_here:
            filled += 1

    if filled == 0:
        return {
            "audit_file": str(audit_path),
            "total_records": len(items),
            "paired_rated_records": 0,
            "status": "awaiting_human_ratings",
            "instructions": (
                "Add integer 1..5 ratings under `scores_rater_a` and `scores_rater_b` for keys: "
                + ", ".join(CRITERIA)
            ),
        }

    summary = {"total_records": len(items), "paired_rated_records": filled, "criteria": {}}
    all_a, all_b = [], []
    for c in CRITERIA:
        a, b = by_crit_a[c], by_crit_b[c]
        if not a:
            continue
        all_a.extend(a)
        all_b.extend(b)
        combined = [(x + y) / 2.0 for x, y in zip(a, b)]
        m, sd = mean_std(combined)
        summary["criteria"][c] = {
            "n": len(a),
            "mean": m,
            "sd": sd,
            "exact_agreement_pct": round(100.0 * sum(x == y for x, y in zip(a, b)) / len(a), 1),
            "cohen_kappa": cohen_kappa(a, b, weighted=False),
            "quadratic_weighted_kappa": cohen_kappa(a, b, weighted=True),
        }
    if all_a:
        m, sd = mean_std([(x + y) / 2.0 for x, y in zip(all_a, all_b)])
        summary["overall"] = {
            "n_ratings": len(all_a),
            "mean": m,
            "sd": sd,
            "cohen_kappa": cohen_kappa(all_a, all_b, weighted=False),
            "quadratic_weighted_kappa": cohen_kappa(all_a, all_b, weighted=True),
        }
    return summary


def main():
    parser = argparse.ArgumentParser(description="Compute Human Evaluation Mean±SD and Cohen's Kappa.")
    parser.add_argument("--audit_json", type=str, default="outputs/metrics/accessibility_audit_80pages.json")
    parser.add_argument("--out_json", type=str, default="outputs/metrics/human_eval_kappa_report.json")
    parser.add_argument("--self_test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return

    root = Path(__file__).resolve().parents[1]
    res = analyze_audit(root / args.audit_json)
    out = root / args.out_json
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
