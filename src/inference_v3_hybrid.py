"""V3 Two-Stage OCR-Grounded VLM Inference (Highest-Accuracy Architecture for Textbooks).

Stage 1 (`--stage ocr`):
    Runs official open-weight `PaddlePaddle/PaddleOCR-VL-1.5` (0.9B, BF16/FP16,
    1.92 GB weights, Apache-2.0, ungated, 109 languages incl. Vietnamese + tables) over every page in `eval_test_prompts.jsonl` with overlapping
    vertical band tiling and line-by-line JSONL resume caching (`--ocr_cache`).
    Unloads completely before Stage 2 so peak VRAM stays minimal!

Stage 2 (`--stage caption`):
    Loads `Qwen/Qwen3-VL-4B-Instruct` (optionally with our V2 LoRA adapter from Kaggle V4)
    and injects the verified Stage-1 Vietnamese OCR reference into the pedagogical prompt via
    `build_grounded_vlm_prompt()` — preventing diacritic flips (`"Số lớn"` -> `"Số lợn"`),
    dropped table digits, and `hoc10.vn` watermark leaks while preserving visual layout & `?`.
"""

import argparse
import gc
import json
import sys
import time
from pathlib import Path
from typing import Dict

import torch
from PIL import Image
from tqdm import tqdm

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ocr_stage1_paddle import (
    DEFAULT_MODEL_ID as DEFAULT_OCR_MODEL,
    build_grounded_vlm_prompt,
    deduplicate_overlap_lines,
    resize_cap,
    run_ocr_on_crop,
    split_overlapping_bands,
)
from src.inference import (
    detect_attn_implementation,
    detect_compute_dtype,
    generate_caption,
    load_vlm_model,
    load_vlm_processor,
    pixel_factor_for_model,
)
from src.tts_accessibility import WATERMARK_SENTENCE_RE


def strip_watermark_from_ocr(ocr_text: str) -> str:
    """Drop scan watermark lines before handing OCR text to the VLM decoder."""
    lines = []
    for ln in (ocr_text or "").splitlines():
        if "hoc10.vn" in ln.lower():
            continue
        lines.append(ln)
    return "\n".join(lines).strip()


def run_stage1_ocr(args) -> None:
    from transformers import AutoModelForCausalLM, AutoProcessor

    cache_path = Path(args.ocr_cache)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    done_ids = set()
    if cache_path.exists():
        for line in open(cache_path, encoding="utf-8"):
            if line.strip():
                done_ids.add(json.loads(line)["page_id"])
        print(f"[Stage 1 Resume] {len(done_ids)} pages already cached in {cache_path}")

    eval_rows = [json.loads(l) for l in open(args.eval_jsonl, encoding="utf-8") if l.strip()]
    if args.max_samples > 0:
        eval_rows = eval_rows[: args.max_samples]
    todo = [r for r in eval_rows if r["page_id"] not in done_ids]
    if not todo:
        print("[Stage 1] All pages already OCR-cached!")
        return

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if (device == "cuda" and torch.cuda.is_bf16_supported()) else torch.float16
    print(f"[Stage 1] Loading {args.ocr_model_id} on {device} ({dtype}) for {len(todo)} pages...")
    processor = AutoProcessor.from_pretrained(args.ocr_model_id, trust_remote_code=True, use_fast=False)
    model = AutoModelForCausalLM.from_pretrained(
        args.ocr_model_id,
        trust_remote_code=True,
        torch_dtype=dtype,
        attn_implementation="eager",
    ).to(device).eval()

    data_root = Path(args.data_root)
    with open(cache_path, "a", encoding="utf-8") as fout:
        for row in tqdm(todo, desc="Stage 1 OCR"):
            src = Image.open(data_root / row["image"]).convert("RGB")
            bands = split_overlapping_bands(src, tile_rows=args.tile_rows)
            t0 = time.perf_counter()
            txts = [
                run_ocr_on_crop(model, processor, resize_cap(b, args.ocr_max_edge), "OCR:", args.ocr_max_new_tokens, device)
                for b in bands
            ]
            merged = strip_watermark_from_ocr(deduplicate_overlap_lines(txts))
            rec = {
                "page_id": row["page_id"],
                "ocr_latency_sec": round(time.perf_counter() - t0, 3),
                "ocr_text": merged,
            }
            fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fout.flush()

    del model, processor
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    print(f"[Stage 1] Done -> {cache_path}")


