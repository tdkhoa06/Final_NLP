"""Production Fine-Tuning Script (V2) for Qwen2-VL / Qwen2.5-VL / Qwen3-VL with LoRA / QLoRA.

Grounded in:
- Wang et al. (2024), Qwen2-VL & Qwen2.5-VL / Qwen3-VL (DeepStack + Interleaved M-RoPE).
- Hu et al. (ICLR 2022), LoRA & Dettmers et al. (NeurIPS 2023), QLoRA (4-bit NF4).

V2 Upgrades (fully backward-compatible with V7 CLI flags):
1. Model-Agnostic VLM Loading: Supports Qwen2-VL-2B, Qwen2.5-VL-3B, and Qwen3-VL-2B/4B
   via `AutoModelForImageTextToText` (with fallback to `Qwen2VLForConditionalGeneration`).
2. Single-Pass Vision Collator (~1.7-2x faster): Runs image resize/patchify ONCE per sample
   instead of twice, computing exact assistant-header masking via `<|im_start|>assistant\\n`
   token subsequence matching.
3. Optional Cross-Modal Merger LoRA (`--train_merger_lora`): Adapts the vision-to-LLM
   projector alongside LLM decoder linear layers while keeping the ViT tower frozen.
4. Pedagogical Token-Weighted Cross-Entropy (`--pedagogical_loss_weight`): Optionally
   upweights digits, arithmetic symbols, units, and `?` blanks so gradients emphasize OCR
   precision and non-spoiling exercise prompts over generic filler prose.
5. Attention Acceleration: Uses `flash_attention_2` when available, otherwise PyTorch `sdpa`.
"""

import argparse
import json
import math
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

# Prevent Hugging Face Trainer from wrapping 4-bit QLoRA in torch.nn.DataParallel on multi-GPU Kaggle T4x2
if "CUDA_VISIBLE_DEVICES" not in os.environ and "--no_4bit" not in sys.argv:
    os.environ["CUDA_VISIBLE_DEVICES"] = "0"

