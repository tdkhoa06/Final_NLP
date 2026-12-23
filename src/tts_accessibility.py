"""Expressive Bilingual Vietnamese-English Assistive TTS Engine.

Upgrades raw VLM captions (`caption_short` / `caption_detail`) into clear, engaging,
non-monotonous spoken audio tailored for visually impaired elementary students:

1. Vietnamese Textbook Text Normalization (TN):
   - Strips Markdown formatting and repetitive scan watermarks (e.g., "Đọc sách tại hoc10.vn").
   - Normalizes thousand separators (`1 000`, `1.000` -> `1000`) and Vietnamese decimals (`3,5` -> `3 phẩy 5`).
   - Expands dates (`ngày 09/02` -> `ngày 9 tháng 2`, `02/09/1945` -> `ngày 2 tháng 9 năm 1945`).
   - Expands mathematical fractions (`1/2` -> `một phần hai`, `1/4` -> `một phần tư`).
   - Expands metric units (`cm`, `mm`, `dm`, `km`, `m²`, `cm²`, `kg`, `g`, `ml`, `l`, `°C`, `%`).
   - Verbalizes arithmetic operators (`+`, `-`, `×`, `:`, `=`, `>`, `<`, `≥`, `≤`) and strictly
     preserves non-spoiling exercise blanks (`[?]`, `= ?`, `"Số ?"`).
   - Expands common Vietnamese textbook acronyms (`SGK`, `NXB`, `UBND`, `TP.HCM`, `TV`, `VN`, `VD`, `HS`, `GV`).

2. Semantic Prosody & Engaging Storytelling (Anti-Monotony):
   - Segments prose into semantic roles (`heading`, `question`, `math`, `quote`, `narration`).
   - Varies speech `rate`, `pitch`, `volume`, and real MPEG-2 Layer III silent pauses between
     exercises, math calculations, and thinking-time questions.
   - Switches to a companion voice for quoted character dialogues in textbook comics.

3. Bilingual Vietnamese-English Code-Switching & Fallback Resilience:
   - Routes embedded English / Informatics terms (`Scratch`, `PowerPoint`, `Backspace`, etc.)
     to a native multilingual voice (`en-US-AvaMultilingualNeural`) when using a monolingual VN voice.
   - Includes automatic voice fallback (handling transient Microsoft `ConnectionClosedBeforeAudio`).
"""

import asyncio
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# 24 kHz, 48 kbps, mono MPEG-2 Layer III frame header (144 bytes = exactly 24 ms per frame)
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

# Metric & textbook units (matched strictly after a number or fraction denominator)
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
_SPEECH_CUE_BEFORE_RE = re.compile(
    r"(?:(?<!câu\s)\bhỏi|\b(?:nói|dặn|đáp|trả lời|bảo|kêu|bóng nói|lời thoại|thì thầm|reo|hô|gọi|khuyên|nhắc|nhắn|tâm sự|suy nghĩ|kể|hát))(?:\s+(?:rằng|rằng:|ghi|là|với\s+\w+))?\s*[:,-]?\s*$",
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

# Headings/signposts that warrant a brief leading pause and warmer emphasis
_HEADING_RE = re.compile(
    r"^(?:bài\s+\d+|phần\s+[a-d0-9]|mục\s+\d+|câu\s+\d+|bước\s+\d+|"
    r"luyện tập(?: chung)?|khởi động|khám phá|thực hành|vận dụng|ghi nhớ|em hiểu|em nghĩ|em trả lời|nhận xét|bài giải)\b",
    re.IGNORECASE,
)

# Mathematical cues for slower mental-math pacing (strictly arithmetic/measurement,
# avoiding Vietnamese false positives like "chia sẻ", "nhân vật", "bằng phẳng", "cộng đồng")
_MATH_CUE_RE = re.compile(
    r"(?:\b(?:cộng|trừ|nhân|chia|bằng)\s+(?:\d|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|ô trống)\b|"
    r"\b(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)\s+phần\s+(?:hai|ba|tư|năm|sáu|bảy|tám|chín|mười)\b|"
    r"\b(?:xăng-ti-mét|ki-lô-mét|ki-lô-gam|mi-li-lít|độ xê|ô trống|chấm hỏi|dư\s+\d+)\b|"
    r"\d+\s+(?:mét|lít|gam|phần trăm|đồng)\b)",
    re.IGNORECASE,
)

_VI_DIGITS = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]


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
    # Only treat as DD/MM date when formatted with two-digit leading zero and valid calendar bounds
    is_date = (
        (len(m.group(1)) == 2 and m.group(1).startswith("0") and 1 <= num <= 31 and 1 <= den <= 12)
        or (len(m.group(2)) == 2 and m.group(2).startswith("0") and 1 <= num <= 31 and 1 <= den <= 12)
    )
    if is_date:
        return f"ngày {num} tháng {den}"
    if den > 100:
        return f"{num} trên {den}"
    num_w = int_to_vi_words(num)
    if den == 4 and num <= 3:
        den_w = "tư"
    else:
        den_w = int_to_vi_words(den)
    return f"{num_w} phần {den_w}"


