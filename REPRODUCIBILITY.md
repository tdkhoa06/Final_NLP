# Hướng dẫn tái lập thực nghiệm (Reproducibility Guide)

**Thành viên (`Group VN03`):** Trần Đăng Khoa (`24127425`) · Dương Bảo Nhi (`24127096`) — Khoa CNTT, Trường ĐH KHTN, ĐHQG-HCM.

Tài liệu này giúp giảng viên/người chấm **chạy lại toàn bộ pipeline** để kiểm chứng mọi số liệu trong [report_acl/main.pdf](report_acl/main.pdf) (**`B1–B3`**, **`A1`**, **`M1/M1-C`**, **`M2/M2-C/M2-CG`**, **`T0–T3`**).

## 1. Bảng ánh xạ mã khoa học ↔ artifact gốc

Để báo cáo gọn gàng và đúng chuẩn học thuật, các mã run nội bộ trên Kaggle được ánh xạ nhất quán như sau:

| Mã khoa học | Mô hình / Cấu hình | Artifact / JSON key / Kaggle run gốc |
|---|---|---|
| **`B1`** | `Qwen2-VL-2B` Zero-Shot, fixed `336²` | `baseline_lowres_336` |
| **`B2`** | `Qwen2-VL-2B` Zero-Shot, dynamic res | `baseline_zeroshot_dyn` |
| **`B3`** | `Qwen3-VL-4B` Zero-Shot, dynamic res | `outputs/b3_qwen3vl4b_zs/` · `FinalNLP-B3-Qwen3VL4B-ZS` (`scriptVersionId=388588011`) |
| **`A1`** | `Qwen2-VL-2B` + LoRA generic | `ablation_lora_generic` |
| **`M1` / `M1-C`** | `Qwen2-VL-2B` + LoRA (Base / Ctrl.) | `proposed_unconditioned` / `proposed_controlled` (`finalnlp` v7, `scriptVersionId=387244503`) |
| **`M2` / `M2-C`** | `Qwen3-VL-4B` + Merger LoRA + `fp16` ViT + clean SFT + `w=1.8` | `v2_proposed_unconditioned` / `v2_proposed_controlled` (`finalnlp-v2-eval-finish`, `scriptVersionId=388324955`) |
| **`M2-CG`** | `M2-C` + Smart Pedagogical Guard | `v2_proposed_controlled_smart` |
| **`T0–T3`** | `Edge-TTS raw` → `Edge+TN` → `Edge 2-voice` → `VieNeu 48 kHz 1-voice` | `outputs/metrics/tts_benchmark.json` |

## 2. Cấu trúc mã nguồn chính

| Thành phần | Đường dẫn | Vai trò |
|---|---|---|
| Dữ liệu sạch & split không rò rỉ | `Data/Processed_SGK_VI/` (ảnh trong Kaggle `Data01`) | 2,583 trang SGK (13 Train / 3 Val / 4 Test, 0% trùng sách) |
| Bản train sạch cho `M2` | `Data/Processed_SGK_VI/splits/sft_train_v2_clean.jsonl` | Đã xóa 179 câu `hoc10.vn` ở Train, giữ 142 số trang |
| Huấn luyện QLoRA (`M1` & `M2`) | `src/train_qwen2vl_lora.py` | `Qwen2-VL-2B` / `Qwen3-VL-4B` (DeepStack, Merger LoRA, `fp16` ViT, `w=1.8`) |
| Suy luận có resume | `src/inference.py` | Resume từng dòng JSONL, `max_new_tokens_detail=1536` |
| Smart Pedagogical Guard | `src/smart_caption_guard.py` | Lọc watermark, cắt lặp 2–45w, chốt câu cụt, sửa dấu theo ngữ cảnh |
| Chấm độ đo & Clean-Ref Audit | `src/evaluate_metrics.py`, `src/eval_clean_ref_audit.py` | BLEU-4, ROUGE-L, CIDEr-D, BERTScore-F1, NumRec%, Q-Keep%, CI 95% |
| TTS chuẩn hóa + 48 kHz (`T3`) | `src/tts_accessibility.py`, `src/run_best_pipeline.py` | `VieNeu-TTS v3 Turbo` (`Trúc Ly`, 48 kHz, `-16 LUFS`) |
| Notebooks tái lập trên Kaggle | `notebooks/Talking_Pictures_{Full_Pipeline_GPU,V2_SOTA_GPU,B3_Qwen3VL4B_ZeroShot}.ipynb` | `M1`, `M2`, và `B3` |

## 3. Tái lập nhanh trong 2–5 phút (từ dự đoán đã lưu)

```bash
pip install -r requirements.txt
# (Trên Kaggle, nếu torchao < 0.16.0 gây xung đột peft: pip uninstall -y torchao)

# Kiểm chứng M2-CG & Clean-Ref Audit (bao gồm cả B3, M1-C, M2, M2-C, M2-CG)
python src/smart_caption_guard.py \
  --in_jsonl outputs/predictions/v2_proposed_controlled.jsonl \
  --out_jsonl outputs/predictions/v2_proposed_controlled_smart.jsonl \
  --report_json outputs/metrics/smart_guard_report_v2.json

python src/eval_clean_ref_audit.py
python src/analyze_improvements.py   # Numeric P/R/F1, verbosity, Markdown & Paired Bootstrap (B=10,000)

python src/evaluate_metrics.py \
  --pred_files outputs/predictions/v2_proposed_unconditioned.jsonl \
               outputs/predictions/v2_proposed_controlled.jsonl \
               outputs/predictions/v2_proposed_controlled_smart.jsonl \
  --output_report outputs/metrics/evaluation_report_v2.json \
  --audit_sheet outputs/metrics/accessibility_audit_80pages_v2.json \
  --run_bertscore --n_boot 1000
```

## 4. Tái lập từ đầu trên Kaggle `GPU T4 x2`

1. Upload `SGK_VI_Cloud_Bundle.zip` thành Kaggle Dataset `Data01`.
2. **`M2`:** Import `notebooks/Talking_Pictures_V2_SOTA_GPU.ipynb` (`GPU T4 x2`, `Internet: On`, hỗ trợ resume từng checkpoint/dòng JSONL).
3. **`B3`:** Import `notebooks/Talking_Pictures_B3_Qwen3VL4B_ZeroShot.ipynb` (song song 2×T4, `234 + 234 = 468` trang, `411.85` phút inference).

## 5. Kết quả Clean-Ref Audit (`N = 468`, gỡ `hoc10.vn` chỉ trên bản sao tham chiếu)

| Hệ thống | RAW B-4 / R-L / CIDEr / NumRec | CLEAN B-4 / R-L / CIDEr / NumRec |
|---|---|---|
| `B3` (Q3-4B ZS) | 14.70 / 26.98 / 0.000 / 93.40% | 14.57 / 26.69 / 0.000 / 93.36% |
| `M1-C` (Q2-2B Ctrl.) | 33.16 / 45.72 / 0.259 / 76.43% | 32.95 / 45.01 / 0.265 / 76.28% |
| `M2` (Q3-4B Base) | 34.67 / 52.22 / 0.191 / 84.28% | 34.72 / 51.87 / 0.220 / 84.70% |
| `M2-C` (Q3-4B Ctrl.) | 41.65 / 56.68 / 0.394 / 86.91% | 41.80 / 56.56 / 0.405 / 87.82% |
| **`M2-CG` (+Guard)** | 41.34 / 56.61 / 0.373 / 86.28% | **41.57 / 56.63 / 0.433 (+16.1%) / 87.47%** |
