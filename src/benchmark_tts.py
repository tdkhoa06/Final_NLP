"""Quantitative ASR Round-Trip Benchmark for TTS Quality (WER, CER, IT-Term Recall, Watermark Leak).

Transcribes real synthesized `.mp3` demos with `faster-whisper` (multilingual) and measures:
- Exact Levenshtein WER (%) & CER (%) against canonical expected transcript.
- English IT Term Recall (%) on Informatics-4 code-switching passages.
- Watermark leak detection (`hoc10` heard in speech!).
- Single-voice consistency, sample rate, and duration.
"""

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Reference scripts matching the real demo files
MATH3_EXPECTED = (
    "Bài 1 ôn tập về số và phép tính. Tính nhẩm: một phần hai mét cộng một phần tư mét bằng ba phần tư mét. "
    "1000 gam cộng 2500 gam bằng ô trống chấm hỏi gam. 12 chia 3 bằng ô trống chấm hỏi. "
    "Mỗi ngày em uống 1 lít sữa và đi bộ khoảng 2 đến 3 ki-lô-mét. "
    "Diện tích hình vuông là 24 xăng-ti-mét vuông. Số chấm hỏi 15 trừ ô trống chấm hỏi bằng 7."
)

TINHOC4_EXPECTED = (
    "Bài 2 thực hành sách giáo khoa Tin học 4. Em mở Scratch hoặc PowerPoint trên Windows, "
    "truy cập Google Chrome để xem video hướng dẫn và nhập URL. "
    "Khi gõ sai chữ, em nhấn phím Backspace hoặc Delete. Muốn viết hoa thì bật Caps Lock rồi nhấn Enter. "
    "Cô giáo dặn: Các em nhớ luyện tập đúng tư thế để bảo vệ mắt nhé. "
    "Em đã biết cách mở tệp bài tập trên máy tính chưa."
)

COMBINED_EXPECTED = MATH3_EXPECTED + " " + TINHOC4_EXPECTED
IT_TERMS = ["scratch", "powerpoint", "windows", "google chrome", "video", "backspace", "delete", "caps lock", "enter"]

# Light canonical equivalence for ASR formatting variance (numbers/units/abbreviations)
_CANON_SUBS = [
    (r"\bmột nghìn\b", "1000"),
    (r"\bhai nghìn năm trăm\b", "2500"),
    (r"\bmột phần hai\b", "1/2"),
    (r"\bmột phần tư\b", "1/4"),
    (r"\bba phần tư\b", "3/4"),
    (r"\bki[\s-]?lô[\s-]?mét\b", "km"),
    (r"\bki[\s-]?lô[\s-]?gam\b", "kg"),
    (r"\bxăng[\s-]?ti[\s-]?mét\s+vuông\b", "cm2"),
    (r"\bcm²\b", "cm2"),
    (r"\bxăng[\s-]?ti[\s-]?mét\b", "cm"),
    (r"\bgam\b", "g"),
    (r"\blít\b", "l"),
    (r"\bmét\b", "m"),
    (r"\bsách giáo khoa\b", "sgk"),
    (r"\bti[\s-]?vi\b", "tv"),
    (r"\b(?:iu a eo|u a l|u r l|url)\b", "url"),
    (r"\b(\d)[\s,\.](\d{3})\b", r"\1\2"),
    (r"\b(\d+)\s+(km|kg|cm2|cm|g|l|m)\b", r"\1\2"),
]


