"""Reproducible Data Engineering Pipeline for Vietnamese Textbook Accessibility Dataset.

Responsibilities:
1. Load all 20 elementary textbook JSON records across Set 1 (CTST + KNTT, 1,352 pages)
   and Set 2 (Cánh Diều, 1,237 pages) -> 2,589 raw pages.
2. Extract Set 1 images from Images-G8-*.zip and copy Set 2 images into a single clean
   directory `Data/Processed_SGK_VI/images/` while verifying image headers & dimensions.
3. Audit and filter the 5 verified blank pages in Set 2 (logged to `removed_blank_pages.json`).
4. Normalize caption text (Unicode NFC, remove stray Markdown `**`, collapse redundant whitespace)
   while preserving exact Vietnamese diacritics, math symbols, and punctuation.
5. Apply Stratified Book-Level Split (13 Train / 3 Val / 4 Test books = 1,750 / 366 / 468 pages)
   ensuring 0% book overlap (zero data leakage) and balanced coverage across all 3 series,
   all 4 grades (1-4), and all 4 core subjects (Toán, Tiếng Việt, TN&XH, Đạo đức).
6. Export SFT JSONL files for Qwen2-VL training (both Proposed Multi-Granularity with 20%
   generic prompt dropout and Ablation Generic-Prompt config) plus test evaluation prompts.
"""

import hashlib
import json
import os
import random
import re
import shutil
import struct
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.prompts import PROMPTS_VI, SYSTEM_PROMPT_VI, get_detail_mode_by_source

RAW_ROOT = PROJECT_ROOT / "Data" / "IMGToText"
OUT_ROOT = PROJECT_ROOT / "Data" / "Processed_SGK_VI"
OUT_IMG_DIR = OUT_ROOT / "images"
OUT_SPLITS_DIR = OUT_ROOT / "splits"

# Explicit Stratified Book-Level Split (20 books -> 13 Train / 3 Val / 4 Test)
VAL_BOOKS = {
    "SGK_CTST_TuNhienXaHoi_1",       # CTST, Grade 1, TN&XH (137p, Set 1)
    "SGK_KNTT_TinHoc_4",             # KNTT, Grade 4, Tin học (79p, Set 1)
    "SGK_CanhDieu_TiengViet_2_Tap2", # Cánh Diều, Grade 2, Tiếng Việt (150p, Set 2)
}

TEST_BOOKS = {
    "SGK_CTST_DaoDuc_1",             # CTST, Grade 1, Đạo đức (65p, Set 1)
    "SGK_KNTT_TiengViet_4_T2",       # KNTT, Grade 4, Tiếng Việt (147p, Set 1)
    "SGK_CanhDieu_Toan_3_Tap1",      # Cánh Diều, Grade 3, Toán (126p, Set 2)
    "SGK_CanhDieu_TuNhienVaXaHoi_2", # Cánh Diều, Grade 2, TN&XH (130p, Set 2)
}

RANDOM_SEED = 42
GENERIC_PROMPT_DROPOUT_PROB = 0.20


def parse_image_dimensions(data: bytes):
    """Extract (width, height, fmt) from PNG or JPEG header bytes using pure stdlib."""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        return w, h, "PNG"
    if data[:2] == b"\xff\xd8":
        idx = 2
        n = len(data)
        while idx < n - 9:
            if data[idx] != 0xFF:
                idx += 1
                continue
            marker = data[idx + 1]
            while marker == 0xFF and idx + 2 < n:
                idx += 1
                marker = data[idx + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3):
                h, w = struct.unpack(">HH", data[idx + 5 : idx + 9])
                return w, h, "JPEG"
            if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
                idx += 2
            else:
                if idx + 4 > n:
                    break
                seg_len = struct.unpack(">H", data[idx + 2 : idx + 4])[0]
                idx += 2 + seg_len
    return None, None, "UNKNOWN"


def normalize_caption(text: str):
    """TTS-safe Unicode NFC normalization & stray Markdown removal without altering content."""
    t = unicodedata.normalize("NFC", text or "")
    had_md_bold = "**" in t
    t = t.replace("**", "")
    # Collapse multiple spaces/tabs/newlines into clean single spaces for consistent tokenization
    t = re.sub(r"\s+", " ", t).strip()
    return t, had_md_bold