import torch
import torch.nn.functional as F
from PIL import Image
from torch.utils.data import Dataset
from transformers import (
    AutoProcessor,
    BitsAndBytesConfig,
    Qwen2VLForConditionalGeneration,
    Trainer,
    TrainingArguments,
    set_seed,
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training


LORA_LLM_TARGET_REGEX = (
    r"^(?!.*visual).*(?:q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)$"
)
# Also adapts vision->LLM projector/merger Linear layers while keeping ViT blocks & container modules frozen
LORA_LLM_AND_MERGER_TARGET_REGEX = (
    r"^(?:(?!.*visual).*(?:q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)"
    r"|.*(?:merger|deepstack_merger_list)(?:\.\d+)?\.(?:linear_fc1|linear_fc2|mlp\.0|mlp\.2))$"
)

# Digits, math operators, blanks, and core Vietnamese metric units for pedagogical weighting
_PEDAGOGICAL_TOKEN_RE = re.compile(
    r"(?:\d|\?|[\+\-×÷=><≤≥≠/%:]|^(?:kg|cm|dm|mm|km|ml|lít|mét|gam|đồng|giờ|phút|số)$)",
    re.IGNORECASE,
)


def detect_compute_dtype() -> torch.dtype:
    """Select native bf16 on Ampere/Ada/Hopper (SM >= 8.0) and fp16 on Turing T4 (SM 7.5)."""
    if torch.cuda.is_available():
        major, _ = torch.cuda.get_device_capability(0)
        if major >= 8 and torch.cuda.is_bf16_supported():
            return torch.bfloat16
    return torch.float16


def detect_attn_implementation() -> str:
    """Pick FlashAttention-2 when installed on SM >= 8.0, else PyTorch SDPA."""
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
    """Instantiate AutoProcessor with proper dynamic-resolution bounds across Qwen2/2.5/3-VL."""
    try:
        return AutoProcessor.from_pretrained(model_id, min_pixels=min_pixels, max_pixels=max_pixels)
    except TypeError:
        return AutoProcessor.from_pretrained(
            model_id, size={"shortest_edge": min_pixels, "longest_edge": max_pixels}
        )


def load_vlm_model(model_id: str, compute_dtype: torch.dtype, quant_config: Optional[BitsAndBytesConfig], attn_impl: str):
    """Load Qwen2-VL, Qwen2.5-VL, or Qwen3-VL seamlessly across transformers versions."""
    kwargs: Dict[str, Any] = {
        "torch_dtype": compute_dtype,
        "quantization_config": quant_config,
        "device_map": {"": 0} if torch.cuda.is_available() else "auto",
    }
    try:
        from transformers import AutoModelForImageTextToText

        try:
            return AutoModelForImageTextToText.from_pretrained(
                model_id, attn_implementation=attn_impl, **kwargs
            )
        except (TypeError, ValueError):
            return AutoModelForImageTextToText.from_pretrained(model_id, **kwargs)
    except Exception:
        try:
            return Qwen2VLForConditionalGeneration.from_pretrained(
                model_id, attn_implementation=attn_impl, **kwargs
            )
        except (TypeError, ValueError):
            return Qwen2VLForConditionalGeneration.from_pretrained(model_id, **kwargs)


def find_assistant_start_index(token_ids: List[int], header_ids: List[int]) -> int:
    """Return index immediately AFTER the last `<|im_start|>assistant\\n` marker."""
    h_len = len(header_ids)
    if h_len == 0 or len(token_ids) < h_len:
        return -1
    for i in range(len(token_ids) - h_len, -1, -1):
        if token_ids[i : i + h_len] == header_ids:
            return i + h_len
    return -1


def build_pedagogical_token_mask(tokenizer: Any) -> torch.Tensor:
    """Precompute a boolean lookup tensor over vocab marking digits, math symbols, units & `?`."""
    vocab_size = max(tokenizer.vocab_size, len(tokenizer))
    mask = torch.zeros(vocab_size, dtype=torch.bool)
    for tok_id in range(vocab_size):
        try:
            piece = tokenizer.decode([tok_id], skip_special_tokens=True).strip()
        except Exception:
            continue
        if piece and _PEDAGOGICAL_TOKEN_RE.search(piece):
            mask[tok_id] = True
    return mask


class TextbookSFTDataset(Dataset):
    """Loads Qwen-VL multimodal chat SFT JSONL generated by `prepare_dataset.py`."""

    def __init__(self, jsonl_path: Path, data_root: Path):
        self.data_root = Path(data_root)
        self.samples: List[Dict[str, Any]] = []
        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    self.samples.append(json.loads(line))

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        item = self.samples[idx]
        img_path = self.data_root / item["image"]
        return {
            "sample_id": item["sample_id"],
            "image_path": str(img_path),
            "messages": item["messages"],
        }


@dataclass
class Qwen2VLSFTCollator:
    """Fast single-pass multimodal collator with exact assistant-only loss masking."""

    processor: Any
    max_seq_length: int = 2816
    _assistant_header_ids: Optional[List[int]] = None

    def _get_header_ids(self) -> List[int]:
        if self._assistant_header_ids is None:
            self._assistant_header_ids = self.processor.tokenizer.encode(
                "<|im_start|>assistant\n", add_special_tokens=False
            )
        return self._assistant_header_ids

    def __call__(self, features: List[Dict[str, Any]]) -> Dict[str, torch.Tensor]:
        input_ids_list = []
        attention_mask_list = []
        labels_list = []
        mm_token_type_ids_list = []
        pixel_values_list = []
        image_grid_thw_list = []

        pad_token_id = self.processor.tokenizer.pad_token_id
        if pad_token_id is None:
            pad_token_id = self.processor.tokenizer.eos_token_id
        header_ids = self._get_header_ids()

        for feat in features:
            pil_img = Image.open(feat["image_path"]).convert("RGB")
            messages = feat["messages"]
            full_text = self.processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=False
            )

            # Single-pass image preprocessing & patchify (nearly 2x faster than dual-pass)
            full_inputs = self.processor(
                text=[full_text],
                images=[pil_img],
                padding=False,
                truncation=True,
                max_length=self.max_seq_length,
                return_tensors="pt",
            )

            ids = full_inputs["input_ids"][0]
            mask = full_inputs["attention_mask"][0]
            labels = ids.clone()

            prompt_len = find_assistant_start_index(ids.tolist(), header_ids)
            if prompt_len < 0:
                # Safe fallback if chat template differs (e.g., future Qwen variants)
                prompt_text = self.processor.apply_chat_template(
                    messages[:-1], tokenize=False, add_generation_prompt=True
                )
                prompt_ids = self.processor.tokenizer(
                    prompt_text, add_special_tokens=False
                )["input_ids"]
                image_pad_id = self.processor.tokenizer.convert_tokens_to_ids("<|image_pad|>")
                vis_count = int((ids == image_pad_id).sum().item())
                prompt_vis = sum(1 for t in prompt_ids if t == image_pad_id)
                prompt_len = len(prompt_ids) + max(0, vis_count - prompt_vis)

            mask_upto = min(prompt_len, labels.shape[0])
            labels[:mask_upto] = -100

            input_ids_list.append(ids)
            attention_mask_list.append(mask)
            labels_list.append(labels)
            if "mm_token_type_ids" in full_inputs:
                mm_token_type_ids_list.append(full_inputs["mm_token_type_ids"][0])
            pixel_values_list.append(full_inputs["pixel_values"])
            image_grid_thw_list.append(full_inputs["image_grid_thw"])

        max_len = max(x.shape[0] for x in input_ids_list)
        batch_size = len(input_ids_list)

        padded_ids = torch.full((batch_size, max_len), pad_token_id, dtype=torch.long)
        padded_mask = torch.zeros((batch_size, max_len), dtype=torch.long)
        padded_labels = torch.full((batch_size, max_len), -100, dtype=torch.long)

        for i, (ids, mask, lbl) in enumerate(
            zip(input_ids_list, attention_mask_list, labels_list)
        ):
            L = ids.shape[0]
            padded_ids[i, :L] = ids
            padded_mask[i, :L] = mask
            padded_labels[i, :L] = lbl

        batch = {
            "input_ids": padded_ids,
            "attention_mask": padded_mask,
            "labels": padded_labels,
            "pixel_values": torch.cat(pixel_values_list, dim=0),
            "image_grid_thw": torch.cat(image_grid_thw_list, dim=0),
        }
        if len(mm_token_type_ids_list) == batch_size:
            padded_mm_types = torch.zeros((batch_size, max_len), dtype=torch.long)
            for i, mm_types in enumerate(mm_token_type_ids_list):
                L = mm_types.shape[0]
                padded_mm_types[i, :L] = mm_types
            batch["mm_token_type_ids"] = padded_mm_types
        return batch


