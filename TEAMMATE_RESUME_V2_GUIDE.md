# Hướng dẫn bàn giao để chạy tiếp **`Qwen3-VL-4B-Instruct` V2** (từ checkpoint V4)

> **Tại sao có tài liệu này?**
> Phiên Kaggle `FinalNLP-V2-Qwen3VL4B` **Version 4** (`scriptVersionId=387616867`) đã được **dừng sạch ở step `361/438`** (`11h 15m`, `94.87s/it`, `Cancelled`, `0` lỗi) để bảo toàn toàn bộ 3 checkpoint hoàn chỉnh (`checkpoint-220`, `checkpoint-275`, **`checkpoint-330`**) — không mất do timeout 12 giờ!
> - `eval_loss` (Val 730 cặp): **`1.142` (V7 `2B`) → `0.842` (0.5 ep) → `0.7875` (1.0 ep — giảm `-31.1%`!)**
> - `train_loss`: **`1.548` → `0.777` → `0.618–0.621` (1.51 ep)**
> - **Private Dataset chứa checkpoint:** [`finalnlp-v2-ckpt`](https://www.kaggle.com/datasets/tdkhoa06/finalnlp-v2-ckpt) (`131 files`, `~1.30 GB`, đã kiểm tra đủ 9 file trong `checkpoint-330`, `adapter_model.safetensors` `136 MB`, `optimizer.pt` `272.29 MB`).
> - **Quota còn lại trên tài khoản `tdkhoa06`:** `26:42 / 30 hrs` đã dùng (**còn `3h 18m`** — chỉ sát nút cho `train_only` ~`2h 51m`, không đủ chạy cả train + inference nên chuyển cho bạn cùng nhóm có quota mới 30h là chuẩn nhất).
>
> Code `src/train_qwen2vl_lora.py` đã được vá `find_latest_complete_checkpoint()` để **tự chọn checkpoint hợp lệ cao nhất** (có đủ `trainer_state.json`, `adapter_config.json`, `adapter_model.safetensors`, `optimizer.pt`, `scheduler.pt`), và `src/evaluate_metrics.py` đã vá tránh ghi đè key khi chấm đồng thời bản raw & bản Smart Guard!

---

## Cách 1: Chạy tiếp trên **Kaggle `GPU T4 x2`** *(Khuyên dùng — ~6–7 giờ hoàn tất toàn bộ!)*

1. **Chủ repo (`tdkhoa06`) share 2 Private Dataset** trên Kaggle cho tài khoản của bạn (ví dụ `dbnhi2440@clc.fitus.edu.vn` / Kaggle username):
   - **`Data01`** (ảnh SGK sạch — Version 3)
   - **`finalnlp-v2-ckpt`** — [`https://www.kaggle.com/datasets/tdkhoa06/finalnlp-v2-ckpt`](https://www.kaggle.com/datasets/tdkhoa06/finalnlp-v2-ckpt) (vào [`/settings`](https://www.kaggle.com/datasets/tdkhoa06/finalnlp-v2-ckpt/settings) → **Sharing → Share with people or groups** hoặc **Edit Collaborators**, giữ chế độ **Private**!)
2. Bạn vào Kaggle → **`+ Create` → `New Notebook`**.
3. Menu **`File` → `Import Notebook` → tab `GitHub`**, dán đúng URL:
   ```text
   https://github.com/tdkhoa06/Final_NLP/blob/main/notebooks/Talking_Pictures_V2_SOTA_GPU.ipynb
   ```
4. Cột phải **`Input` → `+ Add Input`**: gắn **đủ 2 Dataset**:
   - `Data01`
   - `finalnlp-v2-ckpt`
5. Cột phải **`Session options`**:
   - **Accelerator:** `GPU T4 x2`
   - **Internet:** `On`
6. Giữ nguyên **`RUN_STAGE = "all"`** ở Cell 3 → bấm **`Save Version` → `Save & Run All (Commit)`**.
   - **Tự động chạy:**
     1. Clone code mới nhất từ `https://github.com/tdkhoa06/Final_NLP.git` (đã có `max_new_tokens_detail=1536`, `fp16` ViT, `find_latest_complete_checkpoint()`, và Smart Guard tích hợp).
     2. Tự động tìm & copy `qwen3vl_4b_v2_multigran/` từ `/kaggle/input/finalnlp-v2-ckpt/outputs_v2/checkpoints/qwen3vl_4b_v2_multigran` và **resume từ `checkpoint-330`** (chạy nốt **`108` step ≈ `2h 51m`** ở `~95s/step`, rồi xuất `final_lora_adapter/`).
     3. Chạy **Inference song song trên cả 2 GPU T4** (`GPU 0`: `proposed_unconditioned`, `GPU 1`: `proposed_controlled`, `max_new_tokens_detail=1536`) trên đủ **468 trang Test** (~`2.5–4.0` giờ).
     4. Chạy **Smart Pedagogical Guard** tạo `v2_proposed_controlled_smart.jsonl` + `smart_guard_report_v2.json`, chấm đủ cả 3 file trong `evaluation_report_v2.json` (`BLEU-4`, `ROUGE-L`, `CIDEr-D`, `BERTScore-F1`, `95% CI`) + xuất `accessibility_audit_80pages_v2.json` + nén **`NLP_V2_Results_Download.zip`**.
7. Xong rồi vào tab **Output** tải **`NLP_V2_Results_Download.zip`** gửi lại cho nhóm!

---

## Cách 2: Chạy trên **Colab L4/A100 (`bf16`)** hoặc **PC có GPU `≥ 12–16 GB VRAM`**

```bash
git clone https://github.com/tdkhoa06/Final_NLP.git
cd Final_NLP
pip install -r requirements.txt
pip uninstall -y torchao  # nếu môi trường có sẵn torchao < 0.16
```

1. Đặt thư mục ảnh vào `Data/Processed_SGK_VI/images/` (giải nén từ `SGK_VI_Cloud_Bundle.zip`).
2. Tải `checkpoint-330` từ Private Dataset [`finalnlp-v2-ckpt`](https://www.kaggle.com/datasets/tdkhoa06/finalnlp-v2-ckpt) (đường dẫn trong dataset: `outputs_v2/checkpoints/qwen3vl_4b_v2_multigran/checkpoint-330/`) và chép vào `outputs/checkpoints/qwen3vl_4b_v2_multigran/checkpoint-330/`.
3. Chạy resume (tự phát hiện checkpoint cao nhất hợp lệ):
   ```bash
   python src/train_qwen2vl_lora.py \
     --model_id Qwen/Qwen3-VL-4B-Instruct \
     --data_root Data/Processed_SGK_VI \
     --train_jsonl Data/Processed_SGK_VI/splits/sft_train_v2_clean.jsonl \
     --val_jsonl Data/Processed_SGK_VI/splits/sft_val.jsonl \
     --output_dir outputs/checkpoints/qwen3vl_4b_v2_multigran \
     --min_vis_tokens 256 --max_vis_tokens 1024 \
     --lora_r 16 --lora_alpha 32 --pedagogical_loss_weight 1.8 \
     --epochs 2.0 --lr 1.5e-4 --eval_steps 110 --save_steps 55 \
     --train_merger_lora --use_4bit
   ```
4. Suy luận + Smart Pedagogical Guard + Đánh giá + Audio 48 kHz:
   ```bash
   python src/inference.py --exp_mode proposed_unconditioned \
     --model_id Qwen/Qwen3-VL-4B-Instruct \
     --lora_adapter_dir outputs/checkpoints/qwen3vl_4b_v2_multigran/final_lora_adapter \
     --output_jsonl outputs/predictions/v2_proposed_unconditioned.jsonl \
     --min_vis_tokens 256 --max_vis_tokens 1024 --max_new_tokens_detail 1536 \
     --repetition_penalty 1.0 --use_4bit

   python src/inference.py --exp_mode proposed_controlled \
     --model_id Qwen/Qwen3-VL-4B-Instruct \
     --lora_adapter_dir outputs/checkpoints/qwen3vl_4b_v2_multigran/final_lora_adapter \
     --output_jsonl outputs/predictions/v2_proposed_controlled.jsonl \
     --min_vis_tokens 256 --max_vis_tokens 1024 --max_new_tokens_detail 1536 \
     --repetition_penalty 1.0 --use_4bit

   python src/smart_caption_guard.py \
     --in_jsonl outputs/predictions/v2_proposed_controlled.jsonl \
     --out_jsonl outputs/predictions/v2_proposed_controlled_smart.jsonl \
     --report_json outputs/metrics/smart_guard_report_v2.json

   python src/evaluate_metrics.py \
     --pred_files outputs/predictions/v2_proposed_unconditioned.jsonl \
                  outputs/predictions/v2_proposed_controlled.jsonl \
                  outputs/predictions/v2_proposed_controlled_smart.jsonl \
     --output_report outputs/metrics/evaluation_report_v2.json \
     --audit_sheet outputs/metrics/accessibility_audit_80pages_v2.json \
     --run_bertscore --n_boot 1000

   python src/run_best_pipeline.py \
     --pred_jsonl outputs/predictions/v2_proposed_controlled_smart.jsonl \
     --page_id SGK_CanhDieu_Toan_3_Tap1_page_084 \
     --granularity detail --voice "Trúc Ly" \
     --out_mp3 outputs/tts_demos_v2/v2_page084_truc_ly.mp3
   ```

*(Lưu ý phần cứng: **KHÔNG** train `Qwen3-VL-4B` trên laptop `6 GB VRAM` như RTX 4050 — hãy dùng **Kaggle T4 x2** hoặc **Colab L4/A100**. Chạy `run_best_pipeline.py` tạo audio 48 kHz thì chạy local RTX 4050 cực nhanh!)*

---

## Khi có `NLP_V2_Results_Download.zip` gửi về nhóm
1. Giải nén vào `outputs/` → gửi `evaluation_report_v2.json` để cập nhật bảng **V7 vs V2**, vẽ lại biểu đồ, biên dịch lại **`report_acl/main.pdf`**, và cập nhật `demo_web/data.js`!
2. Chấm tay 80 trang trong `accessibility_audit_80pages_v2.json` bởi 2 thành viên → chạy:
   ```bash
   python src/human_eval_stats.py --audit_json outputs/metrics/accessibility_audit_80pages_v2.json
   ```
3. Điền họ tên/MSSV thật + link Google Drive vào `report_acl/main.tex` và đồng bộ slide Canva trước khi nộp.
