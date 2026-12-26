# Hướng dẫn tái lập thực nghiệm (Reproducibility Guide)

**Thành viên:** Trần Đăng Khoa (`24127425`) · Dương Bảo Nhi (`24127096`) — Khoa CNTT, Trường ĐH KHTN, ĐHQG-HCM.

Tài liệu này giúp giảng viên/người chấm **chạy lại toàn bộ pipeline** để kiểm chứng mọi số liệu trong [report_acl/main.pdf](report_acl/main.pdf) (gồm cả **V7 `Qwen2-VL-2B`** lẫn **V2 `Qwen3-VL-4B`**).

## 1. Cấu trúc dữ liệu & mã nguồn

| Thành phần | Đường dẫn | Vai trò |
|---|---|---|
| Dữ liệu sạch & split không rò rỉ | `Data/Processed_SGK_VI/` (ảnh gốc trong `SGK_VI_Cloud_Bundle.zip` / Kaggle `Data01`) | 2,583 trang SGK (13 Train / 3 Val / 4 Test, 0% trùng sách & SHA-256) |
| Bản train V2 sạch watermark | `Data/Processed_SGK_VI/splits/sft_train_v2_clean.jsonl` | Đã xóa 179 câu `hoc10.vn` trong Train, giữ 142 số trang |
| Huấn luyện QLoRA (V7 & V2) | `src/train_qwen2vl_lora.py` | Hỗ trợ `Qwen2-VL-2B` & `Qwen3-VL-4B` (DeepStack, Merger LoRA, `fp16` ViT, PedWeight `×1.8`, resume an toàn) |
| Suy luận có resume | `src/inference.py` | Tự resume từng dòng JSONL, lọc dòng cắt cụt, `max_new_tokens_detail=1536` |
| Smart Pedagogical Guard | `src/smart_caption_guard.py` | Lọc watermark `hoc10.vn`, cắt vòng lặp 2–45w, chốt câu cụt, sửa dấu theo ngữ cảnh toán |
| Chấm độ đo & Bootstrap CI | `src/evaluate_metrics.py` | BLEU-4, ROUGE-L, CIDEr-D, BERTScore-F1, NumRec%, Q-Keep%, CI 95% (`B=1,000`) |
| Kiểm định đồng thuận người chấm | `src/human_eval_stats.py` | Mean ± SD, Cohen's Kappa & Quadratic Weighted Kappa cho rubric 80 trang |
| TTS chuẩn hóa + 48 kHz 1 giọng | `src/tts_accessibility.py` & `src/run_best_pipeline.py` | `VieNeu-TTS v3 Turbo` (`Trúc Ly`, 48 kHz, `-16 LUFS`, không cần eSpeak NG) |
| Notebook GPU V7 (2B) | `notebooks/Talking_Pictures_Full_Pipeline_GPU.ipynb` | Kaggle `GPU T4 x2` (`scriptVersionId=387244503`) |
| Notebook GPU V2 (4B) | `notebooks/Talking_Pictures_V2_SOTA_GPU.ipynb` | Kaggle `GPU T4 x2` (`scriptVersionId=388324955`) |
| Web Demo offline WCAG 2.1 AA | `demo_web/index.html` | Mở trực tiếp bằng trình duyệt, không cần server/GPU |

## 2. Cài đặt môi trường

```bash
pip install -r requirements.txt
# Lưu ý trên Kaggle: nếu có sẵn torchao < 0.16.0 gây xung đột peft, chạy:
pip uninstall -y torchao
```

## 3. Tái lập nhanh trong 2–5 phút (từ dự đoán đã lưu)

Giải nén **`NLP_V2_Results_Download.zip`** (`1.26 GB`, chứa `outputs_v2/checkpoints/qwen3vl_4b_v2_multigran/final_lora_adapter/`, `predictions/`, `metrics/`) vào `outputs/` rồi chạy:

```bash
# Kiểm chứng lại toàn bộ độ đo V2 (+ Smart Guard + BERTScore-F1 + 95% Bootstrap CI)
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
```

## 4. Tái lập từ đầu trên GPU (Kaggle `GPU T4 x2`)

