r"""Memory-Efficient Pedagogical DPO Fine-Tuning (V2) for Qwen-VL LoRA Adapters.

Eliminates three critical blind-accessibility failures after SFT:
1. Question spoiling (solving `?` blanks instead of preserving them).
2. Numeric / unit OCR hallucinations and ±1 counting drift.
3. Unwanted scan watermarks (`hoc10.vn`) or refusals.

Memory-Efficient Design (0 GB extra reference model VRAM!):
- Uses `with model.disable_adapter():` to compute exact frozen reference log-probabilities
  $\log \pi_{\text{ref}}(y \mid x)$ directly from the SFT-initialized base weights — OR when
  starting from an SFT LoRA adapter, loads a merged SFT base + fresh DPO LoRA adapter so
  $\pi_{\text{ref}}$ stays strictly fixed to the SFT policy while keeping total VRAM < 12 GB.
- Uses ONLY **train-split** on-policy rollouts (never test pages!) to prevent leakage.
"""

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List

import torch
import torch.nn.functional as F
from PIL import Image
from torch.utils.data import Dataset, DataLoader
from transformers import AutoProcessor, BitsAndBytesConfig, Qwen2VLForConditionalGeneration, get_cosine_schedule_with_warmup
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training

from src.train_qwen2vl_lora import (
    LORA_LLM_TARGET_REGEX,
    detect_attn_implementation,
    detect_compute_dtype,
    find_assistant_start_index,
    load_vlm_model,
    load_vlm_processor,
    pixel_factor_for_model,
)


class DPOPreferenceDataset(Dataset):
    """JSONL rows with `{image, system_prompt, user_prompt, chosen, rejected}`."""

    def __init__(self, jsonl_path: Path, data_root: Path):
        self.data_root = Path(data_root)
        self.rows: List[Dict[str, Any]] = []
        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    obj = json.loads(line)
                    assert "test" not in obj.get("split", "").lower(), "Refusing to train DPO on test split!"
                    self.rows.append(obj)

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        return self.rows[idx]


def sequence_logprob(model, inputs: Dict[str, torch.Tensor], prompt_len: int) -> torch.Tensor:
    """Compute sum of token log-probabilities strictly over assistant response tokens."""
    logits = model(**inputs).logits  # [1, T, V]
    labels = inputs["input_ids"]
    shift_logits = logits[:, :-1, :]
    shift_labels = labels[:, 1:]

    start = max(0, prompt_len - 1)
    resp_logits = shift_logits[:, start:, :]
    resp_labels = shift_labels[:, start:]
    if resp_labels.shape[1] == 0:
        return logits.sum() * 0.0

    log_probs = F.log_softmax(resp_logits, dim=-1)
    token_lp = log_probs.gather(-1, resp_labels.unsqueeze(-1)).squeeze(-1)
    return token_lp.sum(dim=-1)  # [1]


def build_pair_inputs(processor, pil_img: Image.Image, sys_p: str, user_p: str, answer: str, max_len: int, device, header_ids: List[int]):
    msgs = [
        {"role": "system", "content": sys_p},
        {"role": "user", "content": [{"type": "image"}, {"type": "text", "text": user_p}]},
        {"role": "assistant", "content": answer},
    ]
    full_text = processor.apply_chat_template(msgs, tokenize=False, add_generation_prompt=False)
    inp = processor(
        text=[full_text],
        images=[pil_img],
        padding=False,
        truncation=True,
        max_length=max_len,
        return_tensors="pt",
    )
    prompt_len = find_assistant_start_index(inp["input_ids"][0].tolist(), header_ids)
    assert prompt_len > 0, "Could not locate `<|im_start|>assistant\\n` header for DPO masking."
    inp = {k: v.to(device) for k, v in inp.items()}
    return inp, prompt_len


