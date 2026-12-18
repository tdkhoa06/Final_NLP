"""Vietnamese Assistive Audio Post-Processor & Neural TTS Integration.

Bridges VLM generated captions (`caption_short` / `caption_detail`) to spoken Vietnamese
audio for visually impaired students:
1. Strips non-pedagogical scan watermarks (e.g., "Đọc sách tại hoc10.vn") so blind learners
   are not distracted on every page.
2. Normalizes mathematical operators and fill-in-the-blank `[?]` / `?` patterns into clear
   spoken Vietnamese words ("cộng", "bằng", "ô dấu chấm hỏi") where appropriate.
3. Synthesizes natural neural Vietnamese audio (`.mp3`) via `edge-tts` (`vi-VN-HoaiMyNeural`
   or `vi-VN-NamMinhNeural`) and measures end-to-end TTS latency.
"""

import asyncio
import re
import time
from pathlib import Path
from typing import Dict


WATERMARK_SENTENCE_RE = re.compile(
    r"[^.!?]*?(?:đọc sách tại\s+)?hoc10\.vn[^.!?]*[.!?]?",
    re.IGNORECASE,
)


def clean_caption_for_blind_audio(text: str, strip_scan_watermark: bool = True) -> str:
    """Sanitize VLM caption text into crisp, natural Vietnamese prose for TTS playback."""
    cleaned = (text or "").strip()
    cleaned = cleaned.replace("**", "").replace("###", "").replace("##", "")

    if strip_scan_watermark:
        cleaned = WATERMARK_SENTENCE_RE.sub(" ", cleaned)

    # Verbalize standalone math expressions clearly for elementary students
    cleaned = re.sub(r"(\d+)\s*\+\s*(\d+)", r"\1 cộng \2", cleaned)
    cleaned = re.sub(r"(\d+)\s*[x×]\s*(\d+)", r"\1 nhân \2", cleaned)
    cleaned = re.sub(r"(\d+)\s*:\s*(\d+)", r"\1 chia \2", cleaned)
    cleaned = re.sub(r"=\s*\?", "bằng chấm hỏi", cleaned)
    cleaned = re.sub(r"\[\s*\?\s*\]", "ô trống dấu chấm hỏi", cleaned)

    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


async def synthesize_vietnamese_tts_async(
    text: str,
    output_mp3: Path,
    voice: str = "vi-VN-HoaiMyNeural",
    rate: str = "+0%",
) -> Dict:
    """Synthesize Vietnamese speech asynchronously via Microsoft Edge Neural TTS."""
    import edge_tts

    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    spoken_text = clean_caption_for_blind_audio(text)
    t0 = time.perf_counter()
    communicate = edge_tts.Communicate(text=spoken_text, voice=voice, rate=rate)
    await communicate.save(str(output_mp3))
    elapsed = round(time.perf_counter() - t0, 3)
    return {
        "output_mp3": str(output_mp3),
        "voice": voice,
        "rate": rate,
        "spoken_word_count": len(spoken_text.split()),
        "tts_latency_sec": elapsed,
        "spoken_text": spoken_text,
    }


def synthesize_vietnamese_tts(
    text: str,
    output_mp3: Path,
    voice: str = "vi-VN-HoaiMyNeural",
    rate: str = "+0%",
) -> Dict:
    """Synchronous wrapper for CLI scripts; inside Jupyter notebooks call `await synthesize_vietnamese_tts_async(...)`."""
    return asyncio.run(
        synthesize_vietnamese_tts_async(text=text, output_mp3=output_mp3, voice=voice, rate=rate)
    )
