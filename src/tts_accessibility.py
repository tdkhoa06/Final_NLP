"""Expressive Native Vietnamese Studio Assistive TTS Engine.

Upgrades raw VLM captions (`caption_short` / `caption_detail`) into natural, warm,
native Vietnamese spoken audio tailored for visually impaired elementary students:

1. Vietnamese Textbook Text Normalization (TN):
   - Strips Markdown formatting, bullet prefixes, dot leaders, and scan watermarks (`hoc10.vn`).
   - Normalizes thousand separators (`1 000`, `1.250` -> `1000`, `1250`) and decimals (`3,5` -> `3 phẩy 5`).
   - Expands dates (`ngày 09/02`, `02/09/1945`) and fractions (`1/2 m + 1/4 m = 3/4 m`).
   - Expands 18 metric/currency units (`cm²`, `dm²`, `m²`, `km²`, `km/h`, `m/s`, `°C`, `%`, `mm`,
     `cm`, `dm`, `km`, `kg`, `ml`, `đ`, `m`, `g`, `l`), including units directly after `[?]`.
   - Expands chained arithmetic operators (`+`, `-`, `–`, `−`, `x`, `×`, ` : `, `÷`, `=`, `>`, `<`,
     `≥`, `≤`, `≠`) without misreading label colons (`Ví dụ 1:`) or age ranges (`7-10 tuổi`),
     and strictly preserves non-spoiling exercise blanks (`[?]`, `= ?`, `"Số ?"`).
   - Protects `ISBN` codes and expands common textbook acronyms (`SGK`, `NXB`, `UBND`, `TP.HCM`, `TV`...).

2. Native Vietnamese Prosody & Gender-Aware Dialogue:
   - Defaults to **100% native Vietnamese** (`vi-VN-HoaiMyNeural` female narrator, retrying
     aggressively before ever falling back to `vi-VN-NamMinhNeural` — never silently switching
     Vietnamese prose to a foreign-accented multilingual voice).
   - Splits semantic roles (`heading`, `question`, `math`, `quote`, `narration`) with varied
     `rate`, `pitch`, `volume`, and natural teacher breathing pauses.
   - Matches character dialogue voice to speaker gender (`cô giáo/mẹ/bà/chị` -> female,
     `thầy giáo/bố/ông/anh` -> male).

3. Seamless Bilingual Code-Switching & Broadcast Studio Mastering (`ffmpeg` via `imageio_ffmpeg`):
   - Trims Microsoft Edge TTS server leading/trailing dead silence per chunk so inline English
     IT terms (`Scratch`, `PowerPoint`, `Google Chrome`, `Backspace`, ...) splice smoothly without
     robotic word-level gaps.
   - Applies broadcast voice mastering (80 Hz high-pass, warm body EQ, articulation boost for
     Vietnamese tones, gentle compression, `-16 LUFS` loudness normalization, 128 kbps MP3).
   - Falls back gracefully to pure-Python MPEG-2 Layer III stitching when `ffmpeg` is unavailable.
"""

import asyncio
import random
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# 24 kHz, 48 kbps, mono MPEG-2 Layer III frame header (144 bytes = 24 ms per frame)
_MP3_SILENCE_FRAME = b"\xff\xf3\x64\xc4" + b"\x00" * 140
_MP3_FRAME_MS = 24.0

WATERMARK_SENTENCE_RE = re.compile(
    r"[^.!?]*?(?:đọc sách tại\s+)?hoc10\.vn[^.!?]*[.!?]?",
    re.IGNORECASE,
)

# Common Vietnamese textbook acronyms -> spoken expansion
ACRONYM_MAP = [
    (r"\bTP\.\s*HCM\b", "Thành phố Hồ Chí Minh"),
    (r"\bTHPT\b", "trung học phổ thông"),
    (r"\bTHCS\b", "trung học cơ sở"),
    (r"\bUBND\b", "Ủy ban nhân dân"),
    (r"\bHĐND\b", "Hội đồng nhân dân"),
    (r"\bBGD\b", "Bộ Giáo dục"),
    (r"\bGD&ĐT\b", "Giáo dục và Đào tạo"),
    (r"\bNXB\b", "Nhà xuất bản"),
    (r"\bSGK\b", "sách giáo khoa"),
    (r"\bSBT\b", "sách bài tập"),
    (r"\bVTV\b", "Vê-tê-vê"),
    (r"\bTV\b", "ti-vi"),
    (r"\bVN\b", "Việt Nam"),
    (r"\bVD\b", "ví dụ"),
    (r"\bHS\b", "học sinh"),
    (r"\bGV\b", "giáo viên"),
]

