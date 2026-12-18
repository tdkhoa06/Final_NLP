"""Centralized Vietnamese prompts for Multi-Granularity Textbook Image Captioning.

Grounded in:
- Lundgard & Satyanarayan (IEEE TVCG / VIS 2021, MIT CSAIL): Four-Level Semantic Content Model
  for accessible descriptions (brief structural overview -> on-demand detailed description).
- Gurari et al. (ECCV 2020, VizWiz-Captions): High text/OCR reliance for blind users.
"""

SYSTEM_PROMPT_VI = (
    "Bạn là trợ lý thị giác chuyên chuyển đổi trang sách giáo khoa tiếng Việt thành lời mô tả "
    "rõ ràng, chính xác và mạch lạc để đọc thành tiếng cho học sinh khiếm thị. "
    "Hãy đọc chính xác mọi chữ in, dấu tiếng Việt, con số và ký hiệu; trình bày theo thứ tự "
    "từ trên xuống dưới, từ trái sang phải; tuyệt đối không bịa thêm chi tiết ngoài trang sách "
    "và không tự ý giải hay điền đáp án vào các ô trống hoặc dấu chấm hỏi (?) của bài tập."
)

PROMPTS_VI = {
    # Level 1-2: Brief overview (~25-50 words)
    "short": (
        "[CHẾ ĐỘ: TỔNG QUAN NGẮN] Hãy mô tả ngắn gọn nội dung tổng quan của trang sách giáo khoa này "
        "trong khoảng 1 đến 3 câu để học sinh khiếm thị nắm nhanh chủ đề và cấu trúc chính của trang."
    ),
    # Unified unconditioned detail prompt (0 metadata / mode hints at test time)
    "detail_generic": (
        "[CHẾ ĐỘ: CHI TIẾT] Hãy mô tả chi tiết toàn bộ nội dung trang sách giáo khoa này theo trình tự "
        "hợp lý cho học sinh khiếm thị, bao gồm tiêu đề, văn bản bài học hoặc đề bài tập, các hình ảnh "
        "minh họa, bố cục không gian và các ô trống/dấu hỏi cần làm."
    ),
    # Verbosity-controlled pedagogical/structural detail (~200-350 words, matches Set 2 distribution)
    "detail_concise": (
        "[CHẾ ĐỘ: CHI TIẾT TRỌNG TÂM] Hãy mô tả chi tiết nhưng súc tích cấu trúc bài học của trang sách "
        "giáo khoa này (khoảng 200–350 từ), tập trung đọc chính xác tiêu đề, từng đề bài tập, chữ in, "
        "con số, các nhóm hình minh họa phục vụ bài học và vị trí các ô dấu chấm hỏi (?)."
    ),
    # Verbosity-controlled exhaustive visual + OCR detail (~600-850 words, matches Set 1 distribution)
    "detail_comprehensive": (
        "[CHẾ ĐỘ: CHI TIẾT TOÀN DIỆN] Hãy mô tả chi tiết và toàn diện mọi yếu tố thị giác lẫn văn bản "
        "trên trang sách giáo khoa này (khoảng 600–850 từ), bao gồm bố cục trang, màu sắc nền và khung, "
        "tiêu đề, toàn bộ nội dung chữ in, đặc điểm hình dáng/màu sắc/hành động của từng nhân vật hoặc "
        "đồ vật minh họa từ trên xuống dưới, từ trái sang phải."
    ),
}


def get_detail_mode_by_source(source_group: str) -> str:
    """Map dataset annotation branch to its natural verbosity mode without leaking book identity."""
    if source_group == "set1_ctst_kntt":
        return "detail_comprehensive"
    if source_group == "set2_canhdieu":
        return "detail_concise"
    return "detail_generic"
