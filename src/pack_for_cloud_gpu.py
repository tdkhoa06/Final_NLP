"""Bundle Processed Dataset + `src/` Codebase into a single portable archive for Colab / Kaggle GPU.

Creates `d:/HK1-Year3/NLP/FINAL_PROJECT/SGK_VI_Cloud_Bundle.zip` containing:
- `src/*.py`
- `requirements.txt`
- `Data/Processed_SGK_VI/dataset_audit_report.json`
- `Data/Processed_SGK_VI/removed_blank_pages.json`
- `Data/Processed_SGK_VI/splits/*.jsonl`
- `Data/Processed_SGK_VI/images/*` (all 2,584 verified images)

Upload this single `.zip` to Google Drive or Kaggle Datasets to run the entire training,
baseline, ablation, evaluation, and Vietnamese TTS pipeline in one click.
"""

import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_ZIP = PROJECT_ROOT / "SGK_VI_Cloud_Bundle.zip"


def main():
    files_to_pack = []
    files_to_pack.append(PROJECT_ROOT / "requirements.txt")
    files_to_pack.extend(sorted((PROJECT_ROOT / "src").glob("*.py")))

    proc_root = PROJECT_ROOT / "Data" / "Processed_SGK_VI"
    assert proc_root.exists(), "Run `python src/prepare_dataset.py` first!"
    for p in sorted(proc_root.rglob("*")):
        if p.is_file():
            files_to_pack.append(p)

    print(f"Packing {len(files_to_pack)} files into {OUT_ZIP} ...")
    # Use ZIP_STORED for already-compressed PNG/JPG images to make bundling fast (<15s)
    with zipfile.ZipFile(OUT_ZIP, "w") as zf:
        for fp in files_to_pack:
            rel = fp.relative_to(PROJECT_ROOT).as_posix()
            comp = (
                zipfile.ZIP_STORED
                if fp.suffix.lower() in (".jpg", ".jpeg", ".png")
                else zipfile.ZIP_DEFLATED
            )
            zf.write(fp, arcname=rel, compress_type=comp)

    size_mb = OUT_ZIP.stat().st_size / (1024 * 1024)
    print(f"[DONE] Created {OUT_ZIP} ({size_mb:.1f} MB, {len(files_to_pack)} files).")


if __name__ == "__main__":
    main()
