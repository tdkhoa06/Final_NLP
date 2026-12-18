"""Generate publication-grade EDA and experimental comparison figures for the ACL paper and Canva slides.

Usage:
    # 1. Generate Dataset EDA figure right now (CPU only, from dataset_audit_report.json):
    python src/generate_paper_figures.py

    # 2. Once Kaggle finishes, also generate Model Comparison & Subject-Slice figures:
    python src/generate_paper_figures.py --eval_report outputs/metrics/evaluation_report.json
"""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np


# Restrained ACL / IEEE / NeurIPS scientific palette
NAVY = "#1F3A60"
STEEL = "#5B84B1"
ICE = "#C7D6E8"
LIGHT_GRAY = "#E2E6EC"
DARK_LINE = "#1F2937"


def setup_style():
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "axes.edgecolor": "#333333",
        "axes.linewidth": 0.65,
        "axes.facecolor": "#FFFFFF",
        "figure.facecolor": "#FFFFFF",
        "grid.color": "#E2E8F0",
        "grid.linestyle": "-",
        "grid.linewidth": 0.5,
        "xtick.labelsize": 8.0,
        "ytick.labelsize": 8.0,
        "axes.labelsize": 9.0,
        "axes.titlesize": 9.5,
    })


def generate_dataset_eda_figure(audit_path: Path, out_dir: Path):
    with open(audit_path, "r", encoding="utf-8") as f:
        audit = json.load(f)

    splits = audit["splits"]
    out_dir.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 3, figsize=(11.4, 2.45), dpi=300)
    fig.patch.set_facecolor("#FFFFFF")

    # --- Panel (a): Stratified Book-Level Split by Textbook Series ---
    ax = axes[0]
    split_names = ["Train (13)", "Val (3)", "Test (4)"]
    split_keys = ["train", "val", "test"]
    cd_vals = [splits[k]["collections"].get("Cánh Diều", 0) for k in split_keys]
    ctst_vals = [splits[k]["collections"].get("Chân Trời Sáng Tạo", 0) for k in split_keys]
    kntt_vals = [splits[k]["collections"].get("Kết Nối Tri Thức Với Cuộc Sống", 0) for k in split_keys]

    x = np.arange(len(split_names))
    w = 0.44
    ax.bar(x, cd_vals, width=w, color=NAVY, edgecolor=DARK_LINE, linewidth=0.6, label="CD")
    ax.bar(x, ctst_vals, width=w, bottom=cd_vals, color=STEEL, edgecolor=DARK_LINE, linewidth=0.6, label="CTST")
    bottom2 = np.array(cd_vals) + np.array(ctst_vals)
    ax.bar(x, kntt_vals, width=w, bottom=bottom2, color=ICE, edgecolor=DARK_LINE, linewidth=0.6, label="KNTT")

    totals = np.array(cd_vals) + np.array(ctst_vals) + np.array(kntt_vals)
    for i, tot in enumerate(totals):
        ax.text(x[i], tot + 35, f"{tot:,}", ha="center", va="bottom", fontsize=8.0, color="#111111")

    ax.set_xticks(x)
    ax.set_xticklabels(split_names)
    ax.set_ylabel("Pages (N = 2,583)")
    ax.set_title("(a) Stratified Book-Level Split", pad=7)
    ax.set_ylim(0, max(totals) * 1.18)
    ax.yaxis.grid(True, alpha=0.85)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fancybox=False, fontsize=7.3, loc="upper right")

    # --- Panel (b): Subject Coverage by Split ---
    ax = axes[1]
    subjects = ["Vietnamese", "Mathematics", "Sci. & Soc.", "Ethics", "Informatics"]
    subj_keys = ["Tiếng Việt", "Toán", "Tự nhiên và Xã hội", "Đạo đức", "Tin học"]
    train_s = [splits["train"]["subjects"].get(k, 0) for k in subj_keys]
    val_s = [splits["val"]["subjects"].get(k, 0) for k in subj_keys]
    test_s = [splits["test"]["subjects"].get(k, 0) for k in subj_keys]

    y = np.arange(len(subjects))
    h = 0.24
    ax.barh(y - h, train_s, height=h, color=NAVY, edgecolor=DARK_LINE, linewidth=0.5, label="Train")
    ax.barh(y, val_s, height=h, color=STEEL, edgecolor=DARK_LINE, linewidth=0.5, label="Val")
    ax.barh(y + h, test_s, height=h, color=ICE, edgecolor=DARK_LINE, linewidth=0.5, label="Test")

    ax.set_yticks(y)
    ax.set_yticklabels(subjects)
    ax.invert_yaxis()
    ax.set_xlabel("Pages")
    ax.set_title("(b) Subject Coverage by Split", pad=7)
    ax.xaxis.grid(True, alpha=0.85)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fancybox=False, fontsize=7.3, loc="lower right")

    # --- Panel (c): Caption Length by Granularity ---
    ax = axes[2]
    cats = [
        "Short\n(CD)",
        "Short\n(CTST/KNTT)",
        "Detail\n(CD)",
        "Detail\n(CTST/KNTT)",
    ]
    avg_words = [30.0, 43.0, 272.0, 743.3]
    colors = [LIGHT_GRAY, LIGHT_GRAY, STEEL, NAVY]
    bars = ax.bar(np.arange(len(cats)), avg_words, width=0.44, color=colors, edgecolor=DARK_LINE, linewidth=0.6)
    for bar, val in zip(bars, avg_words):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + 16,
            f"{val:.1f}",
            ha="center",
            va="bottom",
            fontsize=8.0,
            color="#111111",
        )
    ax.set_xticks(np.arange(len(cats)))
    ax.set_xticklabels(cats, fontsize=7.5)
    ax.set_ylabel("Mean Words")
    ax.set_title("(c) Caption Length by Granularity", pad=7)
    ax.set_ylim(0, 865)
    ax.yaxis.grid(True, alpha=0.85)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout(pad=0.9, w_pad=1.4)
    png_path = out_dir / "fig1_dataset_eda.png"
    pdf_path = out_dir / "fig1_dataset_eda.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    print(f"[DONE] Saved {png_path} and {pdf_path}")


