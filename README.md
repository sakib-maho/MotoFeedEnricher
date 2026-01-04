# MotoFeedEnricher

A Python data pipeline (v6.2) that enriches Google Merchant Center feeds for motorcycle fairings by normalizing product data, extracting brand/model/year information, and matching against a Sports Fairings master list.

## Overview

This tool processes raw merchant feed data and enriches it with:
- **Normalized brand and model names** (e.g., "Honda CBR600RR")
- **Year ranges** extracted from product titles (with en-dash formatting)
- **Color and style information** parsed from titles
- **Fitment fields** formatted for Google Merchant Center
- **Normalized product titles** following Google's guidelines (v6.2: "Motorcycle Fairings Kit" appears only once)
- **Google product category** (broad category) and **product type hierarchy** (specific path) fields
- **Custom labels** for campaign targeting
- **UTF-8 BOM encoding** to prevent character encoding issues in Excel

## Repository Structure

```
MotoFeedEnricher/
├── data/                                    # INPUT FOLDER - Place your CSV files here
│   ├── merchant_feed.csv                    # Google Merchant feed (must contain 'title' column)
│   └── sports_fairings_master.csv           # Sports Fairings master list (brand/model/year data)
│
├── output/                                  # OUTPUT FOLDER - Generated files appear here
│   ├── fairings_merchant_enriched_master.csv  # Main enriched feed (all matched products)
│   ├── fairings_unmatched.csv               # Unmatched products with error reasons
│   ├── sample_enriched_10_rows.csv          # Sample file with 10 enriched products (for testing/review)
│   ├── sample_unmatched_10_rows.csv         # Sample file with 10 unmatched products (for testing/review)
│   └── per_model_year/                      # Per-brand/model/year breakdown CSVs (optional)
│       └── [Brand]_[Model]_[YearRange].csv
│
├── fairings_pipeline.py                     # Main pipeline script
├── run.sh                                   # Helper script to run the pipeline
├── check_output_update.sh                   # Verification script to check if outputs are updated
├── test.sh                                  # Test runner script
├── requirements.txt                         # Python dependencies
├── tests/                                   # Test files
│   └── test.py
└── README.md                                # This file
```

## Input Files

### `data/merchant_feed.csv`
Your Google Merchant Center product feed. **Required columns:**
- `title` (required) - Product title to parse
- `description` (optional) - Product description
- `id`, `item_id`, `itemid`, `g:id`, `sku`, or `mpn` (one required) - Product identifier

**Example:**
```csv
id,title,description
12345,"Honda CBR600RR 2013-2017 Red Fairings Kit","Complete fairing set for Honda CBR600RR"
```

### `data/sports_fairings_master.csv`
Master list of motorcycle brands, models, and year ranges. **Format:**
- First column: Brand/Model names (can include brand headers like "HONDA / HONDA MOTORCYCLES")
- Second column: Year ranges (e.g., "2013-2017" or "2013")

**Example:**
```csv
HONDA,Years
CBR600RR,2013-2017
CBR1000RR,2008-2016
SUZUKI,Years
GSX-R600,2006-2010
```

## Output Files

### `output/fairings_merchant_enriched_master.csv`
The main enriched feed containing all successfully matched products. **New columns added:**
- `title` - **Updated with normalized_title** (where enrichment succeeded) - Google-compliant format
- `normalized_brand` - Standardized brand name
- `normalized_model` - Standardized model name
- `google_product_category` - Google product category (broad): `"Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motorcycle Fairings"`
- `year_start` / `year_end` - Extracted year range
- `fitment_years_list` - Comma-separated years (e.g., "2013, 2014, 2015, 2016, 2017")
- `fitment_exact_years` - Formatted fitment text for Google Merchant
- `color_list` - Extracted colors (e.g., "Red, Blue")
- `normalized_title` - Google-compliant product title (format: `"Motorcycle Fairings Kit – {Brand} {Model} {YearRange} | {Colors/Style} Fairings | #{SKU}"`)
- `product_type` - Product type hierarchy (specific): `"Vehicles & Parts > Vehicle Parts & Accessories > Motor Vehicle Parts > Motorcycle Fairings > {Brand} > {Model} > {YearRange}"`
  
  **Note:** 
  - `google_product_category` is the broad category (same for all products)
  - `product_type` is the specific hierarchy path (Brand > Model > YearRange)
  - YearRange uses en-dash (–) format from `custom_label_0`
- `description_updated` - Description with fitment information appended
- `custom_label_0` - Year range with en-dash (e.g., "2013–2017")
- `custom_label_1` - Brand name
- `custom_label_2` - Model name
- `custom_label_3` - "Motorcycle Fairings Kit"