def normalize_text_for_vietnamese_tts(text: str, strip_scan_watermark: bool = True) -> str:
    """Normalize textbook VLM text into clear, natural Vietnamese prose for neural TTS."""
    cleaned = (text or "").strip()
    cleaned = cleaned.replace("**", "").replace("###", "").replace("##", "").replace("`", "")
    # Clean Markdown list bullets into natural pauses and collapse decorative dot leaders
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

    # Full dates: "(ngày) DD/MM/YYYY" -> "ngày D tháng M năm YYYY" (avoids "ngày ngày")
    cleaned = re.sub(
        r"(?:\bngày\s+)?\b(\d{1,2})/(\d{1,2})/(\d{4})\b",
        lambda m: f"ngày {int(m.group(1))} tháng {int(m.group(2))} năm {m.group(3)}",
        cleaned,
        flags=re.IGNORECASE,
    )
    # Contextual dates: "ngày 09/02" -> "ngày 9 tháng 2"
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

    # Expand metric units BEFORE math operators & fractions so "1/2 m" -> "1/2 mét"
    # and "40 km/h" -> "40 ki-lô-mét trên giờ" instead of splitting the slash
    for pat, repl in UNIT_RULES:
        cleaned = re.sub(pat, repl, cleaned)

    # Vietnamese decimal comma: "3,5" -> "3 phẩy 5"
    cleaned = re.sub(r"(\d),(\d)", r"\1 phẩy \2", cleaned)

    # Numeric ranges (before arithmetic minus) based on real Vietnamese textbook context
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

    # Use a temporary placeholder for non-spoiling exercise blanks so operators bind cleanly
    cleaned = re.sub(r"\[\s*\?\s*\]", " __BLANK__ ", cleaned)
    cleaned = re.sub(r"\b(Số)\s+\?", r"\1 chấm hỏi", cleaned)
    cleaned = re.sub(r"([+\-–−x×:÷=])\s*\?", r"\1 __BLANK__", cleaned)

    # Operand pattern covers integers, fractions (1/2), optional trailing metric unit, or __BLANK__
    operand = rf"(?:\d+(?:/\d+)?(?:\s+(?:{_UNIT_WORDS}))?|__BLANK__)"

    # Chained-safe math operators via lookahead on the right operand
    cleaned = re.sub(rf"({operand})\s*\+\s*(?={operand})", r"\1 cộng ", cleaned)
    cleaned = re.sub(rf"({operand})\s*[x×]\s*(?={operand})", r"\1 nhân ", cleaned)
    # Require spaces around ":" so labels like "Ví dụ 1: 12" or "Cột 1: 18" never become "chia"
    cleaned = re.sub(rf"({operand})\s+:\s+(?={operand})", r"\1 chia ", cleaned)
    cleaned = re.sub(rf"({operand})\s*÷\s*(?={operand})", r"\1 chia ", cleaned)
    cleaned = re.sub(rf"({operand})\s*−\s*(?={operand})", r"\1 trừ ", cleaned)
    # Spaced hyphen/en-dash between numbers/blanks is subtraction (e.g. "13 – 4", "12 – 5 = ?")
    cleaned = re.sub(rf"({operand})\s+[–-]\s+(?={operand})", r"\1 trừ ", cleaned)
    # Unspaced hyphen/en-dash only when immediately in an equation context (followed by "=")
    cleaned = re.sub(rf"({operand})\s*[–-]\s*({operand})(?=\s*=)", r"\1 trừ \2", cleaned)
    # Remaining standalone en-dash between digits (e.g. "2 – 3") -> range "đến"
    cleaned = re.sub(r"(\d)\s*–\s*(\d)", r"\1 đến \2", cleaned)

    cleaned = cleaned.replace("≥", " lớn hơn hoặc bằng ").replace("≤", " nhỏ hơn hoặc bằng ").replace("≠", " khác ")
    cleaned = re.sub(rf"({operand})\s*=\s*(?={operand})", r"\1 bằng ", cleaned)
    cleaned = re.sub(rf"({operand})\s*>\s*(?={operand})", r"\1 lớn hơn ", cleaned)
    cleaned = re.sub(rf"({operand})\s*<\s*(?={operand})", r"\1 nhỏ hơn ", cleaned)

    # Expand remaining fractions AFTER math operators so "1/2 m + 1/4 m = 3/4 m" works seamlessly
    cleaned = re.sub(r"(?<!\d)(\d{1,3})/(\d{1,3})(?!\d)", _expand_fraction_match, cleaned)

    # Restore non-spoiling blanks cleanly (preserve sentence terminator only before an uppercase letter/quote)
    cleaned = re.sub(
        r"__BLANK__(?=\s+(?:[A-ZĐĂÂÊÔƠƯÁÀẢÃẠẮẰẲẴẶẤẦẨẪẬÉÈẺẼẸẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌỐỒỔỖỘỚỜỞỠỢÚÙỦŨỤỨỪỬỮỰÝỲỶỸ]|[“\"]))",
        "ô trống chấm hỏi?",
        cleaned,
    )
    cleaned = cleaned.replace("__BLANK__", "ô trống chấm hỏi")

    # Expand trailing metric units directly after a blank (e.g., "[?] g" -> "ô trống chấm hỏi gam")
    for unit_pat, unit_word in [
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
    ]:
        cleaned = re.sub(rf"(ô trống chấm hỏi)\s+{unit_pat}", rf"\1 {unit_word}", cleaned)

    # Expand common acronyms
    for pat, repl in ACRONYM_MAP:
        cleaned = re.sub(pat, repl, cleaned)

    # Clean repeated punctuation (including ":." from Markdown bullets after colon) and whitespace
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
    """Generate valid MPEG-2 Layer III (24kHz, 48kbps, mono) silence bytes with zero external deps."""
    if duration_ms <= 0:
        return b""
    n_frames = max(1, round(duration_ms / _MP3_FRAME_MS))
    return _MP3_SILENCE_FRAME * n_frames


