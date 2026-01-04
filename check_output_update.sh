#!/bin/bash
# Script to verify if pipeline outputs are updated on each run

OUTPUT_DIR="output"
MASTER_FILE="$OUTPUT_DIR/fairings_merchant_enriched_master.csv"
UNMATCHED_FILE="$OUTPUT_DIR/fairings_unmatched.csv"

echo "=========================================="
echo "Checking Output File Updates"
echo "=========================================="
echo ""

# Get timestamps before run
if [ -f "$MASTER_FILE" ]; then
    MASTER_BEFORE=$(stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" "$MASTER_FILE" 2>/dev/null || stat -c "%y" "$MASTER_FILE" 2>/dev/null | cut -d'.' -f1)
    MASTER_SIZE_BEFORE=$(stat -f "%z" "$MASTER_FILE" 2>/dev/null || stat -c "%s" "$MASTER_FILE" 2>/dev/null)
else
    MASTER_BEFORE="File does not exist"
    MASTER_SIZE_BEFORE=0
fi

if [ -f "$UNMATCHED_FILE" ]; then
    UNMATCHED_BEFORE=$(stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" "$UNMATCHED_FILE" 2>/dev/null || stat -c "%y" "$UNMATCHED_FILE" 2>/dev/null | cut -d'.' -f1)
    UNMATCHED_SIZE_BEFORE=$(stat -f "%z" "$UNMATCHED_FILE" 2>/dev/null || stat -c "%s" "$UNMATCHED_FILE" 2>/dev/null)
else
    UNMATCHED_BEFORE="File does not exist"
    UNMATCHED_SIZE_BEFORE=0
fi

echo "BEFORE RUN:"
echo "  Master CSV:      $MASTER_BEFORE (size: $MASTER_SIZE_BEFORE bytes)"
echo "  Unmatched CSV:   $UNMATCHED_BEFORE (size: $UNMATCHED_SIZE_BEFORE bytes)"
echo ""

# Run the pipeline
echo "Running pipeline..."
./run.sh

echo ""
echo "AFTER RUN:"

# Get timestamps after run
if [ -f "$MASTER_FILE" ]; then
    MASTER_AFTER=$(stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" "$MASTER_FILE" 2>/dev/null || stat -c "%y" "$MASTER_FILE" 2>/dev/null | cut -d'.' -f1)
    MASTER_SIZE_AFTER=$(stat -f "%z" "$MASTER_FILE" 2>/dev/null || stat -c "%s" "$MASTER_FILE" 2>/dev/null)
else
    MASTER_AFTER="File does not exist"
    MASTER_SIZE_AFTER=0
fi

if [ -f "$UNMATCHED_FILE" ]; then
    UNMATCHED_AFTER=$(stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" "$UNMATCHED_FILE" 2>/dev/null || stat -c "%y" "$UNMATCHED_FILE" 2>/dev/null | cut -d'.' -f1)
    UNMATCHED_SIZE_AFTER=$(stat -f "%z" "$UNMATCHED_FILE" 2>/dev/null || stat -c "%s" "$UNMATCHED_FILE" 2>/dev/null)
else
    UNMATCHED_AFTER="File does not exist"
    UNMATCHED_SIZE_AFTER=0
fi

echo "  Master CSV:      $MASTER_AFTER (size: $MASTER_SIZE_AFTER bytes)"
echo "  Unmatched CSV:   $UNMATCHED_AFTER (size: $UNMATCHED_SIZE_AFTER bytes)"
echo ""

# Compare
echo "=========================================="
echo "UPDATE STATUS:"
echo "=========================================="

if [ "$MASTER_BEFORE" != "$MASTER_AFTER" ] || [ "$MASTER_SIZE_BEFORE" != "$MASTER_SIZE_AFTER" ]; then
    echo "✅ Master CSV: UPDATED"
    if [ "$MASTER_SIZE_BEFORE" != "$MASTER_SIZE_AFTER" ]; then
        SIZE_DIFF=$((MASTER_SIZE_AFTER - MASTER_SIZE_BEFORE))
        echo "   Size change: $SIZE_DIFF bytes"
    fi
else
    echo "❌ Master CSV: NOT UPDATED (same timestamp/size)"
fi

if [ "$UNMATCHED_BEFORE" != "$UNMATCHED_AFTER" ] || [ "$UNMATCHED_SIZE_BEFORE" != "$UNMATCHED_SIZE_AFTER" ]; then
    echo "✅ Unmatched CSV: UPDATED"
    if [ "$UNMATCHED_SIZE_BEFORE" != "$UNMATCHED_SIZE_AFTER" ]; then
        SIZE_DIFF=$((UNMATCHED_SIZE_AFTER - UNMATCHED_SIZE_BEFORE))
        echo "   Size change: $SIZE_DIFF bytes"
    fi
else
    echo "❌ Unmatched CSV: NOT UPDATED (same timestamp/size)"
fi

echo ""