**Title Format (v6.2):**
- The `title` column is automatically updated with `normalized_title` for successfully enriched products
- Format: `"Motorcycle Fairings Kit – {Brand} {Model} {YearRange} | {Colors/Style} Fairings | #{SKU}"`
- "Motorcycle Fairings Kit" appears **only once** at the beginning
- Year range uses en-dash (–) and appears exactly once
- Prevents duplicate year ranges and spam in titles

### `output/fairings_unmatched.csv`
Products that couldn't be matched or parsed. **Columns:**
- `id` - Product identifier
- `title` - Original title
- `parsed_brand` - Detected brand (if any)
- `parsed_model` - Detected model (if any)
- `year_start` / `year_end` - Extracted years (if any)
- `color_list` - Extracted colors (if any)
- `parse_error_reason` - Error reason:
  - `non_fairing_accessory` - Item is an accessory, not a fairing kit
  - `brand_not_found` - Brand could not be identified
  - `multiple_brands_found` - Multiple brands detected (ambiguous)
  - `model_not_found_in_master` - Model not in master list
  - `ambiguous_model` - Multiple models match
  - `color_not_found` - No color information found
  - `year_range_not_found` - Year range could not be determined

**Note (v6.2):** Products that are successfully enriched will **not** appear in the unmatched file, even if they were initially logged. This ensures clean separation between enriched and unmatched products.

### `output/per_model_year/`
Optional directory containing separate CSV files for each brand/model/year combination. Useful for campaign targeting. Format: `[Brand]_[Model]_[YearRange].csv`

### Sample Files
The pipeline also generates sample CSV files for quick review:
- `output/sample_enriched_10_rows.csv` - 10 sample enriched products with all fields
- `output/sample_unmatched_10_rows.csv` - 10 sample unmatched products with error reasons

These files are regenerated on each pipeline run and can be used for testing or quick verification.

## Installation

### Prerequisites
- Python 3.7 or higher
- pip (Python package manager)

### Setup

1. **Clone or download this repository**

2. **Place your input files in the `data/` folder:**
   ```bash
   # Copy your merchant feed
   cp your_merchant_feed.csv data/merchant_feed.csv
   
   # Copy your sports fairings master list
   cp your_master_list.csv data/sports_fairings_master.csv
   ```

3. **Run the pipeline:**
   ```bash
   # Option 1: Use the helper script (recommended)
   ./run.sh
   
   # Option 2: Run manually
   python3 fairings_pipeline.py \
     --merchant data/merchant_feed.csv \
     --sports data/sports_fairings_master.csv \
     --output-dir output
   ```

The helper script (`run.sh`) will automatically:
- Create a Python virtual environment (`env/`) if it doesn't exist
- Install required dependencies from `requirements.txt`
- Run the pipeline with default paths:
  - Input: `data/merchant_feed.csv` and `data/sports_fairings_master.csv`
  - Output: `output/` directory

## Usage

### Basic Usage

```bash
# Run the pipeline
./run.sh

# Verify outputs are updated (optional)
./check_output_update.sh
```

The `check_output_update.sh` script will:
- Show file timestamps and sizes before running
- Run the pipeline
- Show file timestamps and sizes after running
- Confirm whether outputs were updated

### Custom Input/Output Paths

You can override default paths using environment variables:

```bash
MERCHANT_CSV=/path/to/your/feed.csv \
SPORTS_CSV=/path/to/master.csv \
OUTPUT_DIR=/path/to/output \
./run.sh
```

### Command Line Options

```bash
python3 fairings_pipeline.py \
  --merchant <path_to_merchant_feed.csv> \
  --sports <path_to_sports_fairings_master.csv> \
  --output-dir <output_directory> \
  [--no-per-model-year]  # Skip per-model/year CSV generation
```

**Arguments:**
- `--merchant` (required) - Path to merchant feed CSV
- `--sports` (required) - Path to Sports Fairings master CSV
- `--output-dir` (required) - Directory for output files
- `--no-per-model-year` (optional) - Skip generating per-model/year breakdowns

### Examples

```bash
# Run with default paths
./run.sh

# Run with custom paths
MERCHANT_CSV=./my_feed.csv SPORTS_CSV=./my_master.csv ./run.sh

# Skip per-model/year files
python3 fairings_pipeline.py \
  --merchant data/merchant_feed.csv \
  --sports data/sports_fairings_master.csv \
  --output-dir output \
  --no-per-model-year
```

## How It Works

1. **Load Master List**: Reads the Sports Fairings master CSV and builds a lookup table of brands, models, and year ranges.

