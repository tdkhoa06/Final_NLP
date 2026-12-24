"""Unified End-to-End Entry Point (Best Quality): Smart Caption Guard -> 48 kHz Single-Voice TTS.

Takes either:
- A raw caption string (`--text ...`), OR
- A page ID inside a prediction JSONL (`--pred_jsonl ... --page_id ...`),
applies `smart_caption_guard` (rule-following, watermark-free, context-gated Vietnamese
diacritic & math table fixes, 0–100 compliance audit), and synthesizes broadcast-mastered
48 kHz SINGLE-VOICE bilingual audio via `VieNeu-TTS v3 Turbo` (default: `Trúc Ly`).
"""

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.smart_caption_guard import audit_caption_quality, smart_clean_caption
from src.tts_accessibility import synthesize_best_single_voice


def main():
    p = argparse.ArgumentParser(description="Run Best Smart Caption Guard -> 48 kHz Single-Voice TTS Pipeline")
    p.add_argument("--pred_jsonl", type=str, default="outputs/predictions/proposed_controlled.jsonl")
    p.add_argument("--page_id", type=str, default="SGK_CanhDieu_Toan_3_Tap1_page_084")
    p.add_argument("--granularity", choices=["short", "detail"], default="detail")
    p.add_argument("--text", type=str, default="")
    p.add_argument("--voice", type=str, default="Trúc Ly", help="Single consistent preset voice (e.g. 'Trúc Ly', 'Thiện Minh', 'Thục Đoan')")
    p.add_argument("--out_mp3", type=str, default="outputs/tts_demos_v2/best_smart_output.mp3")
    p.add_argument("--skip_tts", action="store_true")
    args = p.parse_args()

    expects_q = False
    if args.text:
        raw_text = args.text
    else:
        rows = [json.loads(l) for l in open(PROJECT_ROOT / args.pred_jsonl, encoding="utf-8") if l.strip()]
        match = next((r for r in rows if r["page_id"] == args.page_id), None)
        assert match is not None, f"page_id '{args.page_id}' not found in {args.pred_jsonl}"
        raw_text = match["pred_short" if args.granularity == "short" else "pred_detail"]
        expects_q = bool(match.get("has_question_mark"))

    cleaned, rules = smart_clean_caption(raw_text, granularity=args.granularity)
    audit = audit_caption_quality(cleaned, granularity=args.granularity, expects_question_mark=expects_q)

    print("=== SMART PEDAGOGICAL GUARD ===")
    print("Rules applied:", rules)
    print("Compliance audit:", json.dumps(audit, ensure_ascii=False))
    print("Cleaned preview:", cleaned[:360], "..." if len(cleaned) > 360 else "")

    if not args.skip_tts:
        info = synthesize_best_single_voice(
            text=cleaned,
            output_mp3=PROJECT_ROOT / args.out_mp3,
            voice=args.voice,
        )
        print("=== 48 kHz SINGLE-VOICE AUDIO ===")
        print(json.dumps({k: v for k, v in info.items() if k != "spoken_text"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
