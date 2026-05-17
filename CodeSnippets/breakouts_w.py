#!/usr/bin/env python3
"""
detect_inverted_breakouts.py

Implements the specification for Detect Breakout (When inverted_head_and_shoulders = 'TRUE').

Input CSV must contain columns:
 DateTime,Open,High,Low,Close,Volume,head_and_shoulders,inverted_head_and_shoulders,Setup,AsianHigh,AsianLow,Difference,High10Candle

Output CSV will contain the original columns plus:
 Low10Candle

Usage:
 python detect_inverted_breakouts.py --input data.csv --output out.csv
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

    # Normalize inverted_head_and_shoulders flags
    if "inverted_head_and_shoulders" in df.columns:
        df["_ihs_flag"] = df["inverted_head_and_shoulders"].apply(to_bool_val)
    else:
        df["_ihs_flag"] = False

    # Initialize Low10Candle column
    df["Low10Candle"] = pd.NA

    # Sort by DateTime to guarantee chronological order
    df = df.sort_values("DateTime").reset_index(drop=True)

    # Build an index lookup to ease forward scanning
    ihs_indices = df.index[df["_ihs_flag"]].tolist()

    # Use tqdm to show progress across the inverted_head_and_shoulders instances
    for ihs_idx in tqdm(ihs_indices, desc="Processing inverted_head_and_shoulders rows"):
        ihs_row = df.loc[ihs_idx]
        ihs_dt = ihs_row["DateTime"]
        day = ihs_dt.date()

        # Define Asian session window: 00:00 to 10:15 inclusive
        asian_start = datetime.combine(day, time(0, 0))
        asian_end = datetime.combine(day, time(10, 15))

        # Filter rows for Asian session
        mask_asian = (df["DateTime"] >= asian_start) & (df["DateTime"] <= asian_end)
        asian_rows = df.loc[mask_asian]

        if asian_rows.empty:
            continue

        # Compute AsianHigh and AsianLow (numeric)
        asian_high = pd.to_numeric(asian_rows["High"], errors="coerce").max()
        asian_low = pd.to_numeric(asian_rows["Low"], errors="coerce").min()

        if pd.isna(asian_high) or pd.isna(asian_low):
            continue

        asian_diff = asian_high - asian_low

        # Record Asian session values on the current inverted_head_and_shoulders row
        df.at[ihs_idx, "AsianHigh"] = asian_high
        df.at[ihs_idx, "AsianLow"] = asian_low
        df.at[ihs_idx, "Difference"] = asian_diff

        # Scan for breakouts after 10:15
        mask_after = (df["DateTime"] > asian_end) & (df["DateTime"].dt.date == day)
        after_rows = df.loc[mask_after].copy()

        if after_rows.empty:
            continue

        breakout_found = False

        for idx, row in after_rows.iterrows():
            try:
                row_high = float(row["High"])
                row_low = float(row["Low"])
            except Exception:
                continue

            # Low Breakout → WFormation1
            if row_low <= asian_low:
                df.at[idx, "Setup"] = "WFormation1"
                df.at[idx, "Low10Candle"] = row_low - 0.00010
                breakout_found = True
                break

            # High Breakout → WFormation2
            if row_high >= asian_high:
                df.at[idx, "Setup"] = "WFormation2"
                # Find first candle where Close <= Open
                forward_mask = (df["DateTime"] >= row["DateTime"]) & (df["DateTime"].dt.date == day)
                forward_rows = df.loc[forward_mask]

                confirmation_found = False
                for f_idx, f_row in forward_rows.iterrows():
                    try:
                        f_close = float(f_row["Close"])
                        f_open = float(f_row["Open"])
                        f_low = float(f_row["Low"])
                    except Exception:
                        continue
                    if f_close <= f_open:
                        df.at[f_idx, "Low10Candle"] = f_low - 0.00010
                        confirmation_found = True
                        break

                breakout_found = confirmation_found
                break  # Stop scanning after first valid breakout

    # Write output CSV
    df.to_csv(output_path, index=False)

    # Terminal summary
    total_wformation1 = int((df["Setup"] == "WFormation1").sum())
    total_wformation2 = int((df["Setup"] == "WFormation2").sum())
    total_setups = total_wformation1 + total_wformation2

    diffs = pd.to_numeric(df["Difference"], errors="coerce").dropna()
    if not diffs.empty:
        highest_diff = float(diffs.max())
        lowest_diff = float(diffs.min())
        avg_diff = float(diffs.mean())
    else:
        highest_diff = None
        lowest_diff = None
        avg_diff = None

    print("\n=== Inverted Breakout Detection Summary ===")
    print(f"Total Setups found: {total_setups}")
    print(f" - WFormation1 (Low breakouts): {total_wformation1}")
    print(f" - WFormation2 (High breakouts): {total_wformation2}")
    if highest_diff is not None:
        print(f"Difference (AsianHigh - AsianLow) stats (from inverted_head_and_shoulders rows):")
        print(f" - Highest Difference: {highest_diff}")
        print(f" - Lowest  Difference: {lowest_diff}")
        print(f" - Average Difference: {avg_diff}")
    else:
        print("No Difference values were recorded (no inverted_head_and_shoulders with valid Asian sessions).")


def main():
    parser = argparse.ArgumentParser(description="Detect breakouts for inverted_head_and_shoulders -> Asian session -> breakouts.")
    parser.add_argument("--input", "-i", required=True, help="Input CSV file path (output from detect_breakouts.py)")
    parser.add_argument("--output", "-o", required=True, help="Output CSV file path (will be overwritten)")
    args = parser.parse_args()

    process_file(args.input, args.output)


if __name__ == "__main__":
    main()