def run_stage2_caption(args) -> None:
    from peft import PeftModel
    from transformers import BitsAndBytesConfig

    cache_path = Path(args.ocr_cache)
    assert cache_path.exists(), f"Missing OCR cache {cache_path}; run --stage ocr first!"
    ocr_map: Dict[str, str] = {}
    for line in open(cache_path, encoding="utf-8"):
        if line.strip():
            obj = json.loads(line)
            ocr_map[obj["page_id"]] = obj["ocr_text"]

    out_path = Path(args.output_jsonl)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done_ids = set()
    if out_path.exists():
        for line in open(out_path, encoding="utf-8"):
            if line.strip():
                done_ids.add(json.loads(line)["page_id"])
        print(f"[Stage 2 Resume] {len(done_ids)} pages already generated in {out_path}")

    eval_rows = [json.loads(l) for l in open(args.eval_jsonl, encoding="utf-8") if l.strip()]
    if args.max_samples > 0:
        eval_rows = eval_rows[: args.max_samples]

    px_unit = pixel_factor_for_model(args.vlm_model_id)
    compute_dtype = detect_compute_dtype()
    attn_impl = detect_attn_implementation()
    processor = load_vlm_processor(
        args.vlm_model_id,
        min_pixels=args.min_vis_tokens * px_unit * px_unit,
        max_pixels=args.max_vis_tokens * px_unit * px_unit,
    )
    quant_config = None
    if args.use_4bit:
        quant_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
            llm_int8_skip_modules=["visual", "lm_head"],
        )
    base_model = load_vlm_model(args.vlm_model_id, compute_dtype, quant_config, attn_impl)
    if args.lora_adapter_dir:
        model = PeftModel.from_pretrained(base_model, args.lora_adapter_dir)
        if not args.use_4bit:
            model = model.merge_and_unload()
    else:
        model = base_model
    model.eval()

    data_root = Path(args.data_root)
    with open(out_path, "a", encoding="utf-8") as out_f:
        for row in tqdm(eval_rows, desc="Stage 2 Grounded VLM"):
            if row["page_id"] in done_ids:
                continue
            pil_img = Image.open(data_root / row["image"]).convert("RGB")
            ocr_ref = ocr_map.get(row["page_id"], "")

            short_prompt = build_grounded_vlm_prompt(row["prompt_short"], ocr_ref[:1600])
            detail_base = (
                row["prompt_detail_controlled"]
                if args.use_controlled_prompt
                else row["prompt_detail_unconditioned"]
            )
            detail_prompt = build_grounded_vlm_prompt(detail_base, ocr_ref[:3200])

            pred_short, lat_s, vis_tok = generate_caption(
                model, processor, pil_img, row["system_prompt"], short_prompt,
                max_new_tokens=150, repetition_penalty=args.repetition_penalty,
            )
            pred_detail, lat_d, _ = generate_caption(
                model, processor, pil_img, row["system_prompt"], detail_prompt,
                max_new_tokens=1050, repetition_penalty=args.repetition_penalty,
            )
            out_f.write(
                json.dumps(
                    {
                        "page_id": row["page_id"],
                        "exp_mode": args.exp_name,
                        "book_id": row["book_id"],
                        "collection": row["collection"],
                        "subject": row["subject"],
                        "grade": row["grade"],
                        "source_branch": row["source_branch"],
                        "has_question_mark": row["has_question_mark"],
                        "visual_tokens": vis_tok,
                        "latency_short_sec": lat_s,
                        "latency_detail_sec": lat_d,
                        "ocr_chars_provided": len(ocr_ref),
                        "pred_short": pred_short,
                        "pred_detail": pred_detail,
                        "reference_short": row["reference_short"],
                        "reference_detail": row["reference_detail"],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            out_f.flush()
    print(f"[Stage 2] Done -> {out_path}")


def main():
    p = argparse.ArgumentParser(description="V3 Two-Stage OCR-Grounded VLM Inference")
    p.add_argument("--stage", choices=["ocr", "caption", "both"], default="both")
    p.add_argument("--ocr_model_id", type=str, default=DEFAULT_OCR_MODEL)
    p.add_argument("--ocr_cache", type=str, default="outputs/ocr_cache/paddle_v16_test468.jsonl")
    p.add_argument("--ocr_max_edge", type=int, default=1024)
    p.add_argument("--tile_rows", type=int, default=2)
    p.add_argument("--ocr_max_new_tokens", type=int, default=768)
    p.add_argument("--vlm_model_id", type=str, default="Qwen/Qwen3-VL-4B-Instruct")
    p.add_argument("--lora_adapter_dir", type=str, default="")
    p.add_argument("--data_root", type=str, default="Data/Processed_SGK_VI")
    p.add_argument("--eval_jsonl", type=str, default="Data/Processed_SGK_VI/splits/eval_test_prompts.jsonl")
    p.add_argument("--output_jsonl", type=str, default="outputs/predictions/v3_hybrid_controlled.jsonl")
    p.add_argument("--exp_name", type=str, default="v3_paddleocr_grounded_qwen3vl4b")
    p.add_argument("--min_vis_tokens", type=int, default=256)
    p.add_argument("--max_vis_tokens", type=int, default=1024)
    p.add_argument("--repetition_penalty", type=float, default=1.0)
    p.add_argument("--use_controlled_prompt", action="store_true", default=True)
    p.add_argument("--use_4bit", action="store_true", default=False)
    p.add_argument("--max_samples", type=int, default=0)
    args = p.parse_args()

    if args.stage in ("ocr", "both"):
        run_stage1_ocr(args)
    if args.stage in ("caption", "both"):
        run_stage2_caption(args)


if __name__ == "__main__":
    main()