# Metric & currency units (matched strictly after a number or fraction denominator)
UNIT_RULES = [
    (r"(\d)\s*km\s*/\s*h\b", r"\1 ki-lô-mét trên giờ"),
    (r"(\d)\s*m\s*/\s*s\b", r"\1 mét trên giây"),
    (r"(\d)\s*cm²\b", r"\1 xăng-ti-mét vuông"),
    (r"(\d)\s*dm²\b", r"\1 đề-xi-mét vuông"),
    (r"(\d)\s*m²\b", r"\1 mét vuông"),
    (r"(\d)\s*km²\b", r"\1 ki-lô-mét vuông"),
    (r"(\d)\s*°\s*C\b", r"\1 độ xê"),
    (r"(\d)\s*%", r"\1 phần trăm"),
    (r"(\d)\s*mm\b", r"\1 mi-li-mét"),
    (r"(\d)\s*cm\b", r"\1 xăng-ti-mét"),
    (r"(\d)\s*dm\b", r"\1 đề-xi-mét"),
    (r"(\d)\s*km\b", r"\1 ki-lô-mét"),
    (r"(\d)\s*kg\b", r"\1 ki-lô-gam"),
    (r"(\d)\s*ml\b", r"\1 mi-li-lít"),
    (r"(\d)\s*đ\b(?![a-zA-ZÀ-ỹ])", r"\1 đồng"),
    (r"(\d)\s*m\b(?![a-zA-ZÀ-ỹ])", r"\1 mét"),
    (r"(\d)\s*g\b(?![a-zA-ZÀ-ỹ])", r"\1 gam"),
    (r"(\d)\s*[lL]\b(?![a-zA-ZÀ-ỹ])", r"\1 lít"),
]

_UNIT_WORDS = (
    r"ki-lô-mét trên giờ|mét trên giây|xăng-ti-mét vuông|đề-xi-mét vuông|"
    r"mét vuông|ki-lô-mét vuông|xăng-ti-mét|đề-xi-mét|mi-li-mét|ki-lô-mét|"
    r"ki-lô-gam|mi-li-lít|độ xê|phần trăm|đồng|mét|gam|lít"
)

_BLANK_UNIT_RULES = [
    (r"cm²\b", "xăng-ti-mét vuông"),
    (r"dm²\b", "đề-xi-mét vuông"),
    (r"m²\b", "mét vuông"),
    (r"km²\b", "ki-lô-mét vuông"),
    (r"mm\b", "mi-li-mét"),
    (r"cm\b", "xăng-ti-mét"),
    (r"dm\b", "đề-xi-mét"),
    (r"km\b", "ki-lô-mét"),
    (r"kg\b", "ki-lô-gam"),
    (r"ml\b", "mi-li-lít"),
    (r"đ\b(?![a-zA-ZÀ-ỹ])", "đồng"),
    (r"m\b(?![a-zA-ZÀ-ỹ])", "mét"),
    (r"g\b(?![a-zA-ZÀ-ỹ])", "gam"),
    (r"[lL]\b(?![a-zA-ZÀ-ỹ])", "lít"),
]

_SPEECH_CUE_BEFORE_RE = re.compile(
    r"(?:(?<!câu\s)\bhỏi|\b(?:nói|dặn|đáp|trả lời|bảo|kêu|bóng nói|lời thoại|thì thầm|reo|hô|gọi|khuyên|nhắc|nhắn|tâm sự|suy nghĩ|kể|hát))"
    r"(?:\s+(?:rằng|rằng:|ghi|là|với\s+\w+))?\s*[:,-]?\s*$",
    re.IGNORECASE,
)
_FEMALE_SPEAKER_RE = re.compile(
    r"\b(?:cô giáo|mẹ|bà|chị gái|chị|cô|dì|bạn nữ|bé gái|nữ|cô ấy|chị ấy|mẹ ấy)\b",
    re.IGNORECASE,
)
_MALE_SPEAKER_RE = re.compile(
    r"\b(?:thầy giáo|bố|ba|cha|ông|anh trai|anh|thầy|chú|cậu|bạn nam|bé trai|nam|thầy ấy|anh ấy|bố ấy)\b",
    re.IGNORECASE,
)