def infer_subject_and_grade(book_key: str, meta: dict):
    """Standardize Grade (1-4) and Subject across both Set 1 and Set 2 schemas."""
    grade = meta.get("Grade")
    if grade is None:
        m = re.search(r"_([1-5])(?:_|$)", book_key)
        grade = int(m.group(1)) if m else None

    subj = meta.get("Subject")
    if not subj:
        if "Toan" in book_key:
            subj = "Toán"
        elif "TiengViet" in book_key:
            subj = "Tiếng Việt"
        elif "TuNhien" in book_key:
            subj = "Tự nhiên và Xã hội"
        elif "DaoDuc" in book_key:
            subj = "Đạo đức"
        elif "TinHoc" in book_key:
            subj = "Tin học"
        else:
            subj = "Khác"
    return int(grade), subj


def is_blank_page(record_id: str, caption_short: str, caption_detail: str) -> bool:
    """Detect completely blank / non-content textbook pages."""
    cs_low = caption_short.lower().strip()
    if cs_low.startswith("trang trắng"):
        return True
    if "không có nội dung" in cs_low and len(caption_detail.split()) < 60:
        return True
    return False


def make_qwen2vl_sft_entry(sample_id: str, rel_image_path: str, prompt_key: str, target_text: str, meta: dict):
    """Create a multimodal chat SFT record compatible with Qwen2-VL processor & HuggingFace TRL/Trainer."""
    return {
        "sample_id": f"{sample_id}__{prompt_key}",
        "page_id": sample_id,
        "image": rel_image_path,
        "granularity": "short" if prompt_key == "short" else "detail",
        "prompt_variant": prompt_key,
        "book_id": meta["book_id"],
        "collection": meta["collection"],
        "subject": meta["subject"],
        "grade": meta["grade"],
        "source_branch": meta["source_branch"],
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT_VI},
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": rel_image_path},
                    {"type": "text", "text": PROMPTS_VI[prompt_key]},
                ],
            },
            {"role": "assistant", "content": target_text},
        ],
    }