1. Upload `SGK_VI_Cloud_Bundle.zip` làm Kaggle Dataset (`Data01`).
2. Import `notebooks/Talking_Pictures_V2_SOTA_GPU.ipynb`, chọn `Accelerator: GPU T4 x2`, `Internet: On`.
3. Chạy `RUN_STAGE = "all"` (hoặc tách 2 chặng `"train_only"` → `"eval_only"` nếu chạm trần 12h/phiên của Kaggle; cả `train_qwen2vl_lora.py` lẫn `inference.py` đều tự resume từ checkpoint/dòng JSONL mới nhất hợp lệ).

## 5. Số liệu tham chiếu chính thức (`N = 468` trang Test độc lập)

| Cấu hình | VisTok | Short B-4 / R-L / CIDEr / BERT | Detail B-4 / R-L / CIDEr / BERT | NumRec% | Q-Keep% | Refusal% |
|---|---:|---|---|---|---|---:|
| `B1: baseline_lowres_336` | 137.3 | 3.12 / 16.93 / 0.009 / 84.80 | 0.86 / 6.49 / 0.002 / 78.10 | 16.18% | 31.93% | 59.4% |
| `B2: baseline_zeroshot_dyn` | 789.9 | 3.91 / 18.96 / 0.020 / 85.60 | 10.53 / 20.14 / 0.022 / 83.23 | 59.18% | 88.86% | 0.4% |
| `Abl: ablation_lora_generic` | 789.9 | 15.73 / 36.75 / 0.657 / 89.53 | 32.90 / 45.53 / 0.164 / 89.87 | 72.96% | 95.48% | 0.0% |
| `V7 proposed_unconditioned` | 789.9 | 15.48 / 36.73 / 0.718 / 89.58 | 31.39 / 42.08 / 0.161 / 89.06 | 76.28% | 96.69% | 0.0% |
| `V7 proposed_controlled` | 789.9 | 15.48 / 36.73 / 0.718 / 89.58 | 33.16 / 45.72 / 0.259 / 90.00 | 76.43% | 93.07% | 0.0% |
| `V2 proposed_unconditioned` | 718.1 | **26.98** / **48.89** / **1.536** / **91.52** | 34.67 / 52.22 / 0.191 / 90.02 | 84.28% | 99.10% | 0.0% |
| **`V2 proposed_controlled` ★** | **718.1** | **26.98** / **48.89** / **1.536** / **91.52** | **41.65** / **56.68** / **0.394** / **91.53** | **86.91%** | **99.40%** | **0.0%** |
| `V2 controlled + Smart Guard` | 718.1 | **26.98** / **48.89** / **1.536** / **91.52** | 41.34 / 56.61 / 0.373 / 91.48 | 86.28% | **99.40%** | **0.0%** |

- **V7 (`scriptVersionId=387244503`):** `Qwen2-VL-2B`, `18.46M / 0.829%`, `lr=2e-4`, 2 ep / 438 steps, `8.66 GB` peak VRAM, `train_loss=0.9011`.
- **V2 (`scriptVersionId=388324955`):** `Qwen3-VL-4B`, `33.98M / 0.760%` (+ Merger/DeepStack LoRA, `fp16` ViT, `PedWeight ×1.8`), `lr=1.5e-4`, 2 ep / 438 steps, `12.26 GB` peak VRAM, `val eval_loss: 0.842 → 0.787 → 0.773`, step-430 `train_loss=0.5915`.
- **Smart Guard (`468` trang):** V7 `92.71 → 98.66 / 100` (`31` cờ) · **V2 `98.22 → 99.72 / 100`** (`hoc10.vn: 25 → 0`, `truncations: 8 → 0`, `loops: 12 → 2`, chỉ còn **`6/468` cờ**).

## 6. Kiểm thử End-to-End Smart Guard → TTS 48 kHz một giọng

```bash
python src/run_best_pipeline.py \
  --pred_jsonl outputs/predictions/v2_proposed_controlled_smart.jsonl \
  --page_id SGK_CanhDieu_Toan_3_Tap1_page_084 \
  --granularity detail --voice "Trúc Ly" \
  --out_mp3 demo_web/assets/audio/v2_page084_real_detail_truc_ly.mp3
```
