# Hướng dẫn tái lập thực nghiệm (Reproducibility Guide)

Tài liệu này phục vụ giảng viên/người chấm **chạy lại toàn bộ pipeline** để kiểm chứng mọi số liệu trong báo cáo `report_acl/main.pdf`.

## 1. Cấu trúc dữ liệu & mã nguồn

| Thành phần | Đường dẫn | Vai trò |
|---|---|---|
| Dữ liệu sạch & split không rò rỉ | `Data/Processed_SGK_VI/` (nén trong `SGK_VI_Cloud_Bundle.zip`) | 2,583 trang SGK (13 Train / 3 Val / 4 Test, 0% trùng sách & SHA-256) |
| Kiểm toán & chia tập | `src/prepare_dataset.py` | Loại 5 trang trắng + 1 trang phê duyệt trùng SHA-256 |
| Huấn luyện QLoRA | `src/train_qwen2vl_lora.py` | Qwen2-VL-2B-Instruct 4-bit NF4, 18.46M / 0.829% params |
| Suy luận có resume | `src/inference.py` | Chạy 5 cấu hình trên 468 trang Test, flush từng dòng JSONL |
| Chấm độ đo & Bootstrap CI | `src/evaluate_metrics.py` | BLEU-4, ROUGE-L, CIDEr-D, BERTScore-F1, NumRec%, Q-Keep%, CI 95% |
| TTS chuẩn hóa + hậu kỳ | `src/tts_accessibility.py` | TN toán/đơn vị/phân số/ngày/viết tắt + bỏ `hoc10.vn` + FFmpeg mastering |
| Tự động điền bảng LaTeX | `src/fill_paper_results.py` | Cập nhật macro trong `report_acl/main.tex` |
| Vẽ biểu đồ chuẩn ACL | `src/generate_paper_figures.py` | Xuất Figure 0, 1, 2 (`.pdf` + `.png` 300 DPI) |
| Notebook GPU trọn gói | `notebooks/Talking_Pictures_Full_Pipeline_GPU.ipynb` | Chạy trên Kaggle `GPU T4 x2` hoặc Colab T4/L4 |
| Web Demo offline | `demo_web/index.html` | Mở trực tiếp bằng trình duyệt, không cần server/GPU |

## 2. Cài đặt môi trường

```bash
pip install -r requirements.txt
# Lưu ý trên Kaggle: nếu môi trường có sẵn torchao < 0.16.0 gây lỗi peft, chạy:
pip uninstall -y torchao
```

## 3. Tái lập nhanh chỉ mất 2–5 phút (từ dự đoán đã lưu)

Nếu giảng viên muốn kiểm chứng ngay số liệu bảng kết quả mà không cần đợi 10+ giờ train GPU, giải nén `NLP_Final_Results_Download.zip` vào `outputs/` rồi chạy:

```bash
# Bước 1: Chấm lại toàn bộ độ đo + BERTScore-F1 + 95% Bootstrap CI (B=1000)
python src/evaluate_metrics.py \
  --pred_files outputs/predictions/baseline_lowres_336.jsonl \
               outputs/predictions/baseline_zeroshot_dyn.jsonl \
               outputs/predictions/ablation_lora_generic.jsonl \
               outputs/predictions/proposed_unconditioned.jsonl \
               outputs/predictions/proposed_controlled.jsonl \
  --output_report outputs/metrics/evaluation_report.json \
  --audit_sheet outputs/metrics/accessibility_audit_80pages.json \
  --run_bertscore --n_boot 1000

# Bước 2: Cập nhật macro LaTeX và vẽ lại biểu đồ
python src/fill_paper_results.py --eval_report outputs/metrics/evaluation_report.json
python src/generate_paper_figures.py --eval_report outputs/metrics/evaluation_report.json
```

## 4. Tái lập đầy đủ từ đầu trên GPU (Kaggle `GPU T4 x2`)

1. Upload `SGK_VI_Cloud_Bundle.zip` làm Kaggle Dataset (`Data01`).
2. Import `notebooks/Talking_Pictures_Full_Pipeline_GPU.ipynb`, chọn `Accelerator: GPU T4 x2`, `Internet: On`.
3. Do giới hạn 12 giờ/phiên của Kaggle, chạy theo 2 chặng bằng biến `RUN_STAGE` ở Cell 1:
   - Chặng 1: `RUN_STAGE = "train_only"`, `TRAIN_EPOCHS = 2.0` (~10 giờ train cả 2 LoRA adapters: Proposed ~302 phút, Ablation ~292 phút, Peak VRAM 8.66 GB).
   - Chặng 2: `RUN_STAGE = "eval_only"` (gắn Output của chặng 1 qua Dataset) để chạy Inference trên 468 trang Test + `evaluate_metrics.py` + nén `NLP_Final_Results_Download.zip`. *(Code `src/inference.py` tự resume từng dòng nếu chạm 12 giờ.)*

## 5. Số liệu tham chiếu chính thức (Kaggle Version 7, `scriptVersionId=387244503`)

| Cấu hình | VisTok | Short B-4 | Short R-L | Short CIDEr | Short BERT | Det B-4 | Det R-L | Det CIDEr | Det BERT | NumRec% | Q-Keep% | Refusal% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `baseline_lowres_336` | 137.3 | 3.12 | 16.93 | 0.009 | 84.80 | 0.86 | 6.49 | 0.002 | 78.10 | 16.18% | 31.93% | 59.4% |
| `baseline_zeroshot_dyn` | 789.9 | 3.91 | 18.96 | 0.020 | 85.60 | 10.53 | 20.14 | 0.022 | 83.23 | 59.18% | 88.86% | 0.4% |
| `ablation_lora_generic` | 789.9 | 15.73 | 36.75 | 0.657 | 89.53 | 32.90 | 45.53 | 0.164 | 89.87 | 72.96% | 95.48% | 0.0% |
| `proposed_unconditioned` | 789.9 | 15.48 | 36.73 | 0.718 | 89.58 | 31.39 | 42.08 | 0.161 | 89.06 | 76.28% | 96.69% | 0.0% |
| `proposed_controlled` | 789.9 | 15.48 | 36.73 | 0.718 | 89.58 | 33.16 | 45.72 | 0.259 | 90.00 | 76.43% | 93.07% | 0.0% |

- **Checkpoint huấn luyện:** 2 epochs (`438 steps`), `r=16`, `alpha=32`, `lr=2e-4`, `trainable_params = 18,464,768 / 2,227,450,368 (0.8290%)`, `train_loss = 0.9011` (proposed) vs `0.9033` (ablation).
- **Thời gian Version 7:** `11617.7s` (`COMPLETE`, 0 lỗi).

## 6. Kiểm thử TTS chuẩn hóa & demo

```bash
python -c "from pathlib import Path; from src.tts_accessibility import synthesize_vietnamese_tts; print(synthesize_vietnamese_tts('Bài 1. 1/2 m + 1/4 m = [?] m; 12 : 3 = ? Đọc sách tại hoc10.vn.', Path('outputs/tts_test.mp3')))"
```