def generate_eval_figures(eval_report_path: Path, out_dir: Path):
    with open(eval_report_path, "r", encoding="utf-8") as f:
        rep = json.load(f)

    out_dir.mkdir(parents=True, exist_ok=True)
    mode_order = [
        ("baseline_lowres_336", "B1: Low-Res 336"),
        ("baseline_zeroshot_dyn", "B2: Zero-Shot Dyn"),
        ("ablation_lora_generic", "Abl: LoRA Generic"),
        ("proposed_unconditioned", "Ours (Uncond.)"),
        ("proposed_controlled", "Ours (Controlled)"),
    ]
    present = [(k, lbl) for k, lbl in mode_order if k in rep]
    if not present:
        print("[WARN] No matching experiment modes found in evaluation_report.json")
        return

    labels = [lbl for _, lbl in present]
    rouge_det = [rep[k]["overall_detail"]["rougeL"] for k, _ in present]
    cider_det = [rep[k]["overall_detail"]["ciderD"] for k, _ in present]
    num_rec = [rep[k]["overall_detail"]["numeric_recall_pct"] for k, _ in present]
    q_keep = [rep[k]["overall_detail"]["question_preservation_pct"] for k, _ in present]

    fig, axes = plt.subplots(1, 2, figsize=(10.8, 2.7), dpi=300)

    # Panel A: ROUGE-L & CIDEr-D (scaled x10 for visual pairing)
    ax = axes[0]
    x = np.arange(len(labels))
    w = 0.34
    b1 = ax.bar(x - w / 2, rouge_det, width=w, color=NAVY, edgecolor=DARK_LINE, linewidth=0.6, label="ROUGE-L")
    b2 = ax.bar(x + w / 2, [c * 10 for c in cider_det], width=w, color=STEEL, edgecolor=DARK_LINE, linewidth=0.6, label="CIDEr-D (x10)")
    for b in b1:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{b.get_height():.1f}", ha="center", fontsize=7.8)
    for b, raw_c in zip(b2, cider_det):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{raw_c:.2f}", ha="center", fontsize=7.8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.8, rotation=10)
    ax.set_ylabel("Score")
    ax.set_title("(a) Lexical & Consensus Quality", pad=7)
    ax.yaxis.grid(True, alpha=0.85)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fancybox=False, fontsize=7.5)

    # Panel B: Accessibility Metrics (Numeric Recall & Non-Spoiling Question Preservation)
    ax = axes[1]
    b3 = ax.bar(x - w / 2, num_rec, width=w, color=STEEL, edgecolor=DARK_LINE, linewidth=0.6, label="Numeric Recall (%)")
    b4 = ax.bar(x + w / 2, q_keep, width=w, color=ICE, edgecolor=DARK_LINE, linewidth=0.6, label="Non-Spoiling '?' (%)")
    for b in list(b3) + list(b4):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f"{b.get_height():.1f}%", ha="center", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.8, rotation=10)
    ax.set_ylabel("Percentage (%)")
    ax.set_ylim(0, 114)
    ax.set_title("(b) Assistive Fidelity & Non-Spoiling", pad=7)
    ax.yaxis.grid(True, alpha=0.85)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fancybox=False, fontsize=7.5)

    plt.tight_layout(pad=1.0, w_pad=1.4)
    png_path = out_dir / "fig2_model_comparison.png"
    pdf_path = out_dir / "fig2_model_comparison.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    print(f"[DONE] Saved {png_path} and {pdf_path}")


