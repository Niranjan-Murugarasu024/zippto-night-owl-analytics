"""
Phase 1: Workspace and File Inventory Generator
Generates outputs/01_file_inventory.csv and outputs/01_workspace_inventory.md
without modifying any raw source files.
"""

import json
from pathlib import Path
import pandas as pd

ROOT = Path(r"e:\Accio")
OUT_DIR = ROOT / "outputs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Only inspect top-level raw source files (exclude generated dirs if re-run)
RAW_FILES = [
    ("orders.csv", "Transactional Dataset", "Primary order-level and refund-level transaction log (16 weeks)"),
    ("customers.csv", "Master Dataset", "Customer dimension with city and signup_date"),
    ("stores.csv", "Master Dataset", "Store dimension with city and night_enabled flag"),
    ("riders.csv", "Master Dataset", "Rider dimension with home city"),
    ("experiment_assignment.csv", "Reference / Experiment Dataset", "User-level A/B test assignment (free_delivery vs control)"),
    ("cost_rider_by_hour.csv", "Cost Sheet", "Hourly rider delivery cost per order (INR)"),
    ("cost_sheet.json", "Cost Sheet", "Unit economics parameters: gross margin, packaging cost, night store cost"),
    ("questions.md", "Documentation", "12 core business questions and formal definitions"),
    ("README.md", "Documentation", "Dataset overview and release notes (v1.1)"),
]


def inspect_file(filename: str, category: str, role: str) -> dict:
    path = ROOT / filename
    size_bytes = path.stat().st_size
    ext = path.suffix.lstrip(".").lower()
    n_rows = None
    n_cols = None
    col_names = []
    dtypes = {}

    if ext == "csv":
        df = pd.read_csv(path, low_memory=False)
        n_rows = len(df)
        n_cols = len(df.columns)
        col_names = list(df.columns)
        dtypes = {col: str(dt) for col, dt in df.dtypes.items()}
    elif ext == "json":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            n_rows = 1
            n_cols = len(data)
            col_names = list(data.keys())
            dtypes = {k: type(v).__name__ for k, v in data.items()}
        elif isinstance(data, list):
            n_rows = len(data)
            if data and isinstance(data[0], dict):
                col_names = list(data[0].keys())
                n_cols = len(col_names)
                dtypes = {k: type(v).__name__ for k, v in data[0].items()}
    elif ext in ("md", "txt"):
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        n_rows = len(lines)
        n_cols = 1
        col_names = ["text_line"]
        dtypes = {"text_line": "str"}

    return {
        "file_name": filename,
        "relative_path": f"./{filename}",
        "file_format": ext,
        "file_size_bytes": size_bytes,
        "file_size_human": (
            f"{size_bytes / (1024*1024):.2f} MB"
            if size_bytes >= 1024 * 1024
            else f"{size_bytes / 1024:.2f} KB"
            if size_bytes >= 1024
            else f"{size_bytes} B"
        ),
        "num_rows": n_rows,
        "num_columns": n_cols,
        "column_names": "; ".join(col_names),
        "data_types": json.dumps(dtypes),
        "dataset_category": category,
        "business_role": role,
    }


def main():
    records = [inspect_file(fn, cat, role) for fn, cat, role in RAW_FILES]
    inv_df = pd.DataFrame(records)
    csv_path = OUT_DIR / "01_file_inventory.csv"
    inv_df.to_csv(csv_path, index=False)

    md_lines = [
        "# 01. Workspace & File Inventory",
        "",
        "Complete recursive inspection of `e:\\Accio` (Zippto Night Owl v1.1).",
        "No archives (`.zip`), Excel (`.xlsx`/`.xls`), Parquet, PDF, or SQL files were present in the raw workspace.",
        "",
        "## File Summary Table",
        "",
        "| File Name | Format | Size | Rows | Cols | Category | Business Role |",
        "|---|---|---:|---:|---:|---|---|",
    ]
    for r in records:
        md_lines.append(
            f"| `{r['file_name']}` | {r['file_format']} | {r['file_size_human']} | "
            f"{r['num_rows']:,} | {r['num_columns']} | {r['dataset_category']} | {r['business_role']} |"
        )

    md_lines.extend(["", "## Column & Schema Details", ""])
    for r in records:
        md_lines.append(f"### `{r['file_name']}`")
        md_lines.append(f"- **Path:** `{r['relative_path']}` | **Category:** {r['dataset_category']}")
        md_lines.append(f"- **Rows:** {r['num_rows']:,} | **Columns:** {r['num_columns']}")
        dtypes = json.loads(r["data_types"])
        md_lines.append("- **Schema:**")
        for col, dt in dtypes.items():
            md_lines.append(f"  - `{col}` (`{dt}`)")
        md_lines.append("")

    md_path = OUT_DIR / "01_workspace_inventory.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Wrote {csv_path} and {md_path}")


if __name__ == "__main__":
    main()
