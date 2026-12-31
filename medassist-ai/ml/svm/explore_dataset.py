"""Task A - look at the dataset BEFORE training anything.

Run:  .\\.venv\\Scripts\\python.exe explore_dataset.py
Optional: --data path\\to\\file.csv

It only READS the CSV. It prints a report and saves it to model/exploration_report.txt
"""

import argparse

import pandas as pd

from preprocessing import (DEFAULT_CSV, MODEL_DIR, TARGET_COL, clean_symptom,
                           load_raw, prepare_data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(DEFAULT_CSV), help="path to the CSV file")
    args = parser.parse_args()

    lines = []

    def out(text=""):
        print(text)
        lines.append(str(text))

    df, symptom_cols = load_raw(args.data)

    out("=== 1. SHAPE AND COLUMNS ===")
    out(f"File: {args.data}")
    out(f"Shape (rows, columns): {df.shape}")
    out(f"Target column: {TARGET_COL}")
    out(f"Symptom columns ({len(symptom_cols)}): {symptom_cols[0]} ... {symptom_cols[-1]}")

    out("\n=== 2. MISSING VALUES (empty cells) ===")
    missing = df.isna().sum()
    out(missing.to_string())
    symptom_cells = df[symptom_cols]
    out(f"\nEmpty symptom cells: {int(symptom_cells.isna().sum().sum())} of {symptom_cells.size} "
        f"({symptom_cells.isna().sum().sum() / symptom_cells.size:.1%})")
    out(f"Rows with a missing disease name: {int(df[TARGET_COL].isna().sum())}")

    out("\n=== 3. DUPLICATES ===")
    out(f"Exact duplicate rows in the raw file: {int(df.duplicated().sum())}")
    records, info = prepare_data(args.data, drop_duplicates=False)
    out(f"Duplicates after cleaning (same disease + same SET of symptoms, any order): "
        f"{info['duplicates_found']} of {info['final_rows']} rows")
    unique_rows = info["final_rows"] - info["duplicates_found"]
    out(f"Unique (disease, symptom-set) rows: {unique_rows}")

    # Same symptom set but different diseases = genuinely ambiguous rows
    key = records["symptoms"].map(",".join)
    per_set = records.assign(key=key).groupby("key")["disease"].nunique()
    out(f"Symptom sets that appear under MORE THAN ONE disease: {int((per_set > 1).sum())}")

    out("\n=== 4. DISEASES (target labels) ===")
    counts = records["disease"].value_counts()
    out(f"Unique diseases: {counts.size}")
    out(f"Rows per disease: min={counts.min()}, max={counts.max()}, median={counts.median():.0f}")
    out("\nDisease distribution (all rows, before removing duplicates):")
    out(counts.to_string())
    unique_counts = records.assign(key=key).drop_duplicates(["disease", "key"])["disease"].value_counts()
    out("\nUnique rows per disease (after removing duplicates):")
    out(unique_counts.to_string())

    out("\n=== 5. SYMPTOMS ===")
    raw_names = pd.unique(symptom_cells.stack().astype(str))
    cleaned_names = sorted({clean_symptom(v) for v in raw_names if clean_symptom(v)})
    out(f"Unique symptom spellings in the raw file: {len(raw_names)}")
    out(f"Unique symptoms after cleaning (spaces/case fixed): {len(cleaned_names)}")
    sizes = records["symptoms"].map(len)
    out(f"Symptoms per row: min={sizes.min()}, max={sizes.max()}, mean={sizes.mean():.2f}")
    out("\nAll cleaned symptom names:")
    out(", ".join(cleaned_names))

    MODEL_DIR.mkdir(exist_ok=True)
    report = MODEL_DIR / "exploration_report.txt"
    report.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSaved report to {report}")


if __name__ == "__main__":
    main()