@dataclass
class SpeechSegment:
    text: str
    role: str = "narration"
    voice: str = "en-US-AvaMultilingualNeural"
    rate: str = "-2%"
    pitch: str = "+0Hz"
    volume: str = "+0%"
    pause_before_ms: int = 0
    pause_after_ms: int = 160


def _split_sentences_and_quotes(text: str) -> List[Tuple[str, bool]]:
    """Split normalized text into `(chunk, is_dialogue)`, keeping non-dialogue quotes inline."""
    parts = re.split(r'(“[^”]{4,180}”|"[^"]{4,180}")', text)
    results: List[Tuple[str, bool]] = []
    narration_buf = ""

    def _flush_narration() -> None:
        nonlocal narration_buf
        buf = re.sub(r"\s+([.,;:!?])", r"\1", narration_buf)
        buf = re.sub(r"([?!])\s*\.", r"\1", buf).strip()
        if not buf:
            narration_buf = ""
            return
        # Drop pure punctuation artifacts like "." or "," left behind after closing quotes
        for s in re.split(r"(?<=[.!?;])\s+", buf):
            s = s.strip()
            if s and re.search(r"[0-9A-Za-zÀ-ỹ]", s):
                results.append((s, False))
        narration_buf = ""

    for part in parts:
        p = part.strip()
        if not p:
            continue
        is_q = (p.startswith("“") and p.endswith("”")) or (p.startswith('"') and p.endswith('"'))
        if is_q:
            inner = p[1:-1].strip()
            has_speech_cue = bool(_SPEECH_CUE_BEFORE_RE.search(narration_buf[-60:]))
            is_numbered_prompt = bool(re.match(r"^\d+[\.)]\s+", inner))
            is_lively_exclamation = inner.endswith("!") and not is_numbered_prompt
            # Switch voice ONLY for real character dialogue, not textbook titles/prompts/math
            if len(inner.split()) >= 3 and (has_speech_cue or is_lively_exclamation):
                _flush_narration()
                results.append((inner, True))
                continue
            # Keep non-dialogue quotes (e.g. "Chia sẻ", "Luyện tập", math expressions) inline
            p = inner
        if narration_buf and not re.match(r"^[.,;:!?]", p):
            narration_buf += " " + p
        else:
            narration_buf += p

    _flush_narration()
    return results