# Authentic English / IT terms found in Vietnamese elementary textbooks (e.g., Informatics 4)
ENGLISH_TERMS = [
    "Caps Lock", "Google Chrome", "Page Up", "Page Down",
    "PowerPoint", "Backspace", "YouTube", "Windows", "Scratch", "Internet",
    "keyboard", "password", "Chrome", "Delete", "Excel", "Shift", "Enter",
    "Space", "mouse", "click", "folder", "email", "video", "Paint", "Word",
    "file", "icon", "logo", "HTTP", "HTML", "URL", "WWW", "Wi-Fi", "WiFi",
    "Tab", "Esc", "USB", "CPU", "RAM", "ROM", "web", "app",
]
_ENGLISH_TERM_RE = re.compile(
    r"(?<![A-Za-zÀ-ỹ])(" + "|".join(re.escape(t) for t in sorted(ENGLISH_TERMS, key=len, reverse=True)) + r")(?![A-Za-zÀ-ỹ])",
    re.IGNORECASE,
)

_HEADING_RE = re.compile(
    r"^(?:bài\s+\d+|phần\s+[a-d0-9]|mục\s+\d+|câu\s+\d+|bước\s+\d+|"
    r"luyện tập(?: chung)?|khởi động|khám phá|thực hành|vận dụng|ghi nhớ|em hiểu|em nghĩ|em trả lời|nhận xét|bài giải)\b",
    re.IGNORECASE,
)

# Strict arithmetic/measurement cues (avoids false positives like "chia sẻ" or "hai phần chính")
_MATH_CUE_RE = re.compile(
    r"(?:\b(?:cộng|trừ|nhân|chia|bằng)\s+(?:\d|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|ô trống)\b|"
    r"\b(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)\s+phần\s+(?:hai|ba|tư|năm|sáu|bảy|tám|chín|mười)\b|"
    r"\b(?:xăng-ti-mét|ki-lô-mét|ki-lô-gam|mi-li-lít|độ xê|ô trống|chấm hỏi|dư\s+\d+)\b|"
    r"\d+\s+(?:mét|lít|gam|phần trăm|đồng)\b)",
    re.IGNORECASE,
)

_VI_UPPER_OR_QUOTE = (
    r"(?:[A-ZĐĂÂÊÔƠƯÁÀẢÃẠẮẰẲẴẶẤẦẨẪẬÉÈẺẼẸẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌỐỒỔỖỘỚỜỞỠỢÚÙỦŨỤỨỪỬỮỰÝỲỶỸ]|[“\"])"
)
_VI_DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


def _find_ffmpeg_exe() -> Optional[str]:
    """Locate bundled `imageio_ffmpeg` binary or system `ffmpeg` (returns None if missing)."""
    try:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).exists():
            return exe
    except Exception:
        pass
    return shutil.which("ffmpeg")


def int_to_vi_words(n: int) -> str:
    """Convert non-negative integer 0..999 into natural Vietnamese words (used for fractions)."""
    if n < 0 or n >= 1000:
        return str(n)
    if n < 10:
        return _VI_DIGITS[n]
    if n < 20:
        unit = n % 10
        if unit == 0:
            return "mười"
        if unit == 5:
            return "mười lăm"
        return f"mười {_VI_DIGITS[unit]}"
    if n < 100:
        tens, unit = divmod(n, 10)
        head = f"{_VI_DIGITS[tens]} mươi"
        if unit == 0:
            return head
        if unit == 1:
            return f"{head} mốt"
        if unit == 4:
            return f"{head} tư"
        if unit == 5:
            return f"{head} lăm"
        return f"{head} {_VI_DIGITS[unit]}"
    hundreds, rem = divmod(n, 100)
    head = f"{_VI_DIGITS[hundreds]} trăm"
    if rem == 0:
        return head
    if rem < 10:
        return f"{head} lẻ {_VI_DIGITS[rem]}"
    return f"{head} {int_to_vi_words(rem)}"


def _expand_fraction_match(m: re.Match) -> str:
    num = int(m.group(1))
    den = int(m.group(2))
    if den == 0:
        return m.group(0)
    is_date = (
        (len(m.group(1)) == 2 and m.group(1).startswith("0") and 1 <= num <= 31 and 1 <= den <= 12)
        or (len(m.group(2)) == 2 and m.group(2).startswith("0") and 1 <= num <= 31 and 1 <= den <= 12)
    )
    if is_date:
        return f"ngày {num} tháng {den}"
    if den > 100:
        return f"{num} trên {den}"
    num_w = int_to_vi_words(num)
    den_w = "tư" if den == 4 and num <= 3 else int_to_vi_words(den)
    return f"{num_w} phần {den_w}"


