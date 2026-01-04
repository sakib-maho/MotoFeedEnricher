#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
tests/test.py

Sanity + accuracy tests for the fairings feed pipeline.

Checks (on ALL rows, no sampling):
- Input/output files exist
- Enriched master has same number of rows as merchant
- Parsed rows + unmatched rows == total merchant rows
- Coverage & consistency for:
  normalized_brand, normalized_model, year_start, year_end,
  fitment_years_list, fitment_exact_years, color_list,
  normalized_title, custom_label_0–3

Also writes:
- Test log to:  output/test_results/test_YYYYMMDD_HHMMSS.log
- Charts to:    output/test_results/
    - coverage_by_field.png
    - parsed_vs_unmatched.png
    - year_start_vs_year_end.png

Run from project root:

    ./test.sh
    # or
    python tests/test.py
"""

import sys
from pathlib import Path
from datetime import datetime

import pandas as pd
import matplotlib

matplotlib.use("Agg")  # non-GUI backend for saving PNGs
import matplotlib.pyplot as plt

# Make sure we can import fairings_pipeline from project root
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from fairings_pipeline import detect_id_column  # reuse from pipeline


DATA_DIR = ROOT_DIR / "data"
OUTPUT_DIR = ROOT_DIR / "output"

LOG_FH = None  # will be set in __main__


def log_line(msg: str):
    """Print to console and write to log file."""
    print(msg)
    if LOG_FH is not None:
        LOG_FH.write(msg + "\n")


def ok(msg: str):
    log_line(f"✅ {msg}")


def fail(msg: str):
    log_line(f"❌ {msg}")


def coverage(series: pd.Series):
    total = len(series)
    non_empty = (~series.isna()) & (series.astype(str).str.strip() != "")
    filled = int(non_empty.sum())
    pct = (filled / total * 100.0) if total else 0.0
    return total, filled, pct, non_empty


def create_charts(
    master_df: pd.DataFrame,
    parsed_mask: pd.Series,
    unmatched_df: pd.DataFrame,
    field_coverage: dict,
    charts_dir: Path,
):
    """Create summary charts and save them as PNG files."""
    charts_dir.mkdir(parents=True, exist_ok=True)

    # 1) Coverage by field (bar chart)
    if field_coverage:
        fields = list(field_coverage.keys())
        percents = [field_coverage[f] for f in fields]

        plt.figure(figsize=(10, 5))
        plt.bar(range(len(fields)), percents)
        plt.xticks(range(len(fields)), fields, rotation=45, ha="right")
        plt.ylabel("Filled rows (%)")
        plt.title("Field coverage across all rows")
        plt.tight_layout()
        coverage_path = charts_dir / "coverage_by_field.png"
        plt.savefig(coverage_path)
        plt.close()
        ok(f"Chart saved: {coverage_path}")

    # 2) Parsed vs unmatched (bar chart)
    parsed_count = int(parsed_mask.sum())
    unmatched_count = len(unmatched_df)

    plt.figure(figsize=(6, 4))
    x_labels = ["Parsed rows", "Unmatched rows"]
    counts = [parsed_count, unmatched_count]
    plt.bar(range(len(x_labels)), counts)
    plt.xticks(range(len(x_labels)), x_labels)
    plt.ylabel("Row count")
    plt.title("Parsed vs Unmatched rows")
    plt.tight_layout()
    pvu_path = charts_dir / "parsed_vs_unmatched.png"
    plt.savefig(pvu_path)
    plt.close()
    ok(f"Chart saved: {pvu_path}")

    # 3) Year_start vs year_end scatter
    if "year_start" in master_df.columns and "year_end" in master_df.columns:
        year_mask = master_df["year_start"].notna() & master_df["year_end"].notna()
        if int(year_mask.sum()) > 0:
            xs = master_df.loc[year_mask, "year_start"].astype(int)
            ys = master_df.loc[year_mask, "year_end"].astype(int)

            plt.figure(figsize=(6, 6))
            plt.scatter(xs, ys, alpha=0.3)
            plt.xlabel("year_start")
            plt.ylabel("year_end")
            plt.title("Year ranges: year_start vs year_end")
            # Optional: diagonal reference line
            ymin, ymax = min(xs.min(), ys.min()), max(xs.max(), ys.max())
            plt.plot([ymin, ymax], [ymin, ymax])
            plt.tight_layout()
            ys_path = charts_dir / "year_start_vs_year_end.png"
            plt.savefig(ys_path)
            plt.close()
            ok(f"Chart saved: {ys_path}")
        else:
            ok("No valid year_start/year_end rows for scatter plot")
    else:
        ok("year_start/year_end columns missing, skipping scatter plot")


def main() -> int:
    all_ok = True

    merchant_path = DATA_DIR / "merchant_feed.csv"
    master_path = OUTPUT_DIR / "fairings_merchant_enriched_master.csv"
    unmatched_path = OUTPUT_DIR / "fairings_unmatched.csv"

    # ---------- 1. Check files exist ----------
    if not merchant_path.is_file():
        fail(f"Merchant file not found: {merchant_path}")
        return 1
    else:
        ok(f"Merchant file found: {merchant_path}")

    if not master_path.is_file():
        fail(f"Enriched master file not found: {master_path}")
        return 1
    else:
        ok(f"Enriched master file found: {master_path}")

    if not unmatched_path.is_file():
        fail(f"Unmatched file not found: {unmatched_path}")
        return 1
    else:
        ok(f"Unmatched file found: {unmatched_path}")

    # ---------- 2. Load data ----------
    merchant_df = pd.read_csv(merchant_path)
    master_df = pd.read_csv(master_path)
    unmatched_df = pd.read_csv(unmatched_path)

    # ---------- 3. Basic row-count checks ----------
    merchant_rows = len(merchant_df)
    ok(f"Merchant row count: {merchant_rows} rows")

    master_rows = len(master_df)
    if master_rows == merchant_rows:
        ok(f"Master row count matches merchant ({master_rows} rows)")
    else:
        fail(
            f"Master row count ({master_rows}) does NOT match merchant ({merchant_rows})"
        )
        all_ok = False

    # ---------- 4. Parsed vs unmatched coverage ----------
    id_col = detect_id_column(merchant_df)

    if id_col and id_col in master_df.columns:
        parsed_mask = (
            (master_df["normalized_brand"].astype(str).str.len() > 0)
            & (master_df["normalized_model"].astype(str).str.len() > 0)
            & (master_df["year_start"].notna())
            & (master_df["year_end"].notna())
        )
        parsed_count = int(parsed_mask.sum())
        unmatched_count = len(unmatched_df)

        # coverage check: parsed + unmatched == total merchant
        if parsed_count + unmatched_count == merchant_rows:
            ok(
                f"Parsed rows + unmatched rows cover all merchant rows "
                f"({parsed_count} parsed + {unmatched_count} unmatched = {merchant_rows})"
            )
        else:
            fail(
                f"Coverage mismatch: parsed ({parsed_count}) + unmatched ({unmatched_count}) "
                f"!= merchant rows ({merchant_rows})"
            )
            all_ok = False

        parsed_pct = (parsed_count / merchant_rows) * 100 if merchant_rows else 0.0
        unmatched_pct = (
            (unmatched_count / merchant_rows) * 100 if merchant_rows else 0.0
        )
        log_line(
            f"\nSummary: {parsed_count} parsed ({parsed_pct:.1f}%), "
            f"{unmatched_count} unmatched ({unmatched_pct:.1f}%)"
        )

        # ID overlap info (not a failure)
        parsed_ids = set(master_df.loc[parsed_mask, id_col].astype(str))
        unmatched_ids = (
            set(unmatched_df["id"].astype(str))
            if "id" in unmatched_df.columns
            else set()
        )
        parsed_ids = {i for i in parsed_ids if i and i.lower() != "nan"}
        unmatched_ids = {i for i in unmatched_ids if i and i.lower() != "nan"}
        overlap = parsed_ids & unmatched_ids
        if len(overlap) == 0:
            ok("No non-empty IDs appear in both parsed rows and unmatched log")
        else:
            ok(
                f"Info: {len(overlap)} non-empty IDs appear in both parsed and unmatched "
                f"(duplicate SKUs across rows)"
            )
    else:
        ok("No suitable ID column found; skipping ID-based checks")
        parsed_mask = (
            (master_df["normalized_brand"].astype(str).str.len() > 0)
            & (master_df["normalized_model"].astype(str).str.len() > 0)
            & (master_df["year_start"].notna())
            & (master_df["year_end"].notna())
        )

    # ---------- 5. Column existence checks ----------
    required_cols = [
        "normalized_brand",
        "normalized_model",
        "year_start",
        "year_end",
        "fitment_years_list",
        "fitment_exact_years",
        "color_list",
        "normalized_title",
        "custom_label_0",
        "custom_label_1",
        "custom_label_2",
        "custom_label_3",
    ]

    for col in required_cols:
        if col in master_df.columns:
            ok(f"Column present: {col}")
        else:
            fail(f"Missing required column: {col}")
            all_ok = False

    if not all(c in master_df.columns for c in required_cols):
        log_line("\n================ RESULT ================")
        log_line("❌ SOME CHECKS FAILED (missing columns)")
        return 1

    total_rows = len(master_df)

    # ---------- 6. Coverage stats (all rows) ----------
    log_line("\n--- Coverage (all rows) ---")
    field_coverage = {}
    for col in required_cols:
        total, filled, pct, _ = coverage(master_df[col])
        field_coverage[col] = pct
        ok(f"{col}: {filled}/{total} rows filled ({pct:.1f}%)")

    # ---------- 7. Year consistency & fitment_years_list ----------
    year_valid_mask = master_df["year_start"].notna() & master_df["year_end"].notna()
    year_order_mask = year_valid_mask & (
        master_df["year_start"] <= master_df["year_end"]
    )
    year_valid_count = int(year_valid_mask.sum())
    year_order_count = int(year_order_mask.sum())

    if year_valid_count == 0:
        fail("No rows with year_start/year_end set")
        all_ok = False
    else:
        ok(f"Rows with year_start & year_end set: {year_valid_count}/{total_rows}")
        if year_order_count == year_valid_count:
            ok("All year_start <= year_end")
        else:
            fail(
                f"{year_valid_count - year_order_count} rows have year_start > year_end"
            )
            all_ok = False

    # Fitment years list accuracy
    matches, mismatches = 0, 0
    for _, row in master_df[year_order_mask].iterrows():
        y1 = int(row["year_start"])
        y2 = int(row["year_end"])
        expected = ", ".join(str(y) for y in range(y1, y2 + 1))
        actual = str(row["fitment_years_list"]).strip()
        if actual == expected:
            matches += 1
        else:
            mismatches += 1

    total_checked = matches + mismatches
    if total_checked > 0:
        pct_match = matches / total_checked * 100.0
        if mismatches == 0:
            ok(
                f"fitment_years_list matches year_start/year_end for "
                f"all {total_checked} rows (100.0%)"
            )
        else:
            fail(
                f"fitment_years_list mismatch on {mismatches}/{total_checked} rows "
                f"({pct_match:.1f}% correct)"
            )
            all_ok = False

    # ---------- 8. fitment_exact_years consistency ----------
    fitment_match, fitment_mismatch = 0, 0
    for _, row in master_df[year_order_mask].iterrows():
        brand = str(row["normalized_brand"])
        model = str(row["normalized_model"])
        y1 = int(row["year_start"])
        y2 = int(row["year_end"])
        lines = ["Fitment (Exact Years):"]
        for y in range(y1, y2 + 1):
            lines.append(f"{brand} {model} {y}")
        expected_block = "\n".join(lines).strip()
        actual_block = str(row["fitment_exact_years"]).strip()
        if actual_block == expected_block:
            fitment_match += 1
        else:
            fitment_mismatch += 1

    total_fitment_checked = fitment_match + fitment_mismatch
    if total_fitment_checked > 0:
        pct_match = fitment_match / total_fitment_checked * 100.0
        if fitment_mismatch == 0:
            ok(
                f"fitment_exact_years matches brand/model/year range for "
                f"all {total_fitment_checked} rows (100.0%)"
            )
        else:
            fail(
                f"fitment_exact_years mismatch on {fitment_mismatch}/"
                f"{total_fitment_checked} rows ({pct_match:.1f}% correct)"
            )
            all_ok = False

    # ---------- 9. custom_label_* consistency ----------
    label0_mismatch = label1_mismatch = label2_mismatch = label3_mismatch = 0

    for _, row in master_df[year_order_mask].iterrows():
        brand = str(row["normalized_brand"])
        model = str(row["normalized_model"])
        y1 = int(row["year_start"])
        y2 = int(row["year_end"])
        expected_label0 = f"{y1}\u2013{y2}"
        if str(row["custom_label_0"]) != expected_label0:
            label0_mismatch += 1
        if str(row["custom_label_1"]) != brand:
            label1_mismatch += 1
        if str(row["custom_label_2"]) != model:
            label2_mismatch += 1
        if str(row["custom_label_3"]) != "Fairings":
            label3_mismatch += 1

    total_labels_checked = int(year_order_mask.sum())
    if total_labels_checked > 0:
        if label0_mismatch == 0:
            ok(f"custom_label_0 matches year range for all {total_labels_checked} rows")
        else:
            fail(
                f"custom_label_0 mismatch on {label0_mismatch}/{total_labels_checked} rows"
            )
            all_ok = False

        if label1_mismatch == 0:
            ok("custom_label_1 matches normalized_brand for all checked rows")
        else:
            fail(
                f"custom_label_1 mismatch on {label1_mismatch}/{total_labels_checked} rows"
            )
            all_ok = False

        if label2_mismatch == 0:
            ok("custom_label_2 matches normalized_model for all checked rows")
        else:
            fail(
                f"custom_label_2 mismatch on {label2_mismatch}/{total_labels_checked} rows"
            )
            all_ok = False

        if label3_mismatch == 0:
            ok('custom_label_3 is "Fairings" for all checked rows')
        else:
            fail(
                f"custom_label_3 mismatch on {label3_mismatch}/{total_labels_checked} rows"
            )
            all_ok = False

    # ---------- 10. normalized_title sanity ----------
    nt_match, nt_mismatch = 0, 0
    for _, row in master_df[year_order_mask].iterrows():
        brand = str(row["normalized_brand"])
        model = str(row["normalized_model"])
        y1 = str(int(row["year_start"]))
        y2 = str(int(row["year_end"]))
        nt = str(row["normalized_title"])
        ok_here = (
            brand in nt
            and model in nt
            and y1 in nt
            and y2 in nt
            and "Motorcycle Fairings Kit" in nt
        )
        if ok_here:
            nt_match += 1
        else:
            nt_mismatch += 1

    total_nt_checked = nt_match + nt_mismatch
    if total_nt_checked > 0:
        pct_match = nt_match / total_nt_checked * 100.0
        if nt_mismatch == 0:
            ok(
                f"normalized_title contains brand/model/year range/keyword "
                f"for all {total_nt_checked} rows (100.0%)"
            )
        else:
            fail(
                f"normalized_title failed consistency check on "
                f"{nt_mismatch}/{total_nt_checked} rows ({pct_match:.1f}% correct)"
            )
            all_ok = False

    # ---------- 11. Charts ----------
    charts_dir = OUTPUT_DIR / "test_results"
    create_charts(master_df, parsed_mask, unmatched_df, field_coverage, charts_dir)

    log_line("\n================ RESULT ================")
    if all_ok:
        log_line("✅ ALL CHECKS PASSED")
        return 0
    else:
        log_line("❌ SOME CHECKS FAILED")
        return 1


if __name__ == "__main__":
    # Prepare log directory and file
    log_dir = OUTPUT_DIR / "test_results"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    LOG_FH = log_path.open("w", encoding="utf-8")
    try:
        exit_code = main()
    finally:
        LOG_FH.close()
    sys.exit(exit_code)