2. **Dynamic Model Learning**: Scans the merchant feed to discover additional models not in the master list. **v6.2 improvements:**
   - Prevents year ranges (e.g., "2000-2002") from being learned as models
   - Rejects numeric-only tokens to reduce noise
   - Requires tokens to contain letters or be in a whitelist (e.g., "Ninja", "Fireblade")

3. **Product Parsing**: For each product in the merchant feed:
   - Extracts brand name (e.g., "Honda", "Suzuki")
   - Extracts model name (e.g., "CBR600RR", "GSX-R600")
   - Extracts year range from title (e.g., "2013-2017")
   - Extracts colors and styles (e.g., "Red", "Carbon")
   - Matches against master list

4. **Enrichment**: Adds normalized fields, fitment information, Google Merchant-compliant titles, product categories, and product type hierarchies.
   - **Title normalization**: Updates the `title` column with `normalized_title` (where enrichment succeeded)
   - **Title format**: "Motorcycle Fairings Kit" appears only once, year range uses en-dash (–)
   - **Encoding**: Outputs use UTF-8 BOM (utf-8-sig) to prevent character encoding issues in Excel

5. **Output Generation**: Creates enriched feed and unmatched log files with all enriched data.

## Features

- **Intelligent Brand Detection**: Handles brand aliases and fuzzy matching
- **Year Range Parsing**: Supports various formats (2013-2017, 13-17, standalone years) with en-dash output
- **Color Extraction**: Identifies colors from product titles (dynamic extraction + known color lists)
- **Dynamic Model Learning**: Automatically discovers new models from merchant feed (v6.2: improved filtering to prevent year ranges from being learned as models)
- **Google Merchant Compliance**: Generates titles and fields following Google's guidelines
  - **Title Format (v6.2)**: "Motorcycle Fairings Kit" appears only once, prevents duplicate year ranges
  - **Title Column Update**: The `title` column is automatically updated with normalized titles for enriched products
- **Product Type Hierarchy**: Creates hierarchical product type paths (Brand > Model > Year Range)
- **Product Category**: Sets Google product category (broad) for all products
- **UTF-8 BOM Encoding**: Outputs use utf-8-sig encoding to prevent character encoding issues (mojibake) when opened in Excel
- **Clean Unmatched Log**: Products that are successfully enriched are automatically removed from the unmatched file
- **Error Logging**: Detailed unmatched records with error reasons

## Testing

Run the test suite:

```bash
./test.sh
```

## Version History

### v6.2 (Current)
- **Title Format Fix**: "Motorcycle Fairings Kit" appears only once in normalized titles
- **Title Column Update**: The `title` column is automatically updated with `normalized_title` for enriched products
- **Year Range Format**: Uses en-dash (–) consistently, prevents duplicate year ranges in titles
- **Dynamic Model Learning**: Improved filtering to prevent year ranges (e.g., "2000-2002") from being learned as models
- **UTF-8 BOM Encoding**: All output CSVs use utf-8-sig encoding to prevent character encoding issues in Excel
- **Unmatched Log Cleaning**: Products that are successfully enriched are automatically removed from the unmatched file
- **Product Type Hierarchy**: Specific hierarchy path format (Brand > Model > Year Range)
- **Google Product Category**: Broad category field for all products

## Dependencies

- `pandas` - Data manipulation and CSV processing
- `matplotlib` - (for potential future visualizations)

**Note:** Dependencies are automatically installed when using `./run.sh`. To install manually:
```bash
pip install -r requirements.txt
```

## Troubleshooting

### Common Issues

**"Merchant feed must have a 'title' column"**
- Ensure your merchant feed CSV has a column named `title` (case-sensitive)
- The title column is required for parsing brand, model, and year information

**"Sports Fairings CSV must have at least one column"**
- Check that your master CSV file is not empty and has at least one column
- Verify the file format matches the expected structure (brand/model in first column, years in second)

**Many products in `fairings_unmatched.csv`**
- Verify your master list includes the brands/models in your merchant feed
- Check that product titles contain brand, model, and year information
- Review `parse_error_reason` column to identify specific issues:
  - `brand_not_found`: Add brand to master list or check title formatting
  - `model_not_found_in_master`: Model may need to be added to master CSV
  - `color_not_found`: Product title may be missing color information
  - `year_range_not_found`: Year information may be missing or in unexpected format

**No output files generated**
- Check that the output directory is writable
- Verify input files exist and are readable
- Ensure you have write permissions in the output directory

**Virtual environment issues**
- If `./run.sh` fails, try creating the virtual environment manually:
  ```bash
  python3 -m venv env
  source env/bin/activate
  pip install -r requirements.txt
  ```

## License

[Add your license information here]

## Support

[Add support/contact information here]
