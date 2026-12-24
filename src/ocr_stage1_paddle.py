"""Stage 1 of V3 Hybrid OCR-Grounded VLM: Vietnamese Specialized OCR (`PaddleOCR-VL-1.6-Vietnamese-Merged`).

Purpose:
- Optional Stage-1 Vietnamese OCR extractor for the V3 Hybrid OCR-Grounded VLM pipeline.
- IMPORTANT (verified locally on 5 unseen Vietnamese textbook Test pages):
  Base `PaddlePaddle/PaddleOCR-VL-1.5` (ungated) exhibits heavy Vietnamese diacritic errors
  (e.g. "DÙNG"->"DỪNG", "số"->"sổ", "ĐỌC"->"ĐỘC", "thầy"->"thấy", 42.1% NumRec on Math 3 p.83)
  and performs WORSE than fine-tuned `Qwen2-VL-2B V7`!
  Only enable Stage-1 OCR grounding with a Vietnamese-fine-tuned model such as
  `tieubaoca/PaddleOCR-VL-1.6-Vietnamese-Merged` (gated Apache-2.0, reported 6.6% CER vs 23.4% base)
  using `HF_TOKEN` once granted access.
"""

import argparse
import json
import os
import re
import time
from pathlib import Path
from typing import Dict, List

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import torch
from PIL import Image
from transformers import AutoModelForCausalLM, AutoProcessor

DEFAULT_MODEL_ID = "PaddlePaddle/PaddleOCR-VL-1.5"
_NUM_RE = re.compile(r"\d+")


def resize_cap(img: Image.Image, max_edge: int) -> Image.Image:
    w, h = img.size
    longest = max(w, h)
    if longest <= max_edge:
        return img
    scale = max_edge / float(longest)
    return img.resize((max(32, int(w * scale)), max(32, int(h * scale))), Image.BICUBIC)


def split_overlapping_bands(img: Image.Image, tile_rows: int = 2, overlap_ratio: float = 0.08) -> List[Image.Image]:
    if tile_rows <= 1:
        return [img]
    w, h = img.size
    band_h = h / tile_rows
    ov = int(band_h * overlap_ratio)
    bands = []
    for i in range(tile_rows):
        y0 = max(0, int(i * band_h) - (ov if i > 0 else 0))
        y1 = min(h, int((i + 1) * band_h) + (ov if i < tile_rows - 1 else 0))
        bands.append(img.crop((0, y0, w, y1)))
    return bands


def deduplicate_overlap_lines(blocks: List[str]) -> str:
    seen = set()
    lines_out = []
    for blk in blocks:
        for raw_line in blk.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            key = re.sub(r"\s+", " ", line.lower())
            if len(key) >= 12 and key in seen:
                continue
            seen.add(key)
            lines_out.append(line)
    return "\n".join(lines_out)


@torch.inference_mode()
def run_ocr_on_crop(model, processor, pil_img: Image.Image, prompt_text: str, max_new_tokens: int, device: str) -> str:
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": "crop.png"},
                {"type": "text", "text": prompt_text},
            ],
        }
    ]
    prompt = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = processor(text=[prompt], images=[pil_img], return_tensors="pt")
    inputs = {k: v.to(device) for k, v in inputs.items()}
    prompt_len = inputs["input_ids"].shape[1]

    gen = model.generate(
        **inputs,
        do_sample=False,
        num_beams=1,
        max_new_tokens=max_new_tokens,
        use_cache=True,
    )
    out = processor.batch_decode(
        gen[:, prompt_len:],
        skip_special_tokens=True,
        clean_up_tokenization_spaces=False,
    )[0].strip()
    del inputs, gen
    if device == "cuda":
        torch.cuda.empty_cache()
    return out


def build_grounded_vlm_prompt(base_prompt: str, ocr_text: str) -> str:
    """Inject Stage-1 verified Vietnamese OCR into Qwen3-VL / Qwen2-VL pedagogical prompt."""
    clean_ocr = (ocr_text or "").strip()
    if not clean_ocr:
        return base_prompt
    return (
        f"{base_prompt}\n\n"
        "[VĂN BẢN OCR THAM CHIẾU TỪ TẦNG NHẬN DIỆN CHUYÊN DỤNG — "
        "ưu tiên giữ nguyên chính xác chữ in, dấu tiếng Việt và con số từ bản OCR này nếu khớp với ảnh, "
        "đồng thời mô tả hình minh họa, bố cục không gian và tuyệt đối KHÔNG tự giải các ô trống/dấu ?:]\n"
        f"{clean_ocr}"
    )