def main():
    parser = argparse.ArgumentParser(description="Round-2 Pedagogical DPO for Qwen-VL LoRA")
    parser.add_argument("--model_id", type=str, default="Qwen/Qwen3-VL-4B-Instruct")
    parser.add_argument("--sft_adapter_dir", type=str, required=True, help="Merged or PEFT SFT adapter directory")
    parser.add_argument("--dpo_jsonl", type=str, required=True, help="Train-split preference JSONL")
    parser.add_argument("--data_root", type=str, default="Data/Processed_SGK_VI")
    parser.add_argument("--output_dir", type=str, default="outputs/checkpoints/qwen_v2_dpo_adapter")
    parser.add_argument("--min_vis_tokens", type=int, default=256)
    parser.add_argument("--max_vis_tokens", type=int, default=1280)
    parser.add_argument("--max_seq_length", type=int, default=2816)
    parser.add_argument("--beta", type=float, default=0.1)
    parser.add_argument("--lr", type=float, default=1e-5)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--grad_accum", type=int, default=8)
    parser.add_argument("--lora_r", type=int, default=16)
    parser.add_argument("--lora_alpha", type=int, default=32)
    args = parser.parse_args()

    compute_dtype = detect_compute_dtype()
    attn_impl = detect_attn_implementation()
    px_unit = pixel_factor_for_model(args.model_id)
    processor = load_vlm_processor(
        args.model_id,
        min_pixels=args.min_vis_tokens * px_unit * px_unit,
        max_pixels=args.max_vis_tokens * px_unit * px_unit,
    )
    header_ids = processor.tokenizer.encode("<|im_start|>assistant\n", add_special_tokens=False)

    # Load base model in 16-bit if merging SFT adapter, then optionally wrap fresh DPO LoRA
    base_model = load_vlm_model(args.model_id, compute_dtype, None, attn_impl)
    sft_dir = Path(args.sft_adapter_dir)
    if (sft_dir / "adapter_config.json").exists():
        print(f"[DPO] Merging SFT adapter {sft_dir} as frozen reference policy pi_ref...")
        base_model = PeftModel.from_pretrained(base_model, str(sft_dir)).merge_and_unload()

    base_model.config.use_cache = False
    base_model.gradient_checkpointing_enable()
    base_model.enable_input_require_grads()

    dpo_lora = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        lora_dropout=0.05,
        target_modules=LORA_LLM_TARGET_REGEX,
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(base_model, dpo_lora)
    model.print_trainable_parameters()

    ds = DPOPreferenceDataset(Path(args.dpo_jsonl), Path(args.data_root))
    print(f"[DPO] Loaded {len(ds)} preference pairs | beta={args.beta} | lr={args.lr}")

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    total_steps = max(1, math.ceil(len(ds) / args.grad_accum) * args.epochs)
    scheduler = get_cosine_schedule_with_warmup(optimizer, max(1, int(0.05 * total_steps)), total_steps)

    device = model.device
    model.train()
    optimizer.zero_grad()
    t0 = time.time()
    step_count = 0

    for ep in range(args.epochs):
        running_loss = 0.0
        for idx, row in enumerate(ds):
            pil_img = Image.open(Path(args.data_root) / row["image"]).convert("RGB")
            sys_p = row["system_prompt"]
            user_p = row["user_prompt"]

            inp_c, plen_c = build_pair_inputs(processor, pil_img, sys_p, user_p, row["chosen"], args.max_seq_length, device, header_ids)
            inp_r, plen_r = build_pair_inputs(processor, pil_img, sys_p, user_p, row["rejected"], args.max_seq_length, device, header_ids)

            with torch.no_grad(), model.disable_adapter():
                ref_lp_c = sequence_logprob(model, inp_c, plen_c)
                ref_lp_r = sequence_logprob(model, inp_r, plen_r)

            pi_lp_c = sequence_logprob(model, inp_c, plen_c)
            pi_lp_r = sequence_logprob(model, inp_r, plen_r)

            logits_diff = (pi_lp_c - ref_lp_c) - (pi_lp_r - ref_lp_r)
            loss = -F.logsigmoid(args.beta * logits_diff).mean() / args.grad_accum
            loss.backward()
            running_loss += float(loss.item()) * args.grad_accum

            if (idx + 1) % args.grad_accum == 0 or (idx + 1) == len(ds):
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
                scheduler.step()
                optimizer.zero_grad()
                step_count += 1
                if step_count % 5 == 0 or (idx + 1) == len(ds):
                    print(f"[Ep {ep+1} | Step {step_count}/{total_steps}] dpo_loss={running_loss / (idx + 1):.4f}")

    out_dir = Path(args.output_dir) / "final_dpo_adapter"
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out_dir))
    processor.save_pretrained(str(out_dir))
    print(f"[DPO] Done in {(time.time() - t0)/60:.2f} min -> {out_dir}")


if __name__ == "__main__":
    main()
