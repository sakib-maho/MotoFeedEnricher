#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SQA Test for Google Merchant Fairings Feed
Validates ONLY: fairings_merchant_enriched_master.csv

Usage:
  python sqa_test_feed.py --master output/fairings_merchant_enriched_master.csv
  python sqa_test_feed.py --master output/fairings_merchant_enriched_master.csv --strict-category
  python sqa_test_feed.py --master output/fairings_merchant_enriched_master.csv --max-examples 10

Notes:
- This script flags issues based on enriched rows (where normalized_title is non-empty).
- It is strict about en-dash (–) in year ranges and detects duplicate year ranges.
"""

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from typing import List, Optional, Dict, Tuple

import pandas as pd


# =============================================================================
# CONFIG (match your pipeline constants)
# =============================================================================

GOOGLE_PRODUCT_CATEGORY_EXPECTED = (
    "Vehicles & Parts > Vehicle Parts & Accessories > "
    "Motor Vehicle Parts > Motorcycle Fairings"
)

PRODUCT_TYPE_PREFIX_EXPECTED = GOOGLE_PRODUCT_CATEGORY_EXPECTED

# Mojibake indicators (expand if you see new ones)
MOJIBAKE_MARKERS = [
    "‚Äì", "â€“", "â€”", "Ã¢â‚¬â€œ", "Ã¢â‚¬â€�", "Â–", "Â—"
]

# Required fixed label
CUSTOM_LABEL_3_EXPECTED = "Motorcycle Fairings Kit"

# Regex
YEAR_RANGE_EN_DASH_RE = re.compile(r"\b(?:19|20)\d{2}–(?:19|20)\d{2}\b")     # must use –
YEAR_RANGE_HYPHEN_RE = re.compile(r"\b(?:19|20)\d{2}-(?:19|20)\d{2}\b")      # bad: uses -
YEAR_RANGE_ANY_RE = re.compile(r"\b(?:19|20)\d{2}[-–—](?:19|20)\d{2}\b")     # any dash
DUPLICATE_MFK_RE = re.compile(r"(?i)\bMotorcycle\s+Fairings\s+Kit\b\s*[-–—]\s*\bMotorcycle\s+Fairings\s+Kit\b")

# Detect duplicated year range like: "2000-2002 2000–2002"
DUPLICATE_YEAR_PAIR_RE = re.compile(
    r"\b((?:19|20)\d{2})[-–—]((?:19|20)\d{2})\b\s+\b\1[-–—]\2\b"
)

# product_type should end with: > Brand > Model > YYYY–YYYY
PRODUCT_TYPE_RE = re.compile(
    r"^" + re.escape(PRODUCT_TYPE_PREFIX_EXPECTED) + r"\s*>\s*.+\s*>\s*.+\s*>\s*(?:19|20)\d{2}–(?:19|20)\d{2}\s*$"
)


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class Issue:
    rule: str
    row_index: int
    column: str
    value: str
    reason: str
    fix: str


# =============================================================================
# HELPERS
# =============================================================================

def safe_str(x) -> str:
    if x is None:
        return ""
    if pd.isna(x):
        return ""
    return str(x)


def is_enriched_row(row: pd.Series) -> bool:
    # enriched if normalized_title is non-empty
    return len(safe_str(row.get("normalized_title", "")).strip()) > 0


def find_mojibake(text: str) -> Optional[str]:
    for m in MOJIBAKE_MARKERS:
        if m in text:
            return m
    return None


def report_header():
    print("=" * 80)
    print("GOOGLE MERCHANT CENTER FEED VALIDATION REPORT")
    print("Senior Data QA Engineer - Strict Compliance Assessment")
    print("=" * 80)
    print("")


def print_summary(issues: List[Issue]):
    print("")
    print("=" * 80)
    print("🧾 FINAL VERDICT")
    print("=" * 80)
    if not issues:
        print("✅ PASS: No validation issues found.")
    else:
        print(f"❌ FAIL: {len(issues)} validation issues found.")


def group_issues(issues: List[Issue]) -> Dict[str, List[Issue]]:
    grouped: Dict[str, List[Issue]] = {}
    for i in issues:
        grouped.setdefault(i.rule, []).append(i)
    return grouped


def print_issues(grouped: Dict[str, List[Issue]], max_examples: int):
    if not grouped:
        return

    print("=" * 80)
    print("📋 ISSUE LIST")
    print("=" * 80)
    print("")

    # stable order
    for rule in sorted(grouped.keys()):
        arr = grouped[rule]
        print(f"{rule}: {len(arr)} issue(s)")
        print("-" * 80)
        for ex in arr[:max_examples]:
            print(f"[{rule}] Row {ex.row_index}, Column '{ex.column}': {ex.value!r} - {ex.reason}")
            print(f"   Fix: {ex.fix}")
        if len(arr) > max_examples:
            print(f"... and {len(arr) - max_examples} more issue(s) for this rule")
        print("")


# =============================================================================
# RULE CHECKS
# =============================================================================

def check_rule_title_year_range(df: pd.DataFrame, issues: List[Issue]):
    """
    Rule 1️⃣: Title must include exactly one year range formatted with en-dash (–)
    and must not contain a hyphen year range or duplicates.
    """
    for idx, row in df.iterrows():
        if not is_enriched_row(row):
            continue

        title = safe_str(row.get("title", ""))

        # Duplicate year range pair like "2000-2002 2000–2002"
        if DUPLICATE_YEAR_PAIR_RE.search(title):
            issues.append(Issue(
                rule="Rule 1️⃣: TITLE FIELD (CRITICAL)",
                row_index=idx,
                column="title",
                value=title[:200],
                reason="Duplicate year ranges detected (two ranges back-to-back).",
                fix="Remove duplicates; keep only one canonical YYYY–YYYY with en-dash (–)."
            ))
            continue

        # Hyphen-based year range is forbidden
        if YEAR_RANGE_HYPHEN_RE.search(title):
            issues.append(Issue(
                rule="Rule 1️⃣: TITLE FIELD (CRITICAL)",
                row_index=idx,
                column="title",
                value=title[:200],
                reason="Year range uses hyphen (-) instead of en-dash (–).",
                fix="Replace '-' with en-dash (–) ONLY inside the year range (YYYY–YYYY)."
            ))

        # If there is a year range at all, ensure at least one en-dash version exists
        any_range = YEAR_RANGE_ANY_RE.findall(title)
        if any_range:
            if not YEAR_RANGE_EN_DASH_RE.search(title):
                issues.append(Issue(
                    rule="Rule 1️⃣: TITLE FIELD (CRITICAL)",
                    row_index=idx,
                    column="title",
                    value=title[:200],
                    reason="Year range present but not in canonical en-dash format (YYYY–YYYY).",
                    fix="Ensure the year range is exactly YYYY–YYYY using en-dash (–)."
                ))


def check_rule_title_no_double_keyword(df: pd.DataFrame, issues: List[Issue]):
    """
    Rule 2️⃣: Title should not repeat "Motorcycle Fairings Kit" consecutively.
    """
    for idx, row in df.iterrows():
        if not is_enriched_row(row):
            continue

        title = safe_str(row.get("title", ""))
        if DUPLICATE_MFK_RE.search(title):
            issues.append(Issue(
                rule="Rule 2️⃣: TITLE KEYWORD QUALITY",
                row_index=idx,
                column="title",
                value=title[:200],
                reason='Duplicate "Motorcycle Fairings Kit" appears consecutively.',
                fix='Keep "Motorcycle Fairings Kit" only once at the beginning of the title.'
            ))


def check_rule_encoding_mojibake(df: pd.DataFrame, issues: List[Issue]):
    """
    Rule 3️⃣: Encoding / Character sanity
    Detect mojibake/broken characters in important fields.
    """
    columns = ["title", "normalized_title", "product_type", "custom_label_0"]
    for idx, row in df.iterrows():
        if not is_enriched_row(row):
            continue
        for col in columns:
            val = safe_str(row.get(col, ""))
            bad = find_mojibake(val)
            if bad:
                issues.append(Issue(
                    rule="Rule 3️⃣: ENCODING / CHARACTER SANITY",
                    row_index=idx,
                    column=col,
                    value=val[:200],
                    reason=f"Broken encoding marker found: {bad}",
                    fix="Export CSV with UTF-8 BOM (utf-8-sig) and normalize dashes to proper en-dash (–)."
                ))


def check_rule_google_product_category(df: pd.DataFrame, issues: List[Issue], strict: bool):
    """
    Rule 4️⃣: google_product_category must exist and (optionally strict) match expected value.
    """
    if "google_product_category" not in df.columns:
        issues.append(Issue(
            rule="Rule 4️⃣: GOOGLE PRODUCT CATEGORY",
            row_index=-1,
            column="google_product_category",
            value="(missing column)",
            reason="google_product_category column missing.",
            fix="Add google_product_category column and set to the expected hierarchy."
        ))
        return

    if strict:
        for idx, row in df.iterrows():
            if not is_enriched_row(row):
                continue
            v = safe_str(row.get("google_product_category", ""))
            if v.strip() != GOOGLE_PRODUCT_CATEGORY_EXPECTED:
                issues.append(Issue(
                    rule="Rule 4️⃣: GOOGLE PRODUCT CATEGORY",
                    row_index=idx,
                    column="google_product_category",
                    value=v[:200],
                    reason="google_product_category does not match expected hierarchy.",
                    fix=f"Set google_product_category to: {GOOGLE_PRODUCT_CATEGORY_EXPECTED}"
                ))


def check_rule_product_type(df: pd.DataFrame, issues: List[Issue]):
    """
    Rule 5️⃣: product_type must match:
    Vehicles & Parts ... Motorcycle Fairings > Brand > Model > YYYY–YYYY
    """
    if "product_type" not in df.columns:
        issues.append(Issue(
            rule="Rule 5️⃣: GOOGLE PRODUCT TYPE",
            row_index=-1,
            column="product_type",
            value="(missing column)",
            reason="product_type column missing.",
            fix="Add product_type column and build hierarchy string using Brand/Model/YearRange."
        ))
        return

    for idx, row in df.iterrows():
        if not is_enriched_row(row):
            continue
        pt = safe_str(row.get("product_type", "")).strip()
        if not pt:
            issues.append(Issue(
                rule="Rule 5️⃣: GOOGLE PRODUCT TYPE",
                row_index=idx,
                column="product_type",
                value=pt,
                reason="product_type is empty for an enriched row.",
                fix="Set product_type = PREFIX + ' > ' + brand + ' > ' + model + ' > ' + custom_label_0"
            ))
            continue
        if not PRODUCT_TYPE_RE.match(pt):
            issues.append(Issue(
                rule="Rule 5️⃣: GOOGLE PRODUCT TYPE",
                row_index=idx,
                column="product_type",
                value=pt[:200],
                reason="product_type does not match expected hierarchy format.",
                fix=f"Ensure: {PRODUCT_TYPE_PREFIX_EXPECTED} > {{Brand}} > {{Model}} > {{YYYY–YYYY}}"
            ))


def check_rule_custom_labels(df: pd.DataFrame, issues: List[Issue]):
    """
    Rule 6️⃣: Custom labels sanity:
    - custom_label_0 must be YYYY–YYYY (en-dash)
    - custom_label_1 brand non-empty
    - custom_label_2 model non-empty
    - custom_label_3 fixed
    """
    required_cols = ["custom_label_0", "custom_label_1", "custom_label_2", "custom_label_3"]
    for c in required_cols:
        if c not in df.columns:
            issues.append(Issue(
                rule="Rule 6️⃣: CUSTOM LABELS",
                row_index=-1,
                column=c,
                value="(missing column)",
                reason=f"{c} column missing.",
                fix=f"Add {c} to feed output."
            ))
            return

    for idx, row in df.iterrows():
        if not is_enriched_row(row):
            continue

        cl0 = safe_str(row.get("custom_label_0", "")).strip()
        cl1 = safe_str(row.get("custom_label_1", "")).strip()
        cl2 = safe_str(row.get("custom_label_2", "")).strip()
        cl3 = safe_str(row.get("custom_label_3", "")).strip()

        if not YEAR_RANGE_EN_DASH_RE.fullmatch(cl0):
            issues.append(Issue(
                rule="Rule 6️⃣: CUSTOM LABELS",
                row_index=idx,
                column="custom_label_0",
                value=cl0,
                reason="custom_label_0 must be exactly YYYY–YYYY using en-dash (–).",
                fix="Set custom_label_0 = f'{year_start}–{year_end}' (en-dash)."
            ))

        if not cl1:
            issues.append(Issue(
                rule="Rule 6️⃣: CUSTOM LABELS",
                row_index=idx,
                column="custom_label_1",
                value=cl1,
                reason="custom_label_1 (brand) is empty.",
                fix="Set custom_label_1 to detected brand."
            ))

        if not cl2:
            issues.append(Issue(
                rule="Rule 6️⃣: CUSTOM LABELS",
                row_index=idx,
                column="custom_label_2",
                value=cl2,
                reason="custom_label_2 (model) is empty.",
                fix="Set custom_label_2 to detected model."
            ))

        if cl3 != CUSTOM_LABEL_3_EXPECTED:
            issues.append(Issue(
                rule="Rule 6️⃣: CUSTOM LABELS",
                row_index=idx,
                column="custom_label_3",
                value=cl3,
                reason="custom_label_3 must be the fixed product type string.",
                fix=f"Set custom_label_3 = {CUSTOM_LABEL_3_EXPECTED!r}"
            ))


# =============================================================================
# MAIN
# =============================================================================

def run_sqa(master_csv: str, strict_category: bool, max_examples: int) -> int:
    report_header()

    try:
        # Read with robust defaults (utf-8-sig handles BOM nicely)
        df = pd.read_csv(master_csv, dtype=str, encoding="utf-8-sig")
    except Exception as e:
        print(f"❌ ERROR: Failed to read master CSV: {e}")
        return 2

    # Ensure consistent indexing in report
    df = df.fillna("")

    issues: List[Issue] = []

    # Run checks
    check_rule_title_year_range(df, issues)
    check_rule_title_no_double_keyword(df, issues)
    check_rule_encoding_mojibake(df, issues)
    check_rule_google_product_category(df, issues, strict=strict_category)
    check_rule_product_type(df, issues)
    check_rule_custom_labels(df, issues)

    grouped = group_issues(issues)
    print_issues(grouped, max_examples=max_examples)
    print_summary(issues)

    # Exit code: 0 pass, 1 fail
    return 0 if not issues else 1


def main():
    parser = argparse.ArgumentParser(description="SQA Test for fairings_merchant_enriched_master.csv")
    parser.add_argument("--master", required=True, help="Path to fairings_merchant_enriched_master.csv")
    parser.add_argument("--strict-category", action="store_true", help="Strictly enforce google_product_category exact value")
    parser.add_argument("--max-examples", type=int, default=5, help="Max examples printed per rule group")
    args = parser.parse_args()

    code = run_sqa(args.master, strict_category=args.strict_category, max_examples=args.max_examples)
    sys.exit(code)


if __name__ == "__main__":
    main()
