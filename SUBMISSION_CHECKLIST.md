# Checklist Nộp Bài Cuối Kỳ (Theo Yêu Cầu Môn Học & Hướng Dẫn TA)

Dựa trên ảnh chụp yêu cầu mục `6. Hình thức nộp` và phản hồi của chị Lan Anh (`21/12/2026`):

## 1. Bốn hạng mục nộp (Google Drive folder — bật *Anyone with the link can view*)

```text
NLP_Final_VN03_TalkingPictures/
├── 01_Report/
│   └── main.pdf                         # Báo cáo chuẩn ACL Short Paper (4 trang chính + References + Appendix)
├── 02_Slides/
│   └── Talking_Pictures_Slides.pdf      # Xuất từ Canva (≤ 20 trang, đã sửa Slide 4, 6, 8 + điền kết quả V7)
├── 03_Demo_Web_And_Audio/
│   ├── demo_web/                        # Mở trực tiếp index.html (offline, không cần server/GPU)
│   └── audio_demos/                     # 4 file .mp3 demo (math3_flat vs expressive, Tin học 4 song ngữ)
├── 04_Code_And_Reproducibility/
│   ├── README.md                        # Link GitHub: https://github.com/tdkhoa06/Final_NLP
│   ├── REPRODUCIBILITY.md               # Hướng dẫn chi tiết để GV chạy lại kiểm chứng số liệu
│   ├── requirements.txt
│   ├── src/
│   ├── notebooks/Talking_Pictures_Full_Pipeline_GPU.ipynb
│   ├── Data/Processed_SGK_VI/           # Hoặc SGK_VI_Cloud_Bundle.zip (1.5 GB)
│   └── NLP_Final_Results_Download.zip   # Full 5 .jsonl + 2 LoRA adapters + evaluation_report.json (959 MB)
└── 05_Video_Demo_Optional/              # (Optional) Video quay màn hình 2 phút theo kịch bản
```

## 2. Hai việc thủ công duy nhất còn lại bạn cần làm trước khi nộp
- [ ] Điền **họ tên + MSSV** đầy đủ của các thành viên vào phần `\author{...}` của `report_acl/main.tex` (rồi compile lại) và mở comment / dán **link Google Drive** vào `\DriveFolderURL`.
- [ ] Cập nhật **Slide Canva** theo bảng trong `PRESENTATION_SCRIPT_AND_SLIDE_UPDATES.md` và upload 4 thư mục trên lên Google Drive (bật quyền xem công khai cho link).
- *(Tùy chọn)* Quay video demo 2 phút theo kịch bản có sẵn — cực gọn vì `demo_web/index.html` đã chuẩn bị sẵn hết tab!
- *(Tùy chọn)* Chấm tay 80 trang trong `outputs/metrics/accessibility_audit_80pages.json` để bổ sung điểm Human Evaluation nếu còn thời gian.