def _split_english_terms_for_monolingual(
    text: str, vi_voice: str, en_voice: str, rate: str, pitch: str, volume: str, pause_before_ms: int, pause_after_ms: int
) -> List[SpeechSegment]:
    """Route embedded English/IT words to `en_voice` only when using a monolingual VN voice."""
    if "Multilingual" in vi_voice:
        return [SpeechSegment(text, "narration", vi_voice, rate, pitch, volume, pause_before_ms, pause_after_ms)]

    segs: List[SpeechSegment] = []
    pos = 0
    for m in _ENGLISH_TERM_RE.finditer(text):
        before = text[pos : m.start()].strip(" ,")
        if before and re.search(r"[0-9A-Za-zÀ-ỹ]", before):
            segs.append(SpeechSegment(before, "narration", vi_voice, rate, pitch, volume, pause_before_ms if not segs else 0, 40))
        term_text = m.group(0)
        segs.append(SpeechSegment(term_text, "english_term", en_voice, "-4%", "+0Hz", "+0%", 0, 40))
        pos = m.end()
    tail = text[pos:].strip(" ,")
    if tail and re.search(r"[0-9A-Za-zÀ-ỹ]", tail):
        segs.append(SpeechSegment(tail, "narration", vi_voice, rate, pitch, volume, pause_before_ms if not segs else 0, pause_after_ms))
    elif segs:
        if tail in {"?", "!"}:
            segs[-1].text = segs[-1].text + tail
        segs[-1].pause_after_ms = pause_after_ms
    return segs or [SpeechSegment(text, "narration", vi_voice, rate, pitch, volume, pause_before_ms, pause_after_ms)]


