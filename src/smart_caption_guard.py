"""Smart Pedagogical Caption Guard & Quality Auditor for Vietnamese Elementary Textbooks.

Applies principled, context-gated, zero-leakage post-processing & rule verification
on top of ANY VLM output (V7 Qwen2-VL-2B, V2 Qwen3-VL-4B, or V3 Hybrid) before
displaying to learners or synthesizing audio via VieNeu-TTS v3 Turbo (48 kHz):

1. Watermark & Print-Noise Filtering (keeps only pedagogically necessary content):
   - Removes `hoc10.vn` scan watermark clauses while preserving real page numbers (`số trang "121"`).
   - Strips redundant Markdown symbols (`**`, `###`, orphan `|`, stray trailing fragments).
2. Context-Gated Vietnamese Math/Textbook Diacritic Sanity Repair:
   - Fixes `"Số lợn"` -> `"Số lớn"` ONLY inside math comparison contexts mentioning `"số bé"` / `"gấp mấy lần"`
     (NEVER touches real animals like `"Một con lợn cân nặng 40 kg"`!).
   - Fixes `"gặp mấy lần"` -> `"gấp mấy lần"` in comparison questions.
   - Fixes `"quảng đường"` -> `"quãng đường"` in distance contexts (`km`, `dài`, `m`).
   - Fixes `"bài tập"` / `"ki-lô-mét"` minor spacing (`"Tuần19"` -> `"Tuần 19"`).
3. Pedagogical Compliance & Completeness Quality Gate (0–100 score):
   - Checks (a) no refusal, (b) no watermark leak, (c) non-spoiling `?` / `ô trống` preservation,
     (d) completeness (no truncation / repetition 4-gram loop), (e) granularity length fit.
   - Flags any page that needs human review or VLM retry with higher visual resolution.
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.build_v2_data_and_dpo import strip_hoc10_watermark_clause

_REFUSAL_RE = re.compile(r"sorry,?\s*(?:but\s*)?i\s*can'?t\s*assist|i\s*cannot\s*assist", re.IGNORECASE)
_WORD_RE = re.compile(r"\w+", re.UNICODE)


_CONSEC_LOOP_RE = re.compile(
    r"((?:\b[\wÀ-ỹ]+(?:[,;:]?\s+|$)){2,10}?)(?:\s*\1){2,}",
    re.IGNORECASE,
)


def collapse_repetition_loops(text: str) -> Tuple[str, bool]:
    """Collapse short AND long (2..45-word) consecutive VLM greedy repetition loops + dangling tails.

    Catches both tight loops (`nồi đựng dầu` x100) and long alternating cycles
    (`"Cây bọ xanh lá xanh đậm", "Cây bọ xanh lá xanh nhạt"` x50; `khớp cổ, ...` x33).
    """
    orig = text
    # Pass 1: regex for tight 2..12-token repeating spans (preserves text after non-terminal loops)
    out = _CONSEC_LOOP_RE.sub(r"\1", text)

    # Pass 2: general token-level long-cycle detector (period L = 2..45 words repeated >= 3x consecutively)
    # Match exact character spans using token offsets so punctuation & diacritics stay intact.
    matches = list(re.finditer(r"[\wÀ-ỹ]+", out))
    toks = [m.group(0).lower() for m in matches]
    n = len(toks)
    cut_char = None
    if n >= 12:
        for i in range(n - 5):
            # Try cycle lengths from short to long; skip trivial single-word filler
            max_L = min(45, (n - i) // 3)
            for L in range(2, max_L + 1):
                pat = toks[i : i + L]
                if toks[i + L : i + 2 * L] == pat and toks[i + 2 * L : i + 3 * L] == pat:
                    # Keep the first clean cycle; cut starting at the 2nd repeat
                    cut_char = matches[i + L].start()
                    break
            if cut_char is not None:
                break
    if cut_char is not None:
        head = out[:cut_char].rstrip(" ,;:-→\"“”'")
        # Snap cleanly back to the last complete sentence or close cleanly if we have enough context
        if head and head[-1] not in ".!?\"”)]":
            head += "."
        out = head

    out = re.sub(r"\s{2,}", " ", out).strip()
    return out, (out != orig)


def trim_dangling_tail(text: str) -> Tuple[str, bool]:
    """If an output was truncated mid-sentence (`...một căn phòng có bàn`), snap back to last complete sentence."""
    s = (text or "").strip()
    if len(s.split()) < 60:
        return s, False
    if s and s[-1] in ".!?\"”)]":
        return s, False
    # Look for last sentence terminator in the final 35% of the text
    cut_search_start = int(len(s) * 0.55)
    m_all = list(re.finditer(r'[.!?](?:["”\)\]]+)?(?=\s|$)', s[cut_search_start:]))
    if m_all:
        end_pos = cut_search_start + m_all[-1].end()
        return s[:end_pos].strip(), True
    return s, False


def detect_ngram_loop(text: str, n: int = 5, max_repeats: int = 4) -> bool:
    """Detect REAL consecutive greedy VLM decoding loops (2..45-word cycles repeated >= 3x)."""
    if _CONSEC_LOOP_RE.search(text or ""):
        return True
    toks = _WORD_RE.findall((text or "").lower())
    total = len(toks)
    if total >= 12:
        for i in range(total - 5):
            max_L = min(45, (total - i) // 3)
            for L in range(2, max_L + 1):
                if toks[i : i + L] == toks[i + L : i + 2 * L] == toks[i + 2 * L : i + 3 * L]:
                    return True
    if total < 20:
        return False
    cnt = Counter(tuple(toks[i : i + n]) for i in range(total - n + 1))
    return (cnt.most_common(1)[0][1] if cnt else 0) >= 12


def smart_clean_caption(text: str, granularity: str = "detail") -> Tuple[str, List[str]]:
    """Apply principled, context-gated cleaning & return `(cleaned_text, applied_rules)`."""
    applied: List[str] = []
    out = (text or "").strip()
    if not out:
        return out, applied

    # 1. Strip Markdown / orphan formatting artifacts
    no_md = re.sub(r"\*\*|###|##|`", "", out)
    no_md = re.sub(r"\s{2,}", " ", no_md).strip()
    if no_md != out:
        out = no_md
        applied.append("strip_markdown")

    # 2. Clause-safe `hoc10.vn` watermark stripping (preserves paired page numbers)
    cleaned_wm, wm_changed = strip_hoc10_watermark_clause(out)
    if wm_changed:
        out = cleaned_wm
        applied.append("strip_hoc10_watermark")

    # 3. Missing space between Vietnamese label and digits (`"Tuần19"` -> `"Tuần 19"`)
    fixed_sp = re.sub(r"\b(Tuần|Bài|Câu|Trang|Lớp|Mục|Phần|Bước|Tập|Số)(\d+)\b", r"\1 \2", out)
    if fixed_sp != out:
        out = fixed_sp
        applied.append("fix_label_digit_space")

    # 4. Context-gated math comparison typo fixes (strictly preserves real animal `"con lợn"`!)
    low = out.lower()
    is_math_cmp = ("số bé" in low) or ("mấy lần" in low) or ("bao nhiêu đơn vị" in low)
    if is_math_cmp:
        f1 = re.sub(r"\bSố lợn\b", "Số lớn", out)
        f1 = re.sub(r"\bsố lợn\b", "số lớn", f1)
        if f1 != out:
            out = f1
            applied.append("fix_so_lon_math_ctx")
        f2 = re.sub(r"\b([Gg])ặp mấy lần\b", r"\1ấp mấy lần", out)
        if f2 != out:
            out = f2
            applied.append("fix_gap_may_lan")
        f3 = re.sub(r"\blớn hơn\s+số\s+bé\b", "lớn hơn số bé", out, flags=re.IGNORECASE)
        out = f3

    # 5. Context-gated distance phrasing (`"quảng đường"` -> `"quãng đường"` when km/m/dài present)
    if re.search(r"\b(?:km|ki-lô-mét|dài|nhà|đường đi)\b", low):
        f4 = re.sub(r"\b([Qq])uảng đường\b", r"\1uãng đường", out)
        if f4 != out:
            out = f4
            applied.append("fix_quang_duong")

    # 6. Auto-collapse consecutive short AND long (2..45w) greedy VLM repetition loops
    dedup_loop, loop_fixed = collapse_repetition_loops(out)
    if loop_fixed:
        out = dedup_loop
        applied.append("collapse_repetition_loop")

    # 6b. For DETAIL outputs truncated mid-sentence by max_new_tokens, snap cleanly to last complete sentence
    if granularity == "detail":
        snapped, was_snapped = trim_dangling_tail(out)
        if was_snapped:
            out = snapped
            applied.append("trim_truncated_tail")

    # 7. Strip duplicate trailing pipe or broken spaces before punctuation
    cleaned_tail = re.sub(r"\s*\|\s*$", "", out)
    cleaned_tail = re.sub(r"\s+([.,;:!?])", r"\1", cleaned_tail)
    cleaned_tail = re.sub(r"\s{2,}", " ", cleaned_tail).strip()
    if cleaned_tail != out:
        out = cleaned_tail
        applied.append("cleanup_punctuation")

    # 7. For SHORT overview, keep output crisp if model accidentally produced excessive prose
    if granularity == "short":
        sents = re.split(r"(?<=[.!?])\s+", out)
        if len(sents) > 4:
            out = " ".join(sents[:3]).strip()
            applied.append("cap_short_3_sentences")

    return out, applied


def audit_caption_quality(
    cleaned_text: str,
    granularity: str = "detail",
    expects_question_mark: bool = False,
) -> Dict:
    """Compute transparent 0–100 accessibility compliance score & issue flags."""
    issues: List[str] = []
    score = 100
    words = cleaned_text.split()
    n_words = len(words)

    is_refusal = bool(_REFUSAL_RE.search(cleaned_text))
    if is_refusal:
        issues.append("refusal")
        score -= 60

    has_wm = "hoc10.vn" in cleaned_text.lower()
    if has_wm:
        issues.append("watermark_leak")
        score -= 15

    if granularity == "detail" and expects_question_mark:
        if "?" not in cleaned_text and "ô trống" not in cleaned_text.lower() and "chấm hỏi" not in cleaned_text.lower():
            issues.append("possible_question_spoiling")
            score -= 20

    if detect_ngram_loop(cleaned_text):
        issues.append("repetition_loop")
        score -= 25

    if granularity == "short":
        if n_words < 8:
            issues.append("short_too_brief")
            score -= 15
        elif n_words > 90:
            issues.append("short_too_long")
            score -= 10
    else:
        if n_words < 40 and not is_refusal:
            issues.append("detail_too_brief")
            score -= 20
        if cleaned_text and cleaned_text[-1] not in ".!?\"”):]":
            issues.append("possible_truncation")
            score -= 10

    score = max(0, score)
    return {
        "compliance_score": score,
        "word_count": n_words,
        "needs_review_or_retry": bool(issues),
        "issues": issues,
    }


def process_predictions_jsonl(in_path: Path, out_path: Path, report_path: Path) -> Dict:
    """Clean & audit every record in a prediction JSONL file without altering ground truth."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    rule_counts: Counter = Counter()
    issue_counts_before: Counter = Counter()
    issue_counts_after: Counter = Counter()
    scores_before: List[int] = []
    scores_after: List[int] = []
    total = 0

    with open(in_path, "r", encoding="utf-8") as fin, open(out_path, "w", encoding="utf-8") as fout:
        for line in fin:
            if not line.strip():
                continue
            total += 1
            row = json.loads(line)
            has_q = bool(row.get("has_question_mark"))

            raw_s = row.get("pred_short", "")
            raw_d = row.get("pred_detail", "")
            aud_b = audit_caption_quality(raw_d, "detail", has_q)
            scores_before.append(aud_b["compliance_score"])
            for iss in aud_b["issues"]:
                issue_counts_before[iss] += 1

            clean_s, rules_s = smart_clean_caption(raw_s, "short")
            clean_d, rules_d = smart_clean_caption(raw_d, "detail")
            for rname in rules_s + rules_d:
                rule_counts[rname] += 1

            aud_a = audit_caption_quality(clean_d, "detail", has_q)
            scores_after.append(aud_a["compliance_score"])
            for iss in aud_a["issues"]:
                issue_counts_after[iss] += 1

            row["pred_short_raw"] = raw_s
            row["pred_detail_raw"] = raw_d
            row["pred_short"] = clean_s
            row["pred_detail"] = clean_d
            row["smart_guard_rules"] = sorted(set(rules_s + rules_d))
            row["quality_audit_detail"] = aud_a
            fout.write(json.dumps(row, ensure_ascii=False) + "\n")

    summary = {
        "input_jsonl": str(in_path),
        "output_jsonl": str(out_path),
        "total_pages": total,
        "mean_compliance_before": round(sum(scores_before) / max(total, 1), 2),
        "mean_compliance_after": round(sum(scores_after) / max(total, 1), 2),
        "issues_before": dict(issue_counts_before),
        "issues_after": dict(issue_counts_after),
        "rules_applied": dict(rule_counts),
        "pages_flagged_for_review": sum(1 for s in scores_after if s < 100),
    }
    report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def main():
    p = argparse.ArgumentParser(description="Smart Pedagogical Caption Guard & Quality Auditor")
    p.add_argument("--in_jsonl", type=str, default="outputs/predictions/proposed_controlled.jsonl")
    p.add_argument("--out_jsonl", type=str, default="outputs/predictions/proposed_controlled_smart.jsonl")
    p.add_argument("--report_json", type=str, default="outputs/metrics/smart_guard_report_v7.json")
    args = p.parse_args()

    res = process_predictions_jsonl(
        PROJECT_ROOT / args.in_jsonl,
        PROJECT_ROOT / args.out_jsonl,
        PROJECT_ROOT / args.report_json,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