def generate_architecture_figure(out_dir: Path):
    """Draw a minimalist ACL/ICLR-style horizontal architecture & LoRA adaptation diagram."""
    out_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(13.2, 2.7), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 22)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    GRAY_FILL = "#F2F3F5"
    BLUE_FILL = "#EDF2FA"
    BLUE_EDGE = "#2E4E7E"
    CHARCOAL = "#222222"

    def draw_box(x, y, w, h, title, body="", fc="#FFFFFF", ec=CHARCOAL, lw=0.95, title_color="#111111", title_fs=8.8, body_fs=7.6):
        box = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.25,rounding_size=0.45",
            facecolor=fc, edgecolor=ec, linewidth=lw
        )
        ax.add_patch(box)
        if title and body:
            ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color=title_color)
            ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center", fontsize=body_fs, color="#333333", linespacing=1.2)
        elif title:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=title_fs, fontweight="bold", color=title_color, linespacing=1.25)

    def draw_arrow(pts, color=CHARCOAL, lw=0.95):
        for i in range(len(pts) - 2):
            ax.plot([pts[i][0], pts[i + 1][0]], [pts[i][1], pts[i + 1][1]], color=color, linewidth=lw)
        arr = FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=10, color=color, linewidth=lw)
        ax.add_patch(arr)

    # 1. Inputs
    draw_box(0.8, 12.6, 13.8, 6.8, "Page Image I", "Portrait RGB Scan", fc="#FFFFFF")
    draw_box(0.8, 2.2, 13.8, 6.8, "Prompt g", "[short] / [detail]", fc="#FFFFFF")

    # 2. Frozen Encoders
    draw_box(18.2, 12.6, 18.8, 6.8, "Vision Encoder", "28x28 Grid, M-RoPE (Frozen)", fc=GRAY_FILL)
    draw_box(18.2, 2.2, 18.8, 6.8, "Text Embedding", "Prompt Mask (-100) (Frozen)", fc=GRAY_FILL)

    # 3. Multimodal Sequence
    draw_box(40.4, 3.0, 9.2, 15.6, "Tokens x", "[256, 896]\nvis + text", fc="#FFFFFF")

    # 4. Dashed Decoder Container
    outer = FancyBboxPatch(
        (53.0, 0.8), 26.8, 20.4,
        boxstyle="round,pad=0.2,rounding_size=0.55",
        facecolor="#FFFFFF", edgecolor="#777777", linewidth=0.9, linestyle="--"
    )
    ax.add_patch(outer)
    ax.text(66.4, 20.2, "Qwen2-2B Decoder (Attn & MLP)", ha="center", va="top", fontsize=8.3, fontweight="bold", color="#222222")

    draw_box(54.8, 11.8, 18.5, 6.4, "Pretrained W0 x", "4-bit NF4 (Frozen)", fc=GRAY_FILL)
    draw_box(54.8, 2.2, 18.5, 6.6, "LoRA (alpha/r) BAx", "r=16, alpha=32 (0.83% params)", fc=BLUE_FILL, ec=BLUE_EDGE, lw=1.15, title_color=BLUE_EDGE)

    circle = patches.Circle((76.6, 10.3), radius=1.45, facecolor="#FFFFFF", edgecolor=CHARCOAL, linewidth=0.95)
    ax.add_patch(circle)
    ax.text(76.6, 10.3, "+", ha="center", va="center", fontsize=11, fontweight="bold", color=CHARCOAL)

    # 5. Outputs
    draw_box(83.2, 12.6, 16.0, 6.8, "Caption Y", "short / detail (keeps '?')", fc="#FFFFFF")
    draw_box(83.2, 2.2, 16.0, 6.8, "Normalizer + TTS", "Math -> Audio (.mp3)", fc="#FFFFFF")

    # Arrows
    draw_arrow([(14.85, 16.0), (17.95, 16.0)])
    draw_arrow([(14.85, 5.6), (17.95, 5.6)])
    draw_arrow([(37.25, 16.0), (40.15, 16.0)])
    draw_arrow([(37.25, 5.6), (40.15, 5.6)])
    draw_arrow([(49.85, 10.8), (51.8, 10.8), (51.8, 15.0), (54.55, 15.0)])
    draw_arrow([(49.85, 10.8), (51.8, 10.8), (51.8, 5.5), (54.55, 5.5)])
    draw_arrow([(73.55, 15.0), (76.6, 15.0), (76.6, 11.95)])
    draw_arrow([(73.55, 5.5), (76.6, 5.5), (76.6, 8.65)])
    draw_arrow([(78.25, 10.3), (81.0, 10.3), (81.0, 16.0), (82.95, 16.0)])
    draw_arrow([(91.2, 12.35), (91.2, 9.25)])

    png_path = out_dir / "fig0_architecture_pipeline.png"
    pdf_path = out_dir / "fig0_architecture_pipeline.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    plt.close(fig)
    print(f"[DONE] Saved {png_path} and {pdf_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit_json", type=str, default="Data/Processed_SGK_VI/dataset_audit_report.json")
    parser.add_argument("--eval_report", type=str, default="")
    parser.add_argument("--out_dir", type=str, default="report_acl/figures")
    args = parser.parse_args()

    setup_style()
    out_dir = Path(args.out_dir)
    generate_architecture_figure(out_dir)
    generate_dataset_eda_figure(Path(args.audit_json), out_dir)
    if args.eval_report:
        generate_eval_figures(Path(args.eval_report), out_dir)


if __name__ == "__main__":
    main()
