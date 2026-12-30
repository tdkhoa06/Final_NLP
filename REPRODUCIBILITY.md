# Hướng dẫn tái lập thực nghiệm (Reproducibility Guide)

**Thành viên (`Group VN03`):** Trần Đăng Khoa (`24127425`) · Dương Bảo Nhi (`24127096`) — Khoa CNTT, Trường ĐH KHTN, ĐHQG-HCM.

Tài liệu này giúp giảng viên/người chấm **tái lập chính xác 100%** mọi số liệu trong `01_Report/Report.pdf` (`report_acl/main.pdf`: **`B1–B3`**, **`A1`**, **`M1/M1-C`**, **`M2/M2-C/M2-CG`**, **`T0–T3`**, và **Human Eval kép `N = 80`**).

## 1. Bảng ánh xạ mã khoa học ↔ artifact gốc

| Mã khoa học | Mô hình / Cấu hình | Artifact / JSON key / Kaggle run gốc |
|---|---|---|
| **`B1`** | `Qwen2-VL-2B` Zero-Shot, fixed `336²` | `baseline_lowres_336` |
| **`B2`** | `Qwen2-VL-2B` Zero-Shot, dynamic res | `baseline_zeroshot_dyn` |
| **`B3`** | `Qwen3-VL-4B` Zero-Shot, dynamic res | `b3_qwen3vl4b_zeroshot_dyn` · `FinalNLP-B3-Qwen3VL4B-ZS` (`scriptVersionId=388588011`) |
| **`A1`** | `Qwen2-VL-2B` + LoRA generic | `ablation_lora_generic` |
| **`M1` / `M1-C`** | `Qwen2-VL-2B` + LoRA (`Base` / `Ctrl.`) | `proposed_unconditioned` / `proposed_controlled` (`finalnlp` v7, `scriptVersionId=387244503`) |
| **`M2` / `M2-C`** | `Qwen3-VL-4B` + Merger LoRA + `fp16` ViT + clean SFT + `w=1.8` | `v2_proposed_unconditioned` / `v2_proposed_controlled` (`finalnlp-v2-eval-finish`, `scriptVersionId=388324955`) |
| **`M2-CG`** | `M2-C` + Smart Pedagogical Guard | `v2_proposed_controlled_smart` |
| **`T0–T3`** | `Edge-TTS raw` → `Edge+TN` → `Edge 2-voice` → `VieNeu 48 kHz 1-voice` | `metrics/tts_benchmark_report.json` |

## 2. Bản đồ gói nộp trên Google Drive (`04_Code_And_Reproducibility/`)

Mỗi file ZIP đều có vai trò tách bạch, rõ ràng (không giấu dữ liệu, khớp 100% với tài liệu này):

| File trên Drive | Nội dung chính |
|---|---|
| **`code_and_splits.zip`** | Toàn bộ `src/` (gồm `evaluate_metrics.py` có validation, `analyze_improvements.py`, `eval_clean_ref_audit.py`, `human_eval_stats.py`), `notebooks/` (4 notebook gồm `B3`), `Data/Processed_SGK_VI/` (metadata + splits JSONL không rò rỉ), `metrics/` (đầy đủ báo cáo JSON gồm `bonus_gain_attribution.json`, `clean_ref_secondary_audit.json`, `cider_sensitivity_audit.json`, `human_eval_kappa_report.json`, `tts_benchmark_report.json`), `README.md`, `REPRODUCIBILITY.md`, `requirements.txt`. |
| **`B1_to_M1_predictions.zip`** | Dự đoán đầy đủ `468/468` trang cho **`B1, B2, A1, M1, M1-C, M1-CG`** (`baseline_lowres_336.jsonl`, `baseline_zeroshot_dyn.jsonl`, `ablation_lora_generic.jsonl`, `proposed_unconditioned.jsonl`, `proposed_controlled.jsonl`, `proposed_controlled_smart.jsonl`). |
| **`B3_Qwen3VL4B_ZS_Download.zip`** | Dự đoán đầy đủ `468/468` trang + metrics cho **`B3`** (`b3_qwen3vl4b_zeroshot_dyn.jsonl`). |
| **`NLP_V2_Results_Download.zip`** (`1.2 GB`) | Adapter LoRA **`M2`** + dự đoán đầy đủ `468/468` trang + metrics cho **`M2, M2-C, M2-CG`** (`v2_proposed_*.jsonl`). |
| **Human Eval kép (`N = 80`)** | `human_eval_80pages_Khoa.xlsx`, `human_eval_80pages_Nhi.xlsx`, `accessibility_audit_80pages_dual_rater.json`, `human_eval_kappa_report.json`. |
| **Ảnh gốc SGK** | Lưu trên Kaggle Dataset **`Data01`** (`SGK_VI_Cloud_Bundle.zip`, không nhúng vào ZIP code do dung lượng ~2 GB). |

## 3. Tái lập nhanh trong 2–5 phút (trọn bộ cả 9 hệ thống, CPU)

Giải nén `code_and_splits.zip`, sau đó giải nén 3 gói predictions (`B1_to_M1_predictions.zip`, `B3_Qwen3VL4B_ZS_Download.zip`, `NLP_V2_Results_Download.zip`) sao cho các file `*.jsonl` nằm trong `outputs/predictions/` (và `outputs/b3_qwen3vl4b_zs/predictions/`):