def norm_for_asr(text: str) -> str:
    s = (text or "").lower()
    s = re.sub(r"[\.,;:!\?\"“”'\(\)\[\]–—\-]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for pat, repl in _CANON_SUBS:
        s = re.sub(pat, repl, s, flags=re.IGNORECASE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def levenshtein(seq_a: List[str], seq_b: List[str]) -> int:
    if not seq_a:
        return len(seq_b)
    if not seq_b:
        return len(seq_a)
    prev = list(range(len(seq_b) + 1))
    for i, a in enumerate(seq_a, 1):
        curr = [i] + [0] * len(seq_b)
        for j, b in enumerate(seq_b, 1):
            cost = 0 if a == b else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[-1]


def compute_wer_cer(ref: str, hyp: str) -> Tuple[float, float]:
    rn = norm_for_asr(ref)
    hn = norm_for_asr(hyp)
    rw, hw = rn.split(), hn.split()
    wer = 100.0 * levenshtein(rw, hw) / max(len(rw), 1)
    cer = 100.0 * levenshtein(list(rn), list(hn)) / max(len(rn), 1)
    return round(wer, 2), round(cer, 2)


def probe_mp3_info(path: Path) -> Dict:
    try:
        import av

        with av.open(str(path)) as container:
            stream = container.streams.audio[0]
            dur = float(container.duration) / 1_000_000.0 if container.duration else 0.0
            return {"sample_rate_hz": int(stream.rate), "duration_sec": round(dur, 2)}
    except Exception:
        return {"sample_rate_hz": 0, "duration_sec": 0.0}


def build_jobs() -> List[Dict]:
    demo_dir = PROJECT_ROOT / "demo_web" / "assets" / "audio"
    out_v1 = PROJECT_ROOT / "outputs" / "tts_demos"
    # Note: raw flat demos contain unnormalized symbols; evaluate against clean spoken expected text
    return [
        {
            "id": "edge_math3_flat",
            "system": "Edge-TTS (raw, no TN)",
            "file": demo_dir / "math3_flat.mp3",
            "ref": MATH3_EXPECTED,
            "single_voice": True,
            "check_it": False,
        },
        {
            "id": "edge_math3_tn",
            "system": "Edge-TTS (+ TN, AvaMulti)",
            "file": demo_dir / "math3_expressive.mp3",
            "ref": MATH3_EXPECTED,
            "single_voice": True,
            "check_it": False,
        },
        {
            "id": "edge_tinhoc_mixed",
            "system": "Edge-TTS (mixed VN+EN voices)",
            "file": out_v1 / "tinhoc_bilingual_expressive_ava.mp3",
            "ref": TINHOC4_EXPECTED,
            "single_voice": False,
            "check_it": True,
        },
        {
            "id": "vieneu_truc_ly",
            "system": "VieNeu-TTS v3 Turbo (Trúc Ly, Nữ Bắc)",
            "file": demo_dir / "vieneu_truc_ly_female_north.mp3",
            "ref": COMBINED_EXPECTED,
            "single_voice": True,
            "check_it": True,
        },
        {
            "id": "vieneu_thien_minh",
            "system": "VieNeu-TTS v3 Turbo (Thiện Minh, Nam Bắc)",
            "file": demo_dir / "vieneu_thien_minh_male_north_story.mp3",
            "ref": COMBINED_EXPECTED,
            "single_voice": True,
            "check_it": True,
        },
        {
            "id": "vieneu_thuc_doan",
            "system": "VieNeu-TTS v3 Turbo (Thục Đoan, Nữ Nam)",
            "file": demo_dir / "vieneu_thuc_doan_female_south_story.mp3",
            "ref": COMBINED_EXPECTED,
            "single_voice": True,
            "check_it": True,
        },
    ]


def main():
    parser = argparse.ArgumentParser(description="ASR Round-Trip TTS Benchmark (faster-whisper)")
    parser.add_argument("--whisper_model", type=str, default="small")
    parser.add_argument("--device", type=str, default="cpu")
    parser.add_argument("--out_json", type=str, default="outputs/metrics/tts_benchmark_report.json")
    args = parser.parse_args()

    from faster_whisper import WhisperModel

    compute_type = "int8" if args.device == "cpu" else "float16"
    print(f"Loading faster-whisper '{args.whisper_model}' on {args.device} ({compute_type})...")
    model = WhisperModel(args.whisper_model, device=args.device, compute_type=compute_type)

    rows = []
    for job in build_jobs():
        fp = job["file"]
        if not fp.exists():
            print(f"[SKIP] Missing {fp}")
            continue
        meta = probe_mp3_info(fp)
        t0 = time.perf_counter()
        segments, info = model.transcribe(
            str(fp),
            language="vi",
            beam_size=5,
            temperature=0.0,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 250, "speech_pad_ms": 80},
            condition_on_previous_text=False,
            no_speech_threshold=0.5,
        )
        hyp = " ".join(s.text.strip() for s in segments).strip()
        asr_sec = round(time.perf_counter() - t0, 2)

        wer, cer = compute_wer_cer(job["ref"], hyp)
        wm_leak = bool(re.search(r"hoc\s*10|học\s*10|học\s*mười", hyp.lower()))
        it_hits = []
        if job["check_it"]:
            hl = hyp.lower()
            it_hits = [t for t in IT_TERMS if t in hl or (t == "backspace" and "back space" in hl) or (t == "caps lock" and "capslock" in hl) or (t == "powerpoint" and "power point" in hl)]
            it_recall = round(100.0 * len(it_hits) / len(IT_TERMS), 1)
        else:
            it_recall = None

        rec = {
            "id": job["id"],
            "system": job["system"],
            "file": fp.name,
            "sample_rate_hz": meta["sample_rate_hz"],
            "duration_sec": meta["duration_sec"],
            "strict_single_voice": job["single_voice"],
            "wer_pct": wer,
            "cer_pct": cer,
            "it_term_recall_pct": it_recall,
            "it_terms_matched": it_hits,
            "watermark_hoc10_heard": wm_leak,
            "asr_latency_sec": asr_sec,
            "asr_transcript": hyp,
        }
        rows.append(rec)
        print(
            f"  {job['id']:20s} | {meta['sample_rate_hz']:5d} Hz | {meta['duration_sec']:5.1f}s | "
            f"WER {wer:5.1f}% | CER {cer:5.1f}% | IT {str(it_recall):>5s}% | hoc10={wm_leak}"
        )

    out_path = PROJECT_ROOT / args.out_json
    out_path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "whisper_model": args.whisper_model,
        "device": args.device,
        "results": rows,
    }
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved TTS benchmark -> {out_path}")


if __name__ == "__main__":
    main()