def main():
    rng = random.Random(RANDOM_SEED)
    OUT_IMG_DIR.mkdir(parents=True, exist_ok=True)
    OUT_SPLITS_DIR.mkdir(parents=True, exist_ok=True)

    set1_dir = RAW_ROOT / "Dataset-IMGToText - 23120208_23120232_23122035_23122046" / "Dataset"
    set1_zip_path = set1_dir / "Images-G8- 23120208_23120232_23122035_23122046.zip"
    set2_dir = (
        RAW_ROOT
        / "Dataset-IMGToText-23127048_23127401_23127034_23127034"
        / "Dataset-IMGToText-23127048_23127401_23127034_23127034"
    )
    set2_json_path = set2_dir / "dataset_final.json"
    set2_img_dir = set2_dir / "processed"

    assert set1_zip_path.exists(), f"Missing Set 1 zip: {set1_zip_path}"
    assert set2_json_path.exists(), f"Missing Set 2 json: {set2_json_path}"

    raw_records = []

    # 1. Load Set 1 JSONs + index zip members
    with zipfile.ZipFile(set1_zip_path, "r") as zf:
        zip_lookup = {
            os.path.basename(name): name
            for name in zf.namelist()
            if not name.endswith("/") and "__MACOSX" not in name and not name.endswith(".json")
        }

        for jf_path in sorted(set1_dir.glob("*.json")):
            book_id = jf_path.stem
            with open(jf_path, "r", encoding="utf-8") as f:
                items = json.load(f)
            for it in items:
                img_name = os.path.basename(it["image"])
                assert img_name in zip_lookup, f"Missing image {img_name} in Set 1 zip"
                img_bytes = zf.read(zip_lookup[img_name])
                raw_records.append((it, book_id, "set1_ctst_kntt", img_name, img_bytes))

    # 2. Load Set 2 JSON + read PNG bytes
    with open(set2_json_path, "r", encoding="utf-8") as f:
        items2 = json.load(f)
    for it in items2:
        book_id = it["id"].split("_page_")[0]
        img_name = os.path.basename(it["image"])
        src_img_path = set2_img_dir / img_name
        assert src_img_path.exists(), f"Missing image {src_img_path} in Set 2"
        img_bytes = src_img_path.read_bytes()
        raw_records.append((it, book_id, "set2_canhdieu", img_name, img_bytes))

    print(f"[1/5] Loaded {len(raw_records)} raw textbook page records across 20 books.")

    removed_blanks = []
    removed_sha_dups = []
    clean_records = []
    md_cleaned_count = 0
    resolutions = Counter()
    pixel_token_estimates = []
    seen_sha256 = {}

    # Process Train books first so any cross-book duplicate colophon is kept in Train and removed from Val/Test
    def split_rank(bk: str) -> int:
        if bk in TEST_BOOKS:
            return 2
        if bk in VAL_BOOKS:
            return 1
        return 0

    raw_records.sort(key=lambda x: (split_rank(x[1]), x[0]["id"]))

    for it, book_id, source_branch, img_name, img_bytes in raw_records:
        rec_id = it["id"]
        cs_raw = it.get("caption_short", "")
        cd_raw = it.get("caption_detail", "")

        cs_norm, md1 = normalize_caption(cs_raw)
        cd_norm, md2 = normalize_caption(cd_raw)
        if md1 or md2:
            md_cleaned_count += 1

        if is_blank_page(rec_id, cs_norm, cd_norm):
            removed_blanks.append(
                {
                    "id": rec_id,
                    "book_id": book_id,
                    "image": img_name,
                    "caption_short": cs_norm,
                    "caption_detail": cd_norm,
                    "reason": "Blank/non-content page verified during preprocessing audit",
                }
            )
            continue

        img_sha = hashlib.sha256(img_bytes).hexdigest()
        if img_sha in seen_sha256:
            removed_sha_dups.append(
                {
                    "id": rec_id,
                    "book_id": book_id,
                    "duplicate_of_id": seen_sha256[img_sha],
                    "sha256": img_sha,
                    "caption_short": cs_norm,
                    "reason": "Byte-identical SHA-256 colophon/page duplicate across textbooks",
                }
            )
            continue
        seen_sha256[img_sha] = rec_id

        w, h, fmt = parse_image_dimensions(img_bytes[:65536])
        assert w is not None and h is not None, f"Corrupted image header for {img_name}"
        resolutions[f"{w}x{h} ({fmt})"] += 1

        # Save unified image file if not already identical
        dst_img_path = OUT_IMG_DIR / img_name
        if not dst_img_path.exists() or dst_img_path.stat().st_size != len(img_bytes):
            dst_img_path.write_bytes(img_bytes)

        meta_in = it.get("metadata", {})
        grade, subject = infer_subject_and_grade(book_id, meta_in)
        collection = meta_in.get("Collection", "Unknown")
        title = meta_in.get("Title", book_id)

        # Estimate Qwen2-VL visual tokens under [min_pixels=256*784, max_pixels=1024*784]
        raw_pixels = w * h
        capped_pixels = min(max(raw_pixels, 256 * 28 * 28), 1024 * 28 * 28)
        est_vis_tokens = round(capped_pixels / (28 * 28))
        pixel_token_estimates.append(est_vis_tokens)

        split_name = (
            "test" if book_id in TEST_BOOKS else ("val" if book_id in VAL_BOOKS else "train")
        )

        clean_records.append(
            {
                "id": rec_id,
                "image": f"images/{img_name}",
                "image_filename": img_name,
                "width": w,
                "height": h,
                "format": fmt,
                "est_visual_tokens_capped1024": est_vis_tokens,
                "split": split_name,
                "source_branch": source_branch,
                "book_id": book_id,
                "collection": collection,
                "title": title,
                "subject": subject,
                "grade": grade,
                "short_word_count": len(cs_norm.split()),
                "detail_word_count": len(cd_norm.split()),
                "has_question_mark": "?" in cd_norm,
                "has_hoc10_watermark_mention": "hoc10" in cd_norm.lower(),
                "caption_short": cs_norm,
                "caption_detail": cd_norm,
            }
        )

    print(
        f"[2/5] Filtered {len(removed_blanks)} blank pages & {len(removed_sha_dups)} SHA-256 duplicate colophon "
        f"-> {len(clean_records)} strictly unique valid pages (cleaned stray Markdown '**' in {md_cleaned_count} records)."
    )

    # 3. Split & Verify Zero Book Leakage
    by_split = defaultdict(list)
    books_by_split = defaultdict(set)
    for rec in clean_records:
        by_split[rec["split"]].append(rec)
        books_by_split[rec["split"]].add(rec["book_id"])

    assert books_by_split["train"].isdisjoint(books_by_split["val"]), "Book leakage Train vs Val!"
    assert books_by_split["train"].isdisjoint(books_by_split["test"]), "Book leakage Train vs Test!"
    assert books_by_split["val"].isdisjoint(books_by_split["test"]), "Book leakage Val vs Test!"
    assert sum(len(v) for v in books_by_split.values()) == 20, "Must account for all 20 books!"

    print(
        f"[3/5] Verified 0% Book Leakage across 20 books: "
        f"Train={len(by_split['train'])}p ({len(books_by_split['train'])} books), "
        f"Val={len(by_split['val'])}p ({len(books_by_split['val'])} books), "
        f"Test={len(by_split['test'])}p ({len(books_by_split['test'])} books)."
    )

    # 4. Write Metadata Splits & Qwen2-VL SFT Splits
    for sp in ("train", "val", "test"):
        out_meta = OUT_SPLITS_DIR / f"{sp}_meta.jsonl"
        with open(out_meta, "w", encoding="utf-8") as f:
            for rec in by_split[sp]:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # Build SFT Train (Proposed Multi-Granularity + 20% Generic Prompt Dropout) & Ablation Generic
    sft_train_proposed = []
    sft_train_generic = []
    for rec in by_split["train"]:
        # Task 1: Short caption
        sft_train_proposed.append(
            make_qwen2vl_sft_entry(rec["id"], rec["image"], "short", rec["caption_short"], rec)
        )
        sft_train_generic.append(
            make_qwen2vl_sft_entry(rec["id"], rec["image"], "short", rec["caption_short"], rec)
        )

        # Task 2: Detail caption
        natural_mode = get_detail_mode_by_source(rec["source_branch"])
        chosen_mode = (
            "detail_generic"
            if rng.random() < GENERIC_PROMPT_DROPOUT_PROB
            else natural_mode
        )
        sft_train_proposed.append(
            make_qwen2vl_sft_entry(rec["id"], rec["image"], chosen_mode, rec["caption_detail"], rec)
        )
        sft_train_generic.append(
            make_qwen2vl_sft_entry(
                rec["id"], rec["image"], "detail_generic", rec["caption_detail"], rec
            )
        )

    rng.shuffle(sft_train_proposed)
    rng.shuffle(sft_train_generic)

    with open(OUT_SPLITS_DIR / "sft_train.jsonl", "w", encoding="utf-8") as f:
        for row in sft_train_proposed:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    with open(OUT_SPLITS_DIR / "sft_train_ablation_generic.jsonl", "w", encoding="utf-8") as f:
        for row in sft_train_generic:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Build SFT Val (both short and matched-mode detail for consistent val_loss tracking)
    sft_val = []
    for rec in by_split["val"]:
        sft_val.append(
            make_qwen2vl_sft_entry(rec["id"], rec["image"], "short", rec["caption_short"], rec)
        )
        val_mode = get_detail_mode_by_source(rec["source_branch"])
        sft_val.append(
            make_qwen2vl_sft_entry(rec["id"], rec["image"], val_mode, rec["caption_detail"], rec)
        )

    with open(OUT_SPLITS_DIR / "sft_val.jsonl", "w", encoding="utf-8") as f:
        for row in sft_val:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Build Test Evaluation Prompts:
    # Includes short, unconditioned detail_generic (strict zero-metadata protocol),
    # and verbosity-controlled detail (user-selected verbosity protocol)
    eval_test_rows = []
    for rec in by_split["test"]:
        matched_detail_mode = get_detail_mode_by_source(rec["source_branch"])
        eval_test_rows.append(
            {
                "page_id": rec["id"],
                "image": rec["image"],
                "book_id": rec["book_id"],
                "collection": rec["collection"],
                "subject": rec["subject"],
                "grade": rec["grade"],
                "source_branch": rec["source_branch"],
                "width": rec["width"],
                "height": rec["height"],
                "has_question_mark": rec["has_question_mark"],
                "has_hoc10_watermark_mention": rec["has_hoc10_watermark_mention"],
                "system_prompt": SYSTEM_PROMPT_VI,
                "prompt_short": PROMPTS_VI["short"],
                "prompt_detail_unconditioned": PROMPTS_VI["detail_generic"],
                "prompt_detail_controlled": PROMPTS_VI[matched_detail_mode],
                "controlled_mode_name": matched_detail_mode,
                "reference_short": rec["caption_short"],
                "reference_detail": rec["caption_detail"],
            }
        )

    with open(OUT_SPLITS_DIR / "eval_test_prompts.jsonl", "w", encoding="utf-8") as f:
        for row in eval_test_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # 5. Save Audit Report & Filtered Pages Log
    with open(OUT_ROOT / "removed_blank_pages.json", "w", encoding="utf-8") as f:
        json.dump(
            {"blank_pages": removed_blanks, "sha256_duplicates": removed_sha_dups},
            f,
            ensure_ascii=False,
            indent=2,
        )

    split_summary = {}
    for sp in ("train", "val", "test"):
        arr = by_split[sp]
        s1 = sum(1 for r in arr if r["source_branch"] == "set1_ctst_kntt")
        s2 = sum(1 for r in arr if r["source_branch"] == "set2_canhdieu")
        split_summary[sp] = {
            "num_books": len(books_by_split[sp]),
            "books": sorted(books_by_split[sp]),
            "num_pages": len(arr),
            "num_sft_pairs": len(arr) * 2,
            "set1_pages": s1,
            "set2_pages": s2,
            "set1_ratio": round(s1 / len(arr), 4),
            "subjects": dict(Counter(r["subject"] for r in arr)),
            "grades": dict(Counter(r["grade"] for r in arr)),
            "collections": dict(Counter(r["collection"] for r in arr)),
            "avg_short_words": round(sum(r["short_word_count"] for r in arr) / len(arr), 2),
            "avg_detail_words": round(sum(r["detail_word_count"] for r in arr) / len(arr), 2),
        }

    audit_report = {
        "raw_total_pages": len(raw_records),
        "removed_blank_pages_count": len(removed_blanks),
        "removed_blank_page_ids": [b["id"] for b in removed_blanks],
        "removed_sha256_duplicates_count": len(removed_sha_dups),
        "removed_sha256_duplicates": removed_sha_dups,
        "clean_total_pages": len(clean_records),
        "clean_total_sft_pairs": len(clean_records) * 2,
        "markdown_bold_cleaned_records": md_cleaned_count,
        "pages_with_question_marks": sum(1 for r in clean_records if r["has_question_mark"]),
        "pages_with_hoc10_watermark_in_gt": sum(
            1 for r in clean_records if r["has_hoc10_watermark_mention"]
        ),
        "image_resolutions_top10": dict(resolutions.most_common(10)),
        "est_visual_tokens_min_avg_max": [
            min(pixel_token_estimates),
            round(sum(pixel_token_estimates) / len(pixel_token_estimates), 1),
            max(pixel_token_estimates),
        ],
        "splits": split_summary,
    }

    with open(OUT_ROOT / "dataset_audit_report.json", "w", encoding="utf-8") as f:
        json.dump(audit_report, f, ensure_ascii=False, indent=2)

    print(f"[4/5] Exported SFT & Evaluation JSONL files to: {OUT_SPLITS_DIR}")
    print(f"[5/5] Saved full audit report to: {OUT_ROOT / 'dataset_audit_report.json'}")


if __name__ == "__main__":
    main()