def main():
    parser = argparse.ArgumentParser(description="Run Stage-1 Vietnamese OCR (PaddleOCR-VL-1.6-Vietnamese-Merged).")
    parser.add_argument("--model_id", type=str, default=DEFAULT_MODEL_ID)
    parser.add_argument("--image_dir", type=str, default="demo_web/assets/images")
    parser.add_argument("--ref_jsonl", type=str, default="Data/Processed_SGK_VI/splits/eval_test_prompts.jsonl")
    parser.add_argument("--out_json", type=str, default="outputs/metrics/paddle_ocr_v3_test5.json")
    parser.add_argument("--prompt_text", type=str, default="OCR:")
    parser.add_argument("--max_edge", type=int, default=1024)
    parser.add_argument("--tile_rows", type=int, default=2)
    parser.add_argument("--max_new_tokens", type=int, default=768)
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if (device == "cuda" and torch.cuda.is_bf16_supported()) else torch.float16
    print(f"Loading {args.model_id} on {device} ({dtype}) | max_edge={args.max_edge} | tile_rows={args.tile_rows}...")

    processor = AutoProcessor.from_pretrained(args.model_id, trust_remote_code=True, use_fast=False)
    model = AutoModelForCausalLM.from_pretrained(
        args.model_id,
        trust_remote_code=True,
        torch_dtype=dtype,
        attn_implementation="eager",
    ).to(device).eval()

    refs = {}
    ref_path = Path(args.ref_jsonl)
    if ref_path.exists():
        for line in open(ref_path, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                refs[r["page_id"]] = r["reference_detail"]

    img_dir = Path(args.image_dir)
    img_paths = sorted(p for p in img_dir.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"})
    results: List[Dict] = []

    for p in img_paths:
        src = Image.open(p).convert("RGB")
        bands = split_overlapping_bands(src, tile_rows=args.tile_rows)
        t0 = time.perf_counter()
        band_texts = []
        for bi, band in enumerate(bands):
            crop = resize_cap(band, args.max_edge)
            txt = run_ocr_on_crop(model, processor, crop, args.prompt_text, args.max_new_tokens, device)
            band_texts.append(txt)
        merged_ocr = deduplicate_overlap_lines(band_texts)
        elapsed = round(time.perf_counter() - t0, 2)

        ref_txt = refs.get(p.stem, "")
        ref_nums = set(_NUM_RE.findall(ref_txt))
        ocr_nums = set(_NUM_RE.findall(merged_ocr))
        num_rec = round(100.0 * len(ref_nums & ocr_nums) / len(ref_nums), 1) if ref_nums else None
        has_so_lon = ("số lớn" in merged_ocr.lower()) if "page_084" in p.stem else None
        has_so_lon_typo = ("số lợn" in merged_ocr.lower()) if "page_084" in p.stem else None

        rec = {
            "page_id": p.stem,
            "orig_size": list(src.size),
            "tile_rows": args.tile_rows,
            "latency_sec": elapsed,
            "char_count": len(merged_ocr),
            "word_count": len(merged_ocr.split()),
            "numeric_recall_vs_ref_pct": num_rec,
            "has_exact_so_lon": has_so_lon,
            "has_so_lon_typo": has_so_lon_typo,
            "ocr_text": merged_ocr,
        }
        results.append(rec)
        print(
            f"  {p.stem:42s} | {elapsed:5.2f}s | {len(merged_ocr.split()):3d}w | "
            f"NumRec={num_rec}% | so_lon={has_so_lon} (typo={has_so_lon_typo})"
        )

    peak_vram = round(torch.cuda.max_memory_allocated() / (1024**3), 2) if device == "cuda" else 0.0
    out_path = Path(args.out_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "model_id": args.model_id,
        "device": device,
        "dtype": str(dtype),
        "peak_vram_gb": peak_vram,
        "results": results,
    }
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"DONE! Peak VRAM: {peak_vram} GB -> {out_path}")


if __name__ == "__main__":
    main()