```bash
pip install -r requirements.txt
# Lưu ý trên Kaggle: nếu có sẵn torchao < 0.16.0 gây xung đột peft, chạy: pip uninstall -y torchao

# 1. Kiểm chứng M2-CG (Smart Pedagogical Guard)
python src/smart_caption_guard.py \
  --in_jsonl outputs/predictions/v2_proposed_controlled.jsonl \
  --out_jsonl outputs/predictions/v2_proposed_controlled_smart.jsonl \
  --report_json outputs/metrics/smart_guard_report_v2.json

# 2. Kiểm chứng toàn bộ 9 hệ thống (tự validate đủ 468 trang, 0 trùng, 0 rỗng, khớp exact page_id với test_meta.jsonl)
python src/evaluate_metrics.py \
  --pred_files outputs/predictions/baseline_lowres_336.jsonl \
               outputs/predictions/baseline_zeroshot_dyn.jsonl \
               outputs/b3_qwen3vl4b_zs/predictions/b3_qwen3vl4b_zeroshot_dyn.jsonl \
               outputs/predictions/ablation_lora_generic.jsonl \
               outputs/predictions/proposed_unconditioned.jsonl \
               outputs/predictions/proposed_controlled.jsonl \
               outputs/predictions/v2_proposed_unconditioned.jsonl \
               outputs/predictions/v2_proposed_controlled.jsonl \
               outputs/predictions/v2_proposed_controlled_smart.jsonl \
  --expected_ids_jsonl Data/Processed_SGK_VI/splits/test_meta.jsonl \
  --output_report outputs/metrics/evaluation_report_validated_all9.json \
  --audit_sheet outputs/metrics/accessibility_audit_80pages_v2.json \
  --n_boot 1000

# (Tùy chọn: thêm --run_bertscore để tính lại BERTScore-F1; --cider_sigma 60 để thử độ nhạy Gaussian penalty)

# 3. Clean-Ref Audit, Numeric P/R/F1 & Paired Bootstrap (B=10,000, seed=42)
python src/eval_clean_ref_audit.py
python src/analyze_improvements.py

# 4. Human Evaluation kép (N=80 trang, 400 cặp điểm độc lập)
python src/human_eval_stats.py \
  --audit_json outputs/metrics/accessibility_audit_80pages_dual_rater.json \
  --out_json outputs/metrics/human_eval_kappa_report_official.json
```

## 4. Tái lập từ đầu trên Kaggle `GPU T4 x2`

1. Upload `SGK_VI_Cloud_Bundle.zip` thành Kaggle Dataset `Data01`.
2. **`M1` (2B):** Import `notebooks/Talking_Pictures_Full_Pipeline_GPU.ipynb`.
3. **`M2` (4B):** Import `notebooks/Talking_Pictures_V2_SOTA_GPU.ipynb` (`GPU T4 x2`, `Internet: On`, hỗ trợ resume từng checkpoint/dòng JSONL).
4. **`B3` (4B ZS):** Import `notebooks/Talking_Pictures_B3_Qwen3VL4B_ZeroShot.ipynb` (song song 2×T4, `234 + 234 = 468` trang, `411.85` phút inference).

## 5. Lưu ý phương pháp đánh giá (Minh bạch 100%)

- **Micro vs Page-level Numeric P/R/F1 (`M2-C` vs `B3`):**
  - *Micro (`TP/FP/FN` toàn tập 468 trang):* Precision `43.93% → 87.56%` (**`+43.63 pp`**), F1 `59.71% → 87.14%` (**`+27.43 pp`**).
  - *Page-level (trung bình từng trang, Paired Bootstrap `B = 10,000`):* Precision **`+47.91 pp`**, F1 **`+31.59 pp`** (`p = 0.0002`).
- **ROUGE-L tokenizer:** `evaluate_metrics.py` giữ dấu câu tiếng Việt (`M2-C = 56.68`); `analyze_improvements.py` dùng `rouge_score` bỏ dấu câu cho paired bootstrap (`mean_page_rougeL = 47.26`, `ΔR-L = +26.71`).
- **CIDEr-D Gaussian penalty sensitivity (`DETAIL`, `N = 468`):** Giữ chuẩn `σ = 6.0` (Vedantam et al., 2015) trong bảng chính; kiểm tra độ nhạy bỏ phạt độ dài (`no-pen`): `B3 = 0.846` vs **`M2-C = 4.592` (`×5.4`)**, **`M2-CG = 4.623`**. Dùng penalty tỉ lệ (`rel_σ = 0.25`): `B3 = 0.187` vs **`M2-C = 3.815`**, **`M2-CG = 3.815`**. Xem `outputs/metrics/cider_sensitivity_audit.json`.

## 6. Kết quả Clean-Ref Audit (`N = 468`, gỡ `hoc10.vn` chỉ trên bản sao tham chiếu)

| Hệ thống | RAW B-4 / R-L / CIDEr / NumRec | CLEAN B-4 / R-L / CIDEr / NumRec |
|---|---|---|
| `B3` (Q3-4B ZS) | 14.70 / 26.98 / 0.000 / 93.40% | 14.57 / 26.69 / 0.000 / 93.36% |
| `M1-C` (Q2-2B Ctrl.) | 33.16 / 45.72 / 0.259 / 76.43% | 32.95 / 45.01 / 0.265 / 76.28% |
| `M2` (Q3-4B Base) | 34.67 / 52.22 / 0.191 / 84.28% | 34.72 / 51.87 / 0.220 / 84.70% |
| `M2-C` (Q3-4B Ctrl.) | 41.65 / 56.68 / 0.394 / 86.91% | 41.80 / 56.56 / 0.405 / 87.82% |
| **`M2-CG` (+Guard)** | 41.34 / 56.61 / 0.373 / 86.28% | **41.57 / 56.63 / 0.433 (+16.1%) / 87.47%** |
