# Checklist Nộp Bài Cuối Kỳ (Theo Yêu Cầu Môn Học & Hướng Dẫn TA)

Thành viên thực hiện: **Trần Đăng Khoa (24127425)** · **Dương Bảo Nhi (24127096)**

Dựa trên ảnh chụp yêu cầu mục `6. Hình thức nộp` và phản hồi của chị Lan Anh (`21/12/2026`):

## 1. Các hạng mục nộp (Google Drive folder — bật *Anyone with the link can view*)

```text
NLP_Final_VN03_TalkingPictures/
├── 01_Report/
│   └── main.pdf                         # Báo cáo chuẩn ACL Short Paper (đã điền đủ tên/MSSV + kết quả V7 & V2!)
├── 02_Slides/
│   └── Talking_Pictures_Slides.pdf      # Xuất từ Canva (≤ 20 trang, cập nhật theo PRESENTATION_SCRIPT_AND_SLIDE_UPDATES.md)
├── 03_Demo_Web_And_Audio/
│   ├── demo_web/                        # Mở trực tiếp index.html (offline, WCAG 2.1 AA, đủ V7 + V2 + 9 file .mp3 48 kHz!)
│   └── audio_demos/                     # Nằm sẵn trong demo_web/assets/audio/ (có V2 Toán 3 tr.83 SHORT/DETAIL)
├── 04_Code_And_Reproducibility/
│   ├── README.md                        # Link GitHub: https://github.com/tdkhoa06/Final_NLP
│   ├── REPRODUCIBILITY.md               # Hướng dẫn chạy lại kiểm chứng số liệu
│   ├── requirements.txt
│   ├── src/
│   ├── notebooks/
│   │   ├── Talking_Pictures_Full_Pipeline_GPU.ipynb   # V7 (Qwen2-VL-2B)
│   │   └── Talking_Pictures_V2_SOTA_GPU.ipynb         # V2 (Qwen3-VL-4B)
│   ├── Data/Processed_SGK_VI/           # Hoặc SGK_VI_Cloud_Bundle.zip (1.5 GB)
│   └── NLP_V2_Results_Download.zip      # Full V2 outputs + final_lora_adapter + metrics (1.26 GB)
└── 05_Video_Demo_Optional/              # (Optional) Video quay màn hình 2 phút theo kịch bản
```

## 2. Trạng thái trước hạn **28/12/2026**
- [x] Huấn luyện & đánh giá **V7 `Qwen2-VL-2B`** (`COMPLETE`, `scriptVersionId=387244503`)
- [x] Huấn luyện & đánh giá **V2 `Qwen3-VL-4B`** (`COMPLETE`, `scriptVersionId=388324955`: **SHORT CIDEr `1.536`**, **DETAIL BLEU-4 `41.65` / ROUGE-L `56.68` / NumRec `86.9%` / Q-Keep `99.4%`**, **Smart Guard `99.72/100`**)
- [x] Sinh audio **V2 `Trúc Ly` 48 kHz** (`v2_page084_real_short_truc_ly.mp3` & `v2_page084_real_detail_truc_ly.mp3`)
- [x] Điền **họ tên + MSSV thật** và toàn bộ số liệu **V7 → V2** vào `report_acl/main.tex` → biên dịch `report_acl/main.pdf`
- [x] Cập nhật **`demo_web/index.html` + `demo_web/data.js`** với đủ V7 & V2
- [ ] Kiểm tra **`Ctrl + J`** trên Chrome để tải xong **`NLP_V2_Results_Download.zip` (`1.26 GB`)** bỏ vào Drive
- [ ] Cập nhật **Slide Canva** theo bảng trong `PRESENTATION_SCRIPT_AND_SLIDE_UPDATES.md` rồi upload Drive (mở comment `\DriveFolderURL` trong `report_acl/main.tex` nếu muốn đính link Drive vào PDF)
- *(Tùy chọn)* Chấm tay 80 trang trong `outputs/metrics/accessibility_audit_80pages_v2.json` bởi 2 thành viên rồi chạy `python src/human_eval_stats.py` để lấy Cohen's Kappa / QWK.
- *(Tùy chọn)* Quay video demo 2 phút.
