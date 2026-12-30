# Submission Checklist — Group VN03 (`Talking Pictures for the Blind`)

**Thành viên:** Trần Đăng Khoa (`24127425`, `tdkhoa2419@clc.fitus.edu.vn`) · Dương Bảo Nhi (`24127096`, `dbnhi2440@clc.fitus.edu.vn`)  
**Hạn nộp:** `07/01/2027` · **GitHub:** https://github.com/tdkhoa06/Final_NLP · **Google Drive:** https://drive.google.com/drive/folders/1r1AVLiBZQ5-kXX_d0d930fnoLYZB7bFX

---

## 1. Bốn hạng mục nộp bài bắt buộc

- [x] **01_Report (`main.pdf`)** — Đúng **4 trang** chuẩn ACL, `PDFLATEX_EXIT=0`, 0 lỗi, TikZ Figure 1 (`M2 LoRA`, `T3: 48 kHz`), đủ **8 bảng**, **4 biểu đồ vector**, có **`B3`**, **`Micro vs Page-level F1`** tách rõ (`+27.4 pp` micro / `+31.59 pp` page-level, **`p = 0.0002`**), **`CIDEr no-pen` sensitivity** (`0.85 → 4.59 / 4.62`), **`Clean-Ref Audit`**, **Dual-Rater Human Eval (`N=80`, 400 cặp, `4.18±0.87/5`, `κ_w = 0.646`, `±1: 92.8%`)**. Đồng bộ Drive (`668,693` B).
- [x] **02_Slides (`Talking_Pictures_Slides_VN03.{pptx,pdf}`)** — Bộ **17 slide** 16:9 editable (`Times New Roman`), Slide 8 đã tách rõ **`Δ R-L (page)`**, **`Δ Num. F1 (page)`**, **`Micro P/F1`**, **`CIDEr no-pen`**, Slide 16–17 cập nhật Human Eval kép & `8 bảng`. Đồng bộ Drive.
- [x] **03_Demo_Web_And_Audio (`demo_web_offline.zip`)** — Giao diện web tối giản WCAG 2.1 AA, đủ **5/5 trang** có audio studio `T3` `48 kHz` (**`19/19` file `.mp3`** khớp `data.js`), Tab 2 tách rõ Micro vs Page-level + Human Eval kép + CIDEr no-pen. Đồng bộ Drive.
- [x] **04_Code_And_Reproducibility** — `code_and_splits.zip` khớp 100% `REPRODUCIBILITY.md` (đủ `src/` có validation + `analyze_improvements.py` + `eval_clean_ref_audit.py`, 4 notebooks gồm `B3`, toàn bộ `metrics/` mới), **`B1_to_M1_predictions.zip`** (`B1/B2/A1/M1/M1-C/M1-CG`, 468/468 trang), `B3_Qwen3VL4B_ZS_Download.zip` (`468/468`), `NLP_V2_Results_Download.zip` (`1.2 GB`, `M2/M2-C/M2-CG`), `cider_sensitivity_audit.json`, và đủ 4 file Human Eval kép.
- [x] **05_Video_Demo_Optional** — Video **1 file duy nhất `Talking_Pictures_Full_Presentation_And_Demo_VN03_1080p.mp4`** (`6:08`, `21.23 MB`, `368.31s`, 1080p 30 fps, **AAC-LC `48 kHz` stereo `-17.2 dB mean / -1.3 dB peak`**), quay Chrome trực tiếp có con trỏ chuột & phát thật **`T0` vs `T3`** kèm Slide 8 mới (`p = 0.0002`). Đồng bộ Drive (`22,258,461` B).

## 2. Quy ước đặt tên khoa học (nhất quán 100%)

- **`B1–B3`:** Baselines Zero-Shot (`Q2-2B 336²`, `Q2-2B ZS-Dyn`, `Q3-4B ZS-Dyn`)
- **`A1`:** Generic LoRA Ablation (`Q2-2B`)
- **`M1 / M1-C`:** Thế hệ 1 (`Qwen2-VL-2B` + LoRA Base / Ctrl.)
- **`M2 / M2-C / M2-CG`:** Thế hệ 2 (`Qwen3-VL-4B` + Merger LoRA + `fp16` ViT + clean SFT + `w=1.8`, Base / Ctrl. / +Smart Guard)
- **`T0–T3`:** Tiến hóa TTS (`T0` Edge thô → `T1` Edge+TN → `T2` Edge trộn 2 giọng → **`T3` VieNeu 48 kHz 1 giọng**)

## 3. Việc nhỏ khuyến nghị phía người dùng trước ngày nộp

- [ ] **Bảo mật quyền chia sẻ Google Drive:** Hiện thư mục gốc đang để **`Anyone with the link → Editor (writer)`** — hãy đổi ngay sang **`Viewer (reader)`** để không ai vô tình xóa/sửa bài nộp.
- [ ] **Dọn gọn 2 file cũ (tùy chọn):** Có thể xóa `02_Slides/fig4_v2_training_curve.png` (đã thay bằng `fig4_m2_training_curve.png`) và `05_Video_Demo_Optional/Talking_Pictures_Demo_VN03_1080p.mp4` (`2:10` teaser cũ).
- [x] **Human Eval kép độc lập (`N=80` trang, `400` cặp):** Đã hoàn tất 100% — Khoa (`4.26±0.95`), Nhi (`4.10±0.97`, 80 ghi chú định tính) → **Mean `4.18±0.87/5`, Exact `58.0%`, `±1` `92.8%`, `κ = 0.355`, `κ_w = 0.646` (OCR `κ_w = 0.707`)**.
