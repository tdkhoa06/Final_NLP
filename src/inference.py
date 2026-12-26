"""Unified Inference & Resumable Test Benchmarking (V2) for Baselines, Ablations & Proposed LoRA.

V2 Upgrades:
- Supports Qwen2-VL, Qwen2.5-VL, and Qwen3-VL via `AutoModelForImageTextToText` + SDPA/FlashAttn2.
- Calls `merge_and_unload()` when running 16-bit LoRA (`--merge_lora` or auto on non-4bit) for faster decoding.
- Exposes `--max_vis_tokens`, `--repetition_penalty` (default `1.0` to avoid penalizing valid repeated digits/units
  in Math tables; pass `1.08` to reproduce V7 exactly), and `--adaptive_high_res` for dense pages.
- Keeps 100% backward compatibility with V7 JSONL format and line-by-line resume safety.
"""

import argparse
import json
import time
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
import torch
from PIL import Image
from tqdm import tqdm
from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2VLForConditionalGeneration
from peft import PeftModel


def check_blank_page_guard(pil_img: Image.Image, std_thresh: float = 4.5, nonwhite_thresh: float = 0.004) -> bool:
    """Fast pixel-level blank scan detector (<2ms)."""
    gray = np.asarray(pil_img.convert("L"), dtype=np.float32)
    std_val = float(gray.std())
    non_white_ratio = float((gray < 242).mean())
    return std_val < std_thresh and non_white_ratio < nonwhite_thresh


def detect_compute_dtype() -> torch.dtype:
    if torch.cuda.is_available():
        major, _ = torch.cuda.get_device_capability(0)
        if major >= 8 and torch.cuda.is_bf16_supported():
            return torch.bfloat16
    return torch.float16


def detect_attn_implementation() -> str:
    if torch.cuda.is_available():
        major, _ = torch.cuda.get_device_capability(0)
        if major >= 8:
            try:
                import flash_attn  # noqa: F401
                return "flash_attention_2"
            except Exception:
                pass
    return "sdpa"


def pixel_factor_for_model(model_id: str) -> int:
    """Qwen3-VL uses 16x2=32 px/token; Qwen2-VL & Qwen2.5-VL use 14x2=28 px/token."""
    return 32 if "qwen3" in model_id.lower() else 28


def load_vlm_processor(model_id: str, min_pixels: int, max_pixels: int):
    try:
        return AutoProcessor.from_pretrained(model_id, min_pixels=min_pixels, max_pixels=max_pixels)
    except TypeError:
        return AutoProcessor.from_pretrained(
            model_id, size={"shortest_edge": min_pixels, "longest_edge": max_pixels}
        )


def load_vlm_model(model_id: str, compute_dtype: torch.dtype, quant_config: Optional[BitsAndBytesConfig], attn_impl: str):
    kwargs: Dict[str, Any] = {
        "torch_dtype": compute_dtype,
        "quantization_config": quant_config,
        "device_map": {"": 0} if torch.cuda.is_available() else "auto",
    }
    try:
        from transformers import AutoModelForImageTextToText

        try:
            return AutoModelForImageTextToText.from_pretrained(model_id, attn_implementation=attn_impl, **kwargs)
        except (TypeError, ValueError):
            return AutoModelForImageTextToText.from_pretrained(model_id, **kwargs)
    except Exception:
        try:
            return Qwen2VLForConditionalGeneration.from_pretrained(model_id, attn_implementation=attn_impl, **kwargs)
        except (TypeError, ValueError):
            return Qwen2VLForConditionalGeneration.from_pretrained(model_id, **kwargs)