class PedagogicalWeightedTrainer(Trainer):
    """Custom Trainer upweighting digits, math symbols, units & `?` blanks inside CE loss."""

    def __init__(self, *args, ped_token_mask: Optional[torch.Tensor] = None, ped_weight: float = 1.0, **kwargs):
        super().__init__(*args, **kwargs)
        self.ped_token_mask = ped_token_mask
        self.ped_weight = float(ped_weight)

    def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
        if self.ped_token_mask is None or self.ped_weight <= 1.0:
            return super().compute_loss(model, inputs, return_outputs=return_outputs, num_items_in_batch=num_items_in_batch)

        labels = inputs.get("labels")
        outputs = model(**{k: v for k, v in inputs.items() if k != "labels"})
        logits = outputs.get("logits")

        shift_logits = logits[..., :-1, :].contiguous()
        shift_labels = labels[..., 1:].contiguous()

        per_tok_loss = F.cross_entropy(
            shift_logits.view(-1, shift_logits.size(-1)),
            shift_labels.view(-1),
            ignore_index=-100,
            reduction="none",
        )
        valid = shift_labels.view(-1) != -100
        weights = torch.ones_like(per_tok_loss)
        if valid.any():
            safe_ids = shift_labels.view(-1).clamp(min=0, max=self.ped_token_mask.numel() - 1)
            mask_dev = self.ped_token_mask.to(safe_ids.device)
            is_ped = mask_dev[safe_ids] & valid
            weights = torch.where(is_ped, torch.full_like(weights, self.ped_weight), weights)
            denom = weights[valid].sum().clamp(min=1e-6)
            loss = (per_tok_loss[valid] * weights[valid]).sum() / denom
        else:
            loss = per_tok_loss.sum() * 0.0

        return (loss, outputs) if return_outputs else loss