def normalize_text_for_vietnamese_tts(text: str, strip_scan_watermark: bool = True) -> str:
    """Normalize textbook VLM text into clear, natural Vietnamese prose for neural TTS."""
    cleaned = (text or "").strip()
    cleaned = cleaned.replace("**", "").replace("###", "").replace("##", "").replace("`", "")
    cleaned = re.sub(r"(?:^|\n)\s*[-*•]\s+", ". ", cleaned)
    cleaned = re.sub(r"\s-\s+(?=(?:Hàng|Cột|Bước|Bài|Câu|Phần|Ý)\b)", ". ", cleaned)
    cleaned = re.sub(r"[…\.]{4,}", "...", cleaned)

    if strip_scan_watermark:
        cleaned = WATERMARK_SENTENCE_RE.sub(" ", cleaned)

    # Collapse Vietnamese thousand separators: "1 000" -> "1000", "1.250" -> "1250"
    cleaned = re.sub(
        r"(?<!\d)(\d{1,3})(?:[ \.](\d{3}))+(?!\d)",
        lambda m: re.sub(r"[ \.]", "", m.group(0)),
        cleaned,
    )

    # Full dates & contextual dates (avoids "ngày ngày")
    cleaned = re.sub(
        r"(?:\bngày\s+)?\b(\d{1,2})/(\d{1,2})/(\d{4})\b",
        lambda m: f"ngày {int(m.group(1))} tháng {int(m.group(2))} năm {m.group(3)}",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\b(ngày)\s+(\d{1,2})/(\d{1,2})\b",
        lambda m: f"{m.group(1)} {int(m.group(2))} tháng {int(m.group(3))}",
        cleaned,
        flags=re.IGNORECASE,
    )

    # Protect ISBN / publication IDs from math expansion
    cleaned = re.sub(
        r"\b(ISBN(?:\s*[:])?\s*)([\d\-]+)",
        lambda m: m.group(1) + m.group(2).replace("-", " "),
        cleaned,
        flags=re.IGNORECASE,
    )

    # Metric units BEFORE math operators & fractions ("1/2 m" -> "1/2 mét", "40 km/h" intact)
    for pat, repl in UNIT_RULES:
        cleaned = re.sub(pat, repl, cleaned)

    # Vietnamese decimal comma: "3,5" -> "3 phẩy 5"
    cleaned = re.sub(r"(\d),(\d)", r"\1 phẩy \2", cleaned)

    # Numeric ranges based on authentic textbook context
    cleaned = re.sub(
        r"\b(khoảng|từ|lớp|trang|bài|câu|phần|mục|bước|đoạn|dòng|hàng|cột|năm|tháng)\s+(\d+)\s*[-–]\s*(\d+)",
        r"\1 \2 đến \3",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"(\d+)\s*[-–]\s*(\d+)\s+(tuổi|em|bạn|người|trang|lớp|ngày|phút|giây|giờ|bài|câu|phần|chiếc|quả|cái|con|"
        + _UNIT_WORDS
        + r")\b",
        r"\1 đến \2 \3",
        cleaned,
        flags=re.IGNORECASE,
    )

    # Placeholder for non-spoiling blanks so operators bind cleanly
    cleaned = re.sub(r"\[\s*\?\s*\]", " __BLANK__ ", cleaned)
    cleaned = re.sub(r"\b(Số)\s+\?", r"\1 chấm hỏi", cleaned)
    cleaned = re.sub(r"([+\-–−x×:÷=])\s*\?", r"\1 __BLANK__", cleaned)

    operand = rf"(?:\d+(?:/\d+)?(?:\s+(?:{_UNIT_WORDS}))?|__BLANK__)"
    cleaned = re.sub(rf"({operand})\s*\+\s*(?={operand})", r"\1 cộng ", cleaned)
    cleaned = re.sub(rf"({operand})\s*[x×]\s*(?={operand})", r"\1 nhân ", cleaned)
    cleaned = re.sub(rf"({operand})\s+:\s+(?={operand})", r"\1 chia ", cleaned)
    cleaned = re.sub(rf"({operand})\s*÷\s*(?={operand})", r"\1 chia ", cleaned)
    cleaned = re.sub(rf"({operand})\s*−\s*(?={operand})", r"\1 trừ ", cleaned)
    cleaned = re.sub(rf"({operand})\s+[–-]\s+(?={operand})", r"\1 trừ ", cleaned)
    cleaned = re.sub(rf"({operand})\s*[–-]\s*({operand})(?=\s*=)", r"\1 trừ \2", cleaned)
    cleaned = re.sub(r"(\d)\s*–\s*(\d)", r"\1 đến \2", cleaned)

    cleaned = cleaned.replace("≥", " lớn hơn hoặc bằng ").replace("≤", " nhỏ hơn hoặc bằng ").replace("≠", " khác ")
    cleaned = re.sub(rf"({operand})\s*=\s*(?={operand})", r"\1 bằng ", cleaned)
    cleaned = re.sub(rf"({operand})\s*>\s*(?={operand})", r"\1 lớn hơn ", cleaned)
    cleaned = re.sub(rf"({operand})\s*<\s*(?={operand})", r"\1 nhỏ hơn ", cleaned)

    # Expand fractions AFTER math operators so "1/2 m + 1/4 m = 3/4 m" reads seamlessly
    cleaned = re.sub(r"(?<!\d)(\d{1,3})/(\d{1,3})(?!\d)", _expand_fraction_match, cleaned)

    # Restore non-spoiling blanks cleanly (preserve "?" only before uppercase letter or quote)
    cleaned = re.sub(rf"__BLANK__(?=\s+{_VI_UPPER_OR_QUOTE})", "ô trống chấm hỏi?", cleaned)
    cleaned = cleaned.replace("__BLANK__", "ô trống chấm hỏi")

    # Expand trailing metric units directly after a blank (e.g. "[?] g" -> "ô trống chấm hỏi gam")
    for unit_pat, unit_word in _BLANK_UNIT_RULES:
        cleaned = re.sub(rf"(ô trống chấm hỏi)\s+{unit_pat}", rf"\1 {unit_word}", cleaned)

    for pat, repl in ACRONYM_MAP:
        cleaned = re.sub(pat, repl, cleaned)

    cleaned = re.sub(r":\s*\.", ".", cleaned)
    cleaned = re.sub(r"\.\s*\.", ".", cleaned)
    cleaned = re.sub(r"\s+([.,;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = cleaned.lstrip(". ")
    return cleaned


def clean_caption_for_blind_audio(text: str, strip_scan_watermark: bool = True) -> str:
    """Backward-compatible alias for `normalize_text_for_vietnamese_tts`."""
    return normalize_text_for_vietnamese_tts(text, strip_scan_watermark=strip_scan_watermark)


def build_silence_mp3(duration_ms: int) -> bytes:
    """Generate valid MPEG-2 Layer III (24kHz, 48kbps, mono) silence bytes (no external deps)."""
    if duration_ms <= 0:
        return b""
    return _MP3_SILENCE_FRAME * max(1, round(duration_ms / _MP3_FRAME_MS))


@dataclass
class SpeechSegment:
    text: str
    role: str = "narration"
    voice: str = "vi-VN-HoaiMyNeural"
    rate: str = "-3%"
    pitch: str = "+1Hz"
    volume: str = "+0%"
    pause_before_ms: int = 0
    pause_after_ms: int = 240


def _pick_dialogue_voice(context_before: str, narrator_voice: str, companion_voice: str) -> Tuple[str, str]:
    """Match speaker gender when available (e.g. 'Cô giáo dặn' stays female, 'Thầy giáo dặn' male)."""
    female_voice = "vi-VN-HoaiMyNeural"
    male_voice = "vi-VN-NamMinhNeural"
    if _FEMALE_SPEAKER_RE.search(context_before):
        return female_voice, "+3Hz"
    if _MALE_SPEAKER_RE.search(context_before):
        return male_voice, "+2Hz"
    # Default to companion voice if distinct and native Vietnamese
    return companion_voice, "+3Hz"


def _split_sentences_and_quotes(text: str) -> List[Tuple[str, bool, str]]:
    """Split text into `(chunk, is_dialogue, cue_context)`, keeping non-dialogue quotes inline."""
    parts = re.split(r'(“[^”]{4,180}”|"[^"]{4,180}")', text)
    results: List[Tuple[str, bool, str]] = []
    narration_buf = ""

    def _flush_narration() -> None:
        nonlocal narration_buf
        buf = re.sub(r"\s+([.,;:!?])", r"\1", narration_buf)
        buf = re.sub(r"([?!])\s*\.", r"\1", buf).strip()
        if not buf:
            narration_buf = ""
            return
        for s in re.split(r"(?<=[.!?;])\s+", buf):
            s = s.strip()
            if s and re.search(r"[0-9A-Za-zÀ-ỹ]", s):
                results.append((s, False, ""))
        narration_buf = ""

    for part in parts:
        p = part.strip()
        if not p:
            continue
        is_q = (p.startswith("“") and p.endswith("”")) or (p.startswith('"') and p.endswith('"'))
        if is_q:
            inner = p[1:-1].strip()
            tail_ctx = narration_buf[-60:]
            has_speech_cue = bool(_SPEECH_CUE_BEFORE_RE.search(tail_ctx))
            is_numbered_prompt = bool(re.match(r"^\d+[\.)]\s+", inner))
            is_lively_exclamation = inner.endswith("!") and not is_numbered_prompt
            if len(inner.split()) >= 3 and (has_speech_cue or is_lively_exclamation):
                _flush_narration()
                results.append((inner, True, tail_ctx))
                continue
            p = inner
        if narration_buf and not re.match(r"^[.,;:!?]", p):
            narration_buf += " " + p
        else:
            narration_buf += p

    _flush_narration()
    return results


def _split_english_terms_for_monolingual(
    text: str,
    vi_voice: str,
    en_voice: str,
    rate: str,
    pitch: str,
    volume: str,
    pause_before_ms: int,
    pause_after_ms: int,
    english_inline_gap_ms: int = 22,
) -> List[SpeechSegment]:
    """Optionally route embedded English/IT words to `en_voice` (trimmed seamlessly via ffmpeg)."""
    if not en_voice or en_voice == vi_voice or "Multilingual" in vi_voice:
        return [SpeechSegment(text, "narration", vi_voice, rate, pitch, volume, pause_before_ms, pause_after_ms)]

    segs: List[SpeechSegment] = []
    pos = 0
    for m in _ENGLISH_TERM_RE.finditer(text):
        before = text[pos : m.start()].strip(" ,")
        if before and re.search(r"[0-9A-Za-zÀ-ỹ]", before):
            segs.append(
                SpeechSegment(
                    before, "narration", vi_voice, rate, pitch, volume,
                    pause_before_ms if not segs else 0, english_inline_gap_ms,
                )
            )
        segs.append(
            SpeechSegment(m.group(0), "english_term", en_voice, "-2%", "+0Hz", "+0%", 0, english_inline_gap_ms)
        )
        pos = m.end()
    tail = text[pos:].strip(" ,")
    if tail and re.search(r"[0-9A-Za-zÀ-ỹ]", tail):
        segs.append(
            SpeechSegment(
                tail, "narration", vi_voice, rate, pitch, volume,
                pause_before_ms if not segs else 0, pause_after_ms,
            )
        )
    elif segs:
        if tail in {"?", "!"}:
            segs[-1].text = segs[-1].text + tail
        segs[-1].pause_after_ms = pause_after_ms
    return segs or [SpeechSegment(text, "narration", vi_voice, rate, pitch, volume, pause_before_ms, pause_after_ms)]


def segment_for_expressive_tts(
    normalized_text: str,
    narrator_voice: str = "vi-VN-HoaiMyNeural",
    companion_voice: str = "vi-VN-NamMinhNeural",
    english_voice: Optional[str] = None,
) -> List[SpeechSegment]:
    """Build semantic prosody plan with natural teacher pauses and gender-aware dialogue.

    Set `english_voice="en-US-AvaMultilingualNeural"` to splice native English pronunciation
    for Informatics terms (best paired with `ffmpeg` silence-trimming in `synthesize_*`).
    """
    chunks = _split_sentences_and_quotes(normalized_text)
    segments: List[SpeechSegment] = []

    for idx, (chunk, is_quote, cue_ctx) in enumerate(chunks):
        if is_quote:
            d_voice, d_pitch = _pick_dialogue_voice(cue_ctx, narrator_voice, companion_voice)
            segments.append(
                SpeechSegment(
                    text=chunk,
                    role="quote",
                    voice=d_voice,
                    rate="+1%",
                    pitch=d_pitch,
                    volume="+4%",
                    pause_before_ms=190,
                    pause_after_ms=340,
                )
            )
            continue

        is_heading = bool(_HEADING_RE.match(chunk))
        is_question = chunk.endswith("?")
        is_semicolon_list = chunk.endswith(";")
        is_math = bool(_MATH_CUE_RE.search(chunk))

        if is_heading:
            role, rate, pitch, vol, p_pre, p_post = "heading", "-5%", "+4Hz", "+4%", 440 if idx > 0 else 0, 290
        elif is_question:
            role, rate, pitch, vol, p_pre, p_post = "question", "-4%", "+5Hz", "+3%", 120, 560
        elif is_math:
            p_after = 300 if is_semicolon_list else 260
            role, rate, pitch, vol, p_pre, p_post = "math", "-8%", "+1Hz", "+0%", 70, p_after
        else:
            role, rate, pitch, vol, p_pre, p_post = "narration", "-3%", "+1Hz", "+0%", 0, 240

        sub_segs = _split_english_terms_for_monolingual(
            chunk, narrator_voice, english_voice or "", rate, pitch, vol, p_pre, p_post
        )
        for s in sub_segs:
            if s.role == "narration":
                s.role = role
        segments.extend(sub_segs)

    return segments


async def _synthesize_chunk_with_fallback(
    seg: SpeechSegment,
    fallback_voices: List[str],
    max_retries_primary: int = 6,
) -> Tuple[bytes, str]:
    """Stream one segment to MP3 bytes, aggressively retrying the requested native voice first."""
    import edge_tts

    voices_to_try = [seg.voice] + [v for v in fallback_voices if v != seg.voice]
    last_err: Optional[Exception] = None

    for v_idx, v in enumerate(voices_to_try):
        retries = max_retries_primary if v_idx == 0 else 3
        for attempt in range(retries):
            try:
                async def _stream_audio() -> bytes:
                    comm = edge_tts.Communicate(
                        text=seg.text,
                        voice=v,
                        rate=seg.rate,
                        pitch=seg.pitch,
                        volume=seg.volume,
                    )
                    buf = bytearray()
                    async for chunk in comm.stream():
                        if chunk["type"] == "audio":
                            buf.extend(chunk["data"])
                    return bytes(buf)

                data = await asyncio.wait_for(_stream_audio(), timeout=20.0)
                if data:
                    return data, v
            except Exception as exc:
                last_err = exc
                # Jittered backoff handles transient Microsoft Edge TTS 1006 drops
                wait_s = min(3.8, 0.55 * (1.5 ** attempt)) + random.uniform(0.05, 0.35)
                await asyncio.sleep(wait_s)
    raise RuntimeError(f"All TTS voices failed for segment {seg.text[:40]!r}: {last_err}")


def _stitch_and_master_with_ffmpeg(
    ffmpeg_exe: str,
    segment_items: List[Tuple[bytes, int, int]],
    output_mp3: Path,
    trim_silence: bool = True,
) -> bool:
    """Trim dead padding per chunk, insert exact pauses, and apply broadcast studio mastering."""
    try:
        with tempfile.TemporaryDirectory(prefix="tts_studio_") as tmp_dir:
            tmp = Path(tmp_dir)
            concat_lines: List[str] = []

            def _make_silence_wav(ms: int, tag: str) -> Path:
                p = tmp / f"sil_{tag}.wav"
                sec = max(0.01, ms / 1000.0)
                subprocess.run(
                    [
                        ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error",
                        "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                        "-t", f"{sec:.3f}", "-c:a", "pcm_s16le", str(p),
                    ],
                    check=True,
                )
                return p

            sil_cache: Dict[int, Path] = {}

            def _add_silence(ms: int) -> None:
                if ms <= 0:
                    return
                if ms not in sil_cache:
                    sil_cache[ms] = _make_silence_wav(ms, str(ms))
                concat_lines.append(f"file '{sil_cache[ms].as_posix()}'")

            for idx, (raw_bytes, p_pre, p_post) in enumerate(segment_items):
                in_mp3 = tmp / f"seg_{idx:03d}.mp3"
                out_wav = tmp / f"seg_{idx:03d}.wav"
                in_mp3.write_bytes(raw_bytes)

                af_parts: List[str] = []
                if trim_silence:
                    # Trim leading & trailing dead silence added by Edge TTS server
                    af_parts.append(
                        "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.018,"
                        "areverse,"
                        "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.028,"
                        "areverse"
                    )
                af_parts.append("afade=t=in:st=0:d=0.008")
                # Per-chunk loudness match keeps HoaiMy / NamMinh / Ava English at equal volume
                af_parts.append("loudnorm=I=-16:TP=-1.5:LRA=11")

                subprocess.run(
                    [
                        ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(in_mp3),
                        "-ar", "24000", "-ac", "1",
                        "-af", ",".join(af_parts),
                        "-c:a", "pcm_s16le", str(out_wav),
                    ],
                    check=True,
                )
                _add_silence(p_pre)
                concat_lines.append(f"file '{out_wav.as_posix()}'")
                _add_silence(p_post)

            concat_txt = tmp / "concat.txt"
            concat_txt.write_text("\n".join(concat_lines), encoding="utf-8")

            # Broadcast voice chain: rumble filter + warm body + VN tone clarity + soft glue compression
            master_af = (
                "highpass=f=80,"
                "equalizer=f=220:t=q:w=1.2:g=1.8,"
                "equalizer=f=3200:t=q:w=1.0:g=2.4,"
                "acompressor=threshold=-20dB:ratio=2.4:attack=15:release=180:makeup=1.5dB,"
                "loudnorm=I=-16:TP=-1.5:LRA=9"
            )
            subprocess.run(
                [
                    ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                    "-af", master_af,
                    "-ar", "44100", "-ac", "1", "-b:a", "128k",
                    str(output_mp3),
                ],
                check=True,
            )
        return output_mp3.exists() and output_mp3.stat().st_size > 0
    except Exception:
        return False


async def synthesize_vietnamese_tts_async(
    text: str,
    output_mp3: Path,
    voice: str = "vi-VN-HoaiMyNeural",
    rate: str = "-3%",
    expressive: bool = True,
    companion_voice: str = "vi-VN-NamMinhNeural",
    english_voice: Optional[str] = None,
    master_audio: bool = True,
) -> Dict:
    """Synthesize native, expressive Vietnamese `.mp3` (+ optional seamless English terms)."""
    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    spoken_text = normalize_text_for_vietnamese_tts(text)

    # Prefer native Vietnamese voices first for Vietnamese segments; only fall back to
    # multilingual if Microsoft's free vi-VN endpoint is completely unavailable after retries.
    vi_fallbacks = ["vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"]
    en_fallbacks = ["en-US-AvaMultilingualNeural", "en-US-EmmaMultilingualNeural"]

    t0 = time.perf_counter()
    voices_used = set()

    if expressive:
        segments = segment_for_expressive_tts(
            spoken_text,
            narrator_voice=voice,
            companion_voice=companion_voice,
            english_voice=english_voice,
        )
    else:
        segments = [
            SpeechSegment(
                text=spoken_text,
                role="flat",
                voice=voice,
                rate=rate,
                pitch="+0Hz",
                volume="+0%",
                pause_before_ms=0,
                pause_after_ms=0,
            )
        ]

    segment_items: List[Tuple[bytes, int, int]] = []
    for idx, seg in enumerate(segments):
        if not seg.text.strip():
            continue
        if idx > 0:
            await asyncio.sleep(0.28)
        fb = en_fallbacks if seg.role == "english_term" else vi_fallbacks
        audio_bytes, used_v = await _synthesize_chunk_with_fallback(seg, fb)
        voices_used.add(used_v)
        segment_items.append((audio_bytes, seg.pause_before_ms, seg.pause_after_ms))

    ffmpeg_exe = _find_ffmpeg_exe() if master_audio else None
    mastered = False
    if ffmpeg_exe and segment_items:
        mastered = _stitch_and_master_with_ffmpeg(
            ffmpeg_exe=ffmpeg_exe,
            segment_items=segment_items,
            output_mp3=output_mp3,
            trim_silence=expressive,
        )

    if not mastered:
        raw_mp3 = bytearray()
        for audio_bytes, p_pre, p_post in segment_items:
            if p_pre > 0:
                raw_mp3.extend(build_silence_mp3(p_pre))
            raw_mp3.extend(audio_bytes)
            if p_post > 0:
                raw_mp3.extend(build_silence_mp3(p_post))
        output_mp3.write_bytes(bytes(raw_mp3))

    elapsed = round(time.perf_counter() - t0, 3)
    return {
        "output_mp3": str(output_mp3),
        "voice_requested": voice,
        "voices_used": sorted(voices_used),
        "expressive": expressive,
        "mastered_with_ffmpeg": mastered,
        "num_segments": len(segment_items),
        "spoken_word_count": len(spoken_text.split()),
        "audio_size_bytes": output_mp3.stat().st_size,
        "tts_latency_sec": elapsed,
        "spoken_text": spoken_text,
    }


def synthesize_vietnamese_tts(
    text: str,
    output_mp3: Path,
    voice: str = "vi-VN-HoaiMyNeural",
    rate: str = "-3%",
    expressive: bool = True,
    companion_voice: str = "vi-VN-NamMinhNeural",
    english_voice: Optional[str] = None,
    master_audio: bool = True,
) -> Dict:
    """Synchronous wrapper for CLI scripts; inside Jupyter notebooks call `await synthesize_vietnamese_tts_async(...)`."""
    return asyncio.run(
        synthesize_vietnamese_tts_async(
            text=text,
            output_mp3=output_mp3,
            voice=voice,
            rate=rate,
            expressive=expressive,
            companion_voice=companion_voice,
            english_voice=english_voice,
            master_audio=master_audio,
        )
    )