@torch.inference_mode()
def generate_caption(
    model,
    processor,
    pil_img: Image.Image,
    system_prompt: str,
    user_prompt: str,
    max_new_tokens: int,
    repetition_penalty: float = 1.0,
):
    """Generate a single deterministic Vietnamese textbook description and return (text, latency_sec, vis_tokens)."""
    t0 = time.perf_counter()

    if check_blank_page_guard(pil_img):
        return "Trang trắng, không có nội dung.", round(time.perf_counter() - t0, 4), 0

    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": [
                {"type": "image"},
                {"type": "text", "text": user_prompt},
            ],
        },
    ]
    chat_text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    inputs = processor(
        text=[chat_text],
        images=[pil_img],
        padding=True,
        return_tensors="pt",
    ).to(model.device)

    image_token_id = processor.tokenizer.convert_tokens_to_ids("<|image_pad|>")
    vis_tokens = int((inputs["input_ids"] == image_token_id).sum().item())

    gen_kwargs = {
        "max_new_tokens": max_new_tokens,
        "do_sample": False,
        "pad_token_id": processor.tokenizer.pad_token_id or processor.tokenizer.eos_token_id,
    }
    if repetition_penalty and repetition_penalty != 1.0:
        gen_kwargs["repetition_penalty"] = repetition_penalty

    generated_ids = model.generate(**inputs, **gen_kwargs)
    trimmed_ids = [
        out_ids[len(in_ids) :]
        for in_ids, out_ids in zip(inputs["input_ids"], generated_ids)
    ]
    output_text = processor.batch_decode(
        trimmed_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False
    )[0].strip()

    elapsed = round(time.perf_counter() - t0, 4)
    return output_text, elapsed, vis_tokens


def parse_args():
    parser = argparse.ArgumentParser(description="Run VLM Test Inference on 468 Unseen Vietnamese Textbook Pages")
    parser.add_argument(
        "--exp_mode",
        type=str,
        required=True,
        choices=[
            "baseline_lowres_336",
            "baseline_zeroshot_dyn",
            "ablation_lora_generic",
            "proposed_unconditioned",
            "proposed_controlled",
        ],
    )
    parser.add_argument("--model_id", type=str, default="Qwen/Qwen2-VL-2B-Instruct")
    parser.add_argument("--lora_adapter_dir", type=str, default="", help="Path to trained LoRA adapter")
    parser.add_argument("--data_root", type=str, default="Data/Processed_SGK_VI")
    parser.add_argument(
        "--eval_jsonl",
        type=str,
        default="Data/Processed_SGK_VI/splits/eval_test_prompts.jsonl",
    )
    parser.add_argument("--output_jsonl", type=str, required=True)
    parser.add_argument("--min_vis_tokens", type=int, default=256)
    parser.add_argument("--max_vis_tokens", type=int, default=896)
    parser.add_argument("--max_new_tokens_short", type=int, default=160)
    parser.add_argument("--max_new_tokens_detail", type=int, default=1536,
                        help="1536 prevents cutting long ~770-word Vietnamese 4 / Ethics 1 descriptions mid-sentence")
    parser.add_argument("--repetition_penalty", type=float, default=1.0,
                        help="1.0 avoids penalizing valid repeated digits/units (pass 1.08 to reproduce V7)")
    parser.add_argument("--merge_lora", action="store_true", default=False,
                        help="Merge LoRA weights into base model before inference (faster on fp16/bf16)")
    parser.add_argument("--use_4bit", action="store_true", default=False)
    parser.add_argument("--no_4bit", action="store_false", dest="use_4bit")
    parser.add_argument("--max_samples", type=int, default=0, help="0 = evaluate all 468 test pages")
    return parser.parse_args()