def find_latest_complete_checkpoint(output_dir: str) -> Optional[str]:
    """Return the highest-step checkpoint-* containing valid trainer, adapter, and optimizer state."""
    root = Path(output_dir)
    if not root.exists():
        return None
    candidates: List[tuple[int, Path]] = []
    for p in sorted(root.iterdir()):
        if not p.is_dir():
            continue
        m = re.fullmatch(r"checkpoint-(\d+)", p.name)
        if not m:
            continue
        step = int(m.group(1))
        required_files = [
            p / "trainer_state.json",
            p / "adapter_config.json",
            p / "optimizer.pt",
            p / "scheduler.pt",
        ]
        missing = [f.name for f in required_files if not f.is_file() or f.stat().st_size == 0]
        if (p / "optimizer.pt").is_file() and (p / "optimizer.pt").stat().st_size <= 1024:
            missing.append("optimizer.pt (truncated)")
        adapter_ok = any(
            (p / fname).is_file() and (p / fname).stat().st_size > 1024
            for fname in ("adapter_model.safetensors", "adapter_model.bin")
        )
        if not adapter_ok:
            missing.append("adapter_model.safetensors/bin")
        if missing:
            print(f"[Resume] Skipping incomplete checkpoint {p.name}: missing/empty {missing}")
            continue
        try:
            state = json.loads((p / "trainer_state.json").read_text(encoding="utf-8"))
            json.loads((p / "adapter_config.json").read_text(encoding="utf-8"))
            if "global_step" not in state:
                raise ValueError("missing global_step")
        except Exception as exc:
            print(f"[Resume] Skipping corrupted checkpoint {p.name}: {exc}")
            continue
        candidates.append((step, p))
    if not candidates:
        print("[Resume] No valid complete checkpoint-* found; starting from scratch.")
        return None
    best_step, best_path = max(candidates, key=lambda item: item[0])
    print(f"[Resume] Resuming from latest complete checkpoint: {best_path} (step {best_step})")
    return str(best_path)


