#!/usr/bin/env python3
"""
detect_breakouts.py

Implements the specification you provided for Detect Breakout (When head_and_shoulders = 'TRUE').

Input CSV must contain columns:
 DateTime,Open,High,Low,Close,Volume,head_and_shoulders,inverted_head_and_shoulders

Output CSV will contain the original columns plus:
 Setup,AsianHigh,AsianLow,Difference,High10Candle

Usage:
 python detect_breakouts.py --input data.csv --output out.csv
"""
import argparse
import sys
from datetime import datetime, time, timedelta

try:
    import pandas as pd
except Exception:
    print("This script requires pandas. Install with: pip install pandas")
    raise

# tqdm is required per your instruction
try:
    from tqdm import tqdm
except Exception:
    print("This script requires tqdm for progress feedback. Install with: pip install tqdm")
    raise


def to_bool_val(v):
    """Convert common CSV boolean-like values to Python bool."""
    if pd.isna(v):
        return False
    s = str(v).strip().lower()
    return s in ("1", "true", "t", "yes", "y", "on")


def process_file(input_path: str, output_path: str):
    # Read CSV
    df = pd.read_csv(input_path)

    # Ensure DateTime column exists and parsed
    if "DateTime" not in df.columns:
        raise KeyError("Input CSV missing required column: DateTime")
    df["DateTime"] = pd.to_datetime(df["DateTime"], errors="coerce", infer_datetime_format=True)
    # Drop rows where DateTime could not be parsed
    df = df.dropna(subset=["DateTime"])


    # Required OHLC columns
    for col in ("Open", "High", "Low", "Close"):
        if col not in df.columns:
            raise KeyError(f"Input CSV missing required column: {col}")

    # Normalize head_and_shoulders flags
    if "head_and_shoulders" in df.columns:
        df["_hs_flag"] = df["head_and_shoulders"].apply(to_bool_val)
    else:
        df["_hs_flag"] = False

    # We'll create the required output columns and initialize
    df["Setup"] = "None"           # values: MFormation1, MFormation2, or None
    df["AsianHigh"] = pd.NA
    df["AsianLow"] = pd.NA
    df["Difference"] = pd.NA
    df["High10Candle"] = pd.NA

    # Sort by DateTime to guarantee chronological order
    df = df.sort_values("DateTime").reset_index(drop=True)

    # Build an index lookup to ease forward scanning
    # We'll iterate over the rows where head_and_shoulders is True
    hs_indices = df.index[df["_hs_flag"]].tolist()

    # Use tqdm to show progress across the head_and_shoulders instances
    for hs_idx in tqdm(hs_indices, desc="Processing head_and_shoulders rows"):
        hs_row = df.loc[hs_idx]
        hs_dt = hs_row["DateTime"]
        # Determine the calendar date for the Asian session (use the same date as the head_and_shoulders row)
        day = hs_dt.date()

        # Define Asian session window for that date: 00:00 to 10:15 inclusive
        asian_start = datetime.combine(day, time(0, 0))
        asian_end = datetime.combine(day, time(10, 15))

        # Filter rows for that same date in the Asian window
        mask_asian = (df["DateTime"] >= asian_start) & (df["DateTime"] <= asian_end)
        asian_rows = df.loc[mask_asian]

        if asian_rows.empty:
            # No Asian session rows for that date; record nothing and move to next head_and_shoulders
            continue

        # Compute AsianHigh and AsianLow
        # Ensure High/Low are numeric
        asian_high = pd.to_numeric(asian_rows["High"], errors="coerce").max()
        asian_low = pd.to_numeric(asian_rows["Low"], errors="coerce").min()

        if pd.isna(asian_high) or pd.isna(asian_low):
            # Bad data; skip
            continue

        asian_diff = asian_high - asian_low

        # Record AsianHigh/AsianLow/Difference on the head_and_shoulders row (current row)
        df.at[hs_idx, "AsianHigh"] = asian_high
        df.at[hs_idx, "AsianLow"] = asian_low
        df.at[hs_idx, "Difference"] = asian_diff

        # Now scan for breakouts that happen AFTER 10:15 on that same date
        # We'll consider rows with DateTime > asian_end and same date
        mask_after = (df["DateTime"] > asian_end) & (df["DateTime"].dt.date == day)
        after_rows = df.loc[mask_after].copy()

        if after_rows.empty:
            # No candles after 10:15 for that date: restart on next head_and_shoulders
            continue

        breakout_found = False

        # Iterate chronologically through after_rows
        for idx, row in after_rows.iterrows():
            # High Breakout
            try:
                row_high = float(row["High"])
                row_low = float(row["Low"])
            except Exception:
                # If conversion fails, skip this row
                continue

            # High breakout condition
            if row_high >= asian_high:
                # This candle is High10Candle; record Setup MFormation1 on this current row
                df.at[idx, "Setup"] = "MFormation1"
                df.at[idx, "High10Candle"] = row_high + 0.00010
                # The Difference/AisanHigh/AisanLow were recorded on the head_and_shoulders row per spec.
                breakout_found = True
                break  # stop scanning after first valid breakout for this head_and_shoulders

            # Low breakout condition
            if row_low <= asian_low:
                # Record MFormation2 on the current (low-breakout) row
                df.at[idx, "Setup"] = "MFormation2"
                # From that point forward (including this row), find first candle where Close >= Open
                # Build forward slice from current idx to end-of-day (same date)
                forward_mask = (df["DateTime"] >= row["DateTime"]) & (df["DateTime"].dt.date == day)
                forward_rows = df.loc[forward_mask]

                confirmation_found = False
                for f_idx, f_row in forward_rows.iterrows():
                    try:
                        f_close = float(f_row["Close"])
                        f_open = float(f_row["Open"])
                    except Exception:
                        continue
                    if f_close >= f_open:
                        # This candle becomes High10Candle — record on that candle row
                        try:
                            f_high = float(f_row["High"])
                        except Exception:
                            f_high = None
                        if f_high is not None:
                            df.at[f_idx, "High10Candle"] = f_high + 0.00010
                        confirmation_found = True
                        break

                # If no confirmation found before day ends, then consider this head_and_shoulders as failed -> restart next head_and_shoulders
                # But we have already marked the Low-breakout row with Setup per spec.
                breakout_found = confirmation_found
                # Whether confirmed or not, we stop scanning further for this head_and_shoulders (per spec: restart on next head_and_shoulders).
                break

        # if no breakout_found we simply continue to next head_and_shoulders (spec says restart next head_and_shoulders)

    # Done processing all head_and_shoulders occurrences

    # Write output CSV
    df.to_csv(output_path, index=False)

    # Terminal summary:
    # Total setups = rows where Setup == MFormation1 or MFormation2
    total_mformation1 = int((df["Setup"] == "MFormation1").sum())
    total_mformation2 = int((df["Setup"] == "MFormation2").sum())
    total_setups = total_mformation1 + total_mformation2

    # Difference stats: consider recorded Difference values (non-null)
    diffs = pd.to_numeric(df["Difference"], errors="coerce").dropna()
    if not diffs.empty:
        highest_diff = float(diffs.max())
        lowest_diff = float(diffs.min())
        avg_diff = float(diffs.mean())
    else:
        highest_diff = None
        lowest_diff = None
        avg_diff = None

    # Print results to terminal as required
    print("\n=== Breakout Detection Summary ===")
    print(f"Total Setups found: {total_setups}")
    print(f" - MFormation1 (High breakouts): {total_mformation1}")
    print(f" - MFormation2 (Low breakouts): {total_mformation2}")
    if highest_diff is not None:
        print(f"Difference (AsianHigh - AsianLow) stats (from head_and_shoulders rows):")
        print(f" - Highest Difference: {highest_diff}")
        print(f" - Lowest  Difference: {lowest_diff}")
        print(f" - Average Difference: {avg_diff}")
    else:
        print("No Difference values were recorded (no head_and_shoulders with valid Asian sessions).")


def main():
    parser = argparse.ArgumentParser(description="Detect breakouts per specification (head_and_shoulders -> Asian session -> breakouts).")
    parser.add_argument("--input", "-i", required=True, help="Input CSV file path")
    parser.add_argument("--output", "-o", required=True, help="Output CSV file path (will be overwritten)")
    args = parser.parse_args()

    process_file(args.input, args.output)


if __name__ == "__main__":
    main()