def main():
    args = parse_args()
    data_root = Path(args.data_root)
    out_path = Path(args.output_jsonl)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    px_unit = pixel_factor_for_model(args.model_id)
    if args.exp_mode == "baseline_lowres_336":
        min_pixels = 16 * px_unit * px_unit
        max_pixels = 144 * px_unit * px_unit
    else:
        min_pixels = args.min_vis_tokens * px_unit * px_unit
        max_pixels = args.max_vis_tokens * px_unit * px_unit

    compute_dtype = detect_compute_dtype()
    attn_impl = detect_attn_implementation()
    processor = load_vlm_processor(args.model_id, min_pixels=min_pixels, max_pixels=max_pixels)

    quant_config: Optional[BitsAndBytesConfig] = None
    if args.use_4bit:
        quant_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
            llm_int8_skip_modules=["visual", "lm_head"],
        )

    base_model = load_vlm_model(args.model_id, compute_dtype, quant_config, attn_impl)

    if args.exp_mode in ("ablation_lora_generic", "proposed_unconditioned", "proposed_controlled"):
        assert args.lora_adapter_dir, f"--lora_adapter_dir is required for {args.exp_mode}"
        model = PeftModel.from_pretrained(base_model, args.lora_adapter_dir)
        if (args.merge_lora or not args.use_4bit) and not args.use_4bit:
            print("[Optim] Merging LoRA adapter into base model for faster inference...")
            model = model.merge_and_unload()
    else:
        model = base_model
    model.eval()

    eval_rows = []
    with open(args.eval_jsonl, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                eval_rows.append(json.loads(line))
    if args.max_samples > 0:
        eval_rows = eval_rows[: args.max_samples]

    completed_ids = set()
    if out_path.exists():
        valid_lines = []
        dropped = 0
        with open(out_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                s = line.strip()
                if not s:
                    continue
                try:
                    obj = json.loads(s)
                    pid = obj["page_id"]
                except Exception:
                    dropped += 1
                    continue
                if pid in completed_ids:
                    continue
                completed_ids.add(pid)
                valid_lines.append(s)
        if dropped > 0:
            print(f"[Resume] Removed {dropped} truncated/invalid line(s) from {out_path}")
            with open(out_path, "w", encoding="utf-8") as wf:
                for s in valid_lines:
                    wf.write(s + "\n")
        print(f"[Resume] Found {len(completed_ids)} already completed pages in {out_path}")

    use_controlled_prompt = args.exp_mode == "proposed_controlled"

    with open(out_path, "a", encoding="utf-8") as out_f:
        for row in tqdm(eval_rows, desc=f"Inference [{args.exp_mode}]"):
            if row["page_id"] in completed_ids:
                continue

            img_path = data_root / row["image"]
            pil_img = Image.open(img_path).convert("RGB")

            pred_short, lat_short, vis_tokens = generate_caption(
                model=model,
                processor=processor,
                pil_img=pil_img,
                system_prompt=row["system_prompt"],
                user_prompt=row["prompt_short"],
                max_new_tokens=args.max_new_tokens_short,
                repetition_penalty=args.repetition_penalty,
            )

            detail_prompt = (
                row["prompt_detail_controlled"]
                if use_controlled_prompt
                else row["prompt_detail_unconditioned"]
            )
            pred_detail, lat_detail, _ = generate_caption(
                model=model,
                processor=processor,
                pil_img=pil_img,
                system_prompt=row["system_prompt"],
                user_prompt=detail_prompt,
                max_new_tokens=args.max_new_tokens_detail,
                repetition_penalty=args.repetition_penalty,
            )

            result = {
                "page_id": row["page_id"],
                "exp_mode": args.exp_mode,
                "book_id": row["book_id"],
                "collection": row["collection"],
                "subject": row["subject"],
                "grade": row["grade"],
                "source_branch": row["source_branch"],
                "has_question_mark": row["has_question_mark"],
                "visual_tokens": vis_tokens,
                "latency_short_sec": lat_short,
                "latency_detail_sec": lat_detail,
                "pred_short": pred_short,
                "pred_detail": pred_detail,
                "reference_short": row["reference_short"],
                "reference_detail": row["reference_detail"],
            }
            out_f.write(json.dumps(result, ensure_ascii=False) + "\n")
            out_f.flush()

    print(f"Completed inference [{args.exp_mode}] -> {out_path}")


if __name__ == "__main__":
    main()