def parse_args():
    parser = argparse.ArgumentParser(description="Fine-tune Qwen2/2.5/3-VL with LoRA on Vietnamese Textbooks")
    parser.add_argument("--model_id", type=str, default="Qwen/Qwen2-VL-2B-Instruct")
    parser.add_argument("--data_root", type=str, default="Data/Processed_SGK_VI")
    parser.add_argument("--train_jsonl", type=str, default="Data/Processed_SGK_VI/splits/sft_train.jsonl")
    parser.add_argument("--val_jsonl", type=str, default="Data/Processed_SGK_VI/splits/sft_val.jsonl")
    parser.add_argument("--output_dir", type=str, default="outputs/checkpoints/qwen2vl_2b_lora_multigran")
    parser.add_argument("--min_vis_tokens", type=int, default=256)
    parser.add_argument("--max_vis_tokens", type=int, default=896)
    parser.add_argument("--max_seq_length", type=int, default=2816)
    parser.add_argument("--use_4bit", action="store_true", default=True)
    parser.add_argument("--no_4bit", action="store_false", dest="use_4bit")
    parser.add_argument("--lora_r", type=int, default=16)
    parser.add_argument("--lora_alpha", type=int, default=32)
    parser.add_argument("--lora_dropout", type=float, default=0.05)
    parser.add_argument("--train_merger_lora", action="store_true", default=False,
                        help="Also attach LoRA to vision->LLM merger projector (keeps ViT blocks frozen)")
    parser.add_argument("--pedagogical_loss_weight", type=float, default=1.0,
                        help=">1.0 (e.g. 1.8) upweights digits, math ops, units & '?' in CE loss")
    parser.add_argument("--epochs", type=float, default=3.0)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--per_device_batch_size", type=int, default=1)
    parser.add_argument("--grad_accum_steps", type=int, default=16)
    parser.add_argument("--eval_steps", type=int, default=110)
    parser.add_argument("--save_steps", type=int, default=110)
    parser.add_argument("--max_train_samples", type=int, default=0, help="0 = full training set")
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main():
    args = parse_args()
    set_seed(args.seed)

    compute_dtype = detect_compute_dtype()
    attn_impl = detect_attn_implementation()
    use_bf16 = compute_dtype == torch.bfloat16
    px_unit = pixel_factor_for_model(args.model_id)
    min_pixels = args.min_vis_tokens * px_unit * px_unit
    max_pixels = args.max_vis_tokens * px_unit * px_unit

    print("=== Qwen-VL LoRA Fine-Tuning (V2) ===")
    print(f"Model: {args.model_id} | 4-bit QLoRA: {args.use_4bit} | dtype: {compute_dtype} | attn: {attn_impl} | px/tok: {px_unit}x{px_unit}")
    print(f"Visual Budget: [{args.min_vis_tokens}, {args.max_vis_tokens}] | Merger LoRA: {args.train_merger_lora} | PedWeight: {args.pedagogical_loss_weight}")

    processor = load_vlm_processor(args.model_id, min_pixels=min_pixels, max_pixels=max_pixels)

    quant_config = None
    if args.use_4bit:
        quant_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
            # Keep vision tower & lm_head in native fp16/bf16: fixes T4 SM 7.5 cuBLASLt
            # CUBLAS_STATUS_NOT_SUPPORTED in Qwen3-VL ViT qkv AND preserves lossless OCR features.
            llm_int8_skip_modules=["visual", "lm_head"],
        )

    model = load_vlm_model(args.model_id, compute_dtype, quant_config, attn_impl)
    # Fail-fast sanity log confirming visual tower stayed native fp16/bf16 (not Linear4bit)
    for mn, mod in model.named_modules():
        if "visual" in mn and mn.endswith("qkv"):
            print(f"[Sanity] {mn} -> {type(mod).__name__} (dtype={getattr(getattr(mod, 'weight', None), 'dtype', None)})")
            break
    model.config.use_cache = False
    if args.use_4bit:
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    else:
        model.gradient_checkpointing_enable()
    model.enable_input_require_grads()

    target_regex = (
        LORA_LLM_AND_MERGER_TARGET_REGEX if args.train_merger_lora else LORA_LLM_TARGET_REGEX
    )
    lora_config = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        lora_dropout=args.lora_dropout,
        target_modules=target_regex,
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    trainable_params, all_params = model.get_nb_trainable_parameters()

    train_dataset = TextbookSFTDataset(Path(args.train_jsonl), Path(args.data_root))
    val_dataset = TextbookSFTDataset(Path(args.val_jsonl), Path(args.data_root))
    if args.max_train_samples > 0:
        train_dataset.samples = train_dataset.samples[: args.max_train_samples]

    collator = Qwen2VLSFTCollator(processor=processor, max_seq_length=args.max_seq_length)
    ped_mask = (
        build_pedagogical_token_mask(processor.tokenizer)
        if args.pedagogical_loss_weight > 1.0
        else None
    )
    if ped_mask is not None:
        print(f"Pedagogical token mask active: {int(ped_mask.sum().item())} tokens weighted x{args.pedagogical_loss_weight}")

    eff_batch = max(1, args.per_device_batch_size * args.grad_accum_steps)
    total_optim_steps = max(
        1, math.ceil(len(train_dataset) / eff_batch) * max(1, math.ceil(args.epochs))
    )
    warmup_steps = max(1, int(0.05 * total_optim_steps))

    eff_eval_steps = args.eval_steps
    eff_save_steps = args.save_steps
    can_load_best = eff_save_steps % eff_eval_steps == 0
    if not can_load_best:
        print(
            f"[Note] save_steps={eff_save_steps} is not a multiple of eval_steps={eff_eval_steps}; "
            "keeping frequent checkpoints and disabling load_best_model_at_end."
        )

    training_args = TrainingArguments(
        output_dir=args.output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.per_device_batch_size,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=args.grad_accum_steps,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=warmup_steps,
        weight_decay=0.01,
        bf16=use_bf16,
        fp16=not use_bf16,
        logging_steps=10,
        eval_strategy="steps",
        eval_steps=eff_eval_steps,
        save_strategy="steps",
        save_steps=eff_save_steps,
        save_total_limit=3,
        load_best_model_at_end=can_load_best,
        metric_for_best_model="eval_loss" if can_load_best else None,
        greater_is_better=False if can_load_best else None,
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        remove_unused_columns=False,
        dataloader_num_workers=0,
        report_to="none",
        seed=args.seed,
    )

    # Ensure single-GPU QLoRA never activates DataParallel even if CUDA_VISIBLE_DEVICES exposed 2 GPUs
    if args.use_4bit and hasattr(training_args, "_n_gpu"):
        training_args._n_gpu = 1
    trainer = PedagogicalWeightedTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        data_collator=collator,
        ped_token_mask=ped_mask,
        ped_weight=args.pedagogical_loss_weight,
    )

    t0 = time.time()
    resume_ckpt = find_latest_complete_checkpoint(args.output_dir)
    train_result = trainer.train(resume_from_checkpoint=resume_ckpt or False)
    elapsed_min = (time.time() - t0) / 60.0

    final_adapter_dir = Path(args.output_dir) / "final_lora_adapter"
    model.save_pretrained(str(final_adapter_dir))
    processor.save_pretrained(str(final_adapter_dir))

    peak_vram_gb = (
        torch.cuda.max_memory_allocated() / (1024**3)
        if torch.cuda.is_available()
        else 0.0
    )

    summary = {
        "model_id": args.model_id,
        "train_jsonl": args.train_jsonl,
        "train_samples": len(train_dataset),
        "val_samples": len(val_dataset),
        "trainable_params": trainable_params,
        "total_params": all_params,
        "trainable_pct": round(100.0 * trainable_params / all_params, 4),
        "lora_r": args.lora_r,
        "lora_alpha": args.lora_alpha,
        "train_merger_lora": args.train_merger_lora,
        "pedagogical_loss_weight": args.pedagogical_loss_weight,
        "attn_impl": attn_impl,
        "use_4bit": args.use_4bit,
        "min_vis_tokens": args.min_vis_tokens,
        "max_vis_tokens": args.max_vis_tokens,
        "epochs": args.epochs,
        "train_loss": round(float(train_result.training_loss), 4),
        "training_time_minutes": round(elapsed_min, 2),
        "peak_vram_gb": round(peak_vram_gb, 2),
        "final_adapter_dir": str(final_adapter_dir),
    }
    with open(Path(args.output_dir) / "training_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"=== Training Complete in {elapsed_min:.2f} min | Peak VRAM: {peak_vram_gb:.2f} GB ===")
    print(f"Saved final LoRA adapter to: {final_adapter_dir}")


if __name__ == "__main__":
    main()