def segment_for_expressive_tts(
    normalized_text: str,
    narrator_voice: str = "en-US-AvaMultilingualNeural",
    companion_voice: str = "vi-VN-NamMinhNeural",
    english_voice: str = "en-US-AvaMultilingualNeural",
) -> List[SpeechSegment]:
    """Build semantic prosody plan with varied rate, pitch, pauses, and dialogue voice-switching."""
    chunks = _split_sentences_and_quotes(normalized_text)
    segments: List[SpeechSegment] = []

    for idx, (chunk, is_quote) in enumerate(chunks):
        if is_quote:
            # Lively character dialogue voice (e.g. comic speech bubbles in Ethics / Science textbooks)
            segments.append(
                SpeechSegment(
                    text=chunk,
                    role="quote",
                    voice=companion_voice,
                    rate="+2%",
                    pitch="+3Hz",
                    volume="+2%",
                    pause_before_ms=140,
                    pause_after_ms=260,
                )
            )
            continue

        is_heading = bool(_HEADING_RE.match(chunk))
        is_question = chunk.endswith("?")
        is_math = bool(_MATH_CUE_RE.search(chunk))

        if is_heading:
            role, rate, pitch, vol, p_pre, p_post = "heading", "-6%", "+4Hz", "+4%", 320 if idx > 0 else 0, 230
        elif is_question:
            role, rate, pitch, vol, p_pre, p_post = "question", "-5%", "+3Hz", "+2%", 80, 400
        elif is_math:
            role, rate, pitch, vol, p_pre, p_post = "math", "-9%", "+0Hz", "+0%", 60, 230
        else:
            role, rate, pitch, vol, p_pre, p_post = "narration", "-2%", "+0Hz", "+0%", 0, 170

        sub_segs = _split_english_terms_for_monolingual(
            chunk, narrator_voice, english_voice, rate, pitch, vol, p_pre, p_post
        )
        for s in sub_segs:
            if s.role == "narration":
                s.role = role
        segments.extend(sub_segs)

    return segments


async def _synthesize_chunk_with_fallback(
    seg: SpeechSegment, fallback_voices: List[str]
) -> Tuple[bytes, str]:
    """Stream one segment to raw MP3 bytes with retry and automatic voice fallback."""
    import edge_tts

    # Build ordered unique voice list
    voices_to_try = [seg.voice] + [v for v in fallback_voices if v != seg.voice]
    last_err: Optional[Exception] = None

    for v in voices_to_try:
        for attempt in range(2):
            try:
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
                if buf:
                    return bytes(buf), v
            except Exception as exc:
                last_err = exc
                if attempt == 0:
                    await asyncio.sleep(0.6)
    raise RuntimeError(f"All TTS voices failed for segment {seg.text[:40]!r}: {last_err}")


async def synthesize_vietnamese_tts_async(
    text: str,
    output_mp3: Path,
    voice: str = "en-US-AvaMultilingualNeural",
    rate: str = "+0%",
    expressive: bool = True,
    companion_voice: str = "vi-VN-NamMinhNeural",
    english_voice: str = "en-US-AvaMultilingualNeural",
) -> Dict:
    """Synthesize clear, expressive Vietnamese (+ English code-switched) `.mp3` via `edge-tts`."""
    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    spoken_text = normalize_text_for_vietnamese_tts(text)
    fallback_voices = ["en-US-AvaMultilingualNeural", "en-US-EmmaMultilingualNeural", "vi-VN-NamMinhNeural"]

    t0 = time.perf_counter()
    voices_used = set()
    final_mp3 = bytearray()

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

    for seg in segments:
        if not seg.text.strip():
            continue
        if seg.pause_before_ms > 0:
            final_mp3.extend(build_silence_mp3(seg.pause_before_ms))
        audio_bytes, used_v = await _synthesize_chunk_with_fallback(seg, fallback_voices)
        voices_used.add(used_v)
        final_mp3.extend(audio_bytes)
        if seg.pause_after_ms > 0:
            final_mp3.extend(build_silence_mp3(seg.pause_after_ms))

    output_mp3.write_bytes(bytes(final_mp3))
    elapsed = round(time.perf_counter() - t0, 3)

    return {
        "output_mp3": str(output_mp3),
        "voice_requested": voice,
        "voices_used": sorted(voices_used),
        "expressive": expressive,
        "num_segments": len(segments),
        "spoken_word_count": len(spoken_text.split()),
        "audio_size_bytes": len(final_mp3),
        "tts_latency_sec": elapsed,
        "spoken_text": spoken_text,
    }


def synthesize_vietnamese_tts(
    text: str,
    output_mp3: Path,
    voice: str = "en-US-AvaMultilingualNeural",
    rate: str = "+0%",
    expressive: bool = True,
    companion_voice: str = "vi-VN-NamMinhNeural",
    english_voice: str = "en-US-AvaMultilingualNeural",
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
        )
    )
