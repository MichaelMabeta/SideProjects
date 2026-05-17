"""
process_gbpusd_trades.py

Reads 'gbpusd_final_reordered.csv' which must contain at least the columns:
DateTime, Open, High, Low, Close, Volume, head_and_shoulders, inverted_head_and_shoulders,
_hs_flag, _ihs_flag, AsianHigh, AsianLow, Difference, Setup, Setup_time,
High10Candle, Low10Candle, Real_High10Candle, Real_High10Candle_time,
Real_Low10Candle, Real_Low10Candle_time

Produces 'gbpusd_trades_output.csv' with new columns:
Trade, Scenario_Setup, Results

Implements the specification provided by the user.
"""
import pandas as pd
import numpy as np
from tqdm import tqdm
from datetime import time, timedelta

# ---- Config ----
INPUT_CSV = "gbpusd_final_reordered.csv"
OUTPUT_CSV = "gbpusd_trades_output.csv"

# ---- Helpers ----
def to_dt(x):
    """Robust parse to datetime, return NaT on failure"""
    try:
        return pd.to_datetime(x)
    except Exception:
        return pd.NaT

def find_row_by_datetime(df, dt_val):
    """Return index of first row where DateTime == dt_val (exact match). If not found return None."""
    if pd.isna(dt_val):
        return None
    matches = df.index[df['DateTime'] == dt_val]
    return int(matches[0]) if len(matches) > 0 else None

def find_row_by_date_and_time(df, date_val, target_time):
    """Return index for given date (date part) and time (datetime.time). Exact match on time."""
    mask = (df['DateTime'].dt.date == date_val.date()) & (df['DateTime'].dt.time == target_time)
    matches = df.index[mask]
    return int(matches[0]) if len(matches) > 0 else None

# ---- Load data ----
print("Loading our data")
df = pd.read_csv(INPUT_CSV, dtype=str)  # read as strings to avoid surprises, we'll convert needed cols
# Parse DateTime
df['DateTime'] = pd.to_datetime(df['DateTime'], errors='coerce')

# Ensure numeric for price columns (convert errors to NaN)
for col in ['Open', 'High', 'Low', 'Close',
            'Real_High10Candle', 'Real_Low10Candle',
            'High10Candle', 'Low10Candle']:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')

# Parse Real_*_time columns to datetime if present
for time_col in ['Real_High10Candle_time', 'Real_Low10Candle_time', 'Setup_time']:
    if time_col in df.columns:
        df[time_col] = pd.to_datetime(df[time_col], errors='coerce')

# Add output columns
for newcol in ['Trade', 'Scenario_Setup', 'Results']:
    if newcol not in df.columns:
        df[newcol] = ""

# We'll keep track of pending setups as dicts:
# { 'type': 'SELL' / 'BUY', 'origin_date': date (Timestamp), 'origin_10_15_idx': int,
#   'entry': float, 'sl': float, 'tp': float, 'expire_dt': Timestamp, 'resolved': False, 'cancelled': False }
pending_setups = []

# Utility to record result on the origin 10:15 row
def record_origin(origin_idx, trade=None, scenario=None, result=None):
    if trade is not None:
        df.at[origin_idx, 'Trade'] = trade
    if scenario is not None:
        df.at[origin_idx, 'Scenario_Setup'] = scenario
    if result is not None:
        df.at[origin_idx, 'Results'] = result

# Function to cancel a pending setup (mark Results = 'Cancelled' on origin row)
def cancel_pending(p):
    if not p['resolved'] and not p.get('cancelled', False):
        idx = p['origin_10_15_idx']
        # As spec: cancel the pending setup
        df.at[idx, 'Results'] = 'Cancelled'
        df.at[idx, 'Trade'] = ""  # remove the pending trade
        df.at[idx, 'Scenario_Setup'] = ""
        p['cancelled'] = True

# Iterate rows with tqdm
tqdm.pandas(desc="Processing rows")
n = len(df)

# Precompute a mapping from DateTime to index for exact lookups
dt_to_idx = {row_dt: idx for idx, row_dt in zip(df.index, df['DateTime'])}

# Main loop: iterate over rows sequentially to allow detection of future events
for idx in tqdm(df.index, desc="Main loop", leave=False):
    row = df.loc[idx]

    # Resolve any pending setups whose expire time has passed (no explicit action except marking unresolved)
    now_dt = row['DateTime']
    if pd.isna(now_dt):
        continue

    # Clean up pending_setups list occasionally
    # We'll keep them until resolved or cancelled or expired (past expire_dt)
    for p in pending_setups:
        if (not p['resolved']) and (not p.get('cancelled', False)):
            if now_dt > p['expire_dt']:
                # If expired without resolution, mark as 'NoFill' (or leave blank?) Spec didn't say
                # We'll mark Results = 'NoFill' per conservative interpretation.
                df.at[p['origin_10_15_idx'], 'Results'] = 'NoFill'
                p['resolved'] = True

    # First, check the special-case skip: if both head_and_shoulders and inverted_head_and_shoulders == 'TRUE', skip row
    hs_val = str(row.get('head_and_shoulders', '')).strip().upper()
    ihs_val = str(row.get('inverted_head_and_shoulders', '')).strip().upper()
    if hs_val == 'TRUE' and ihs_val == 'TRUE':
        continue  # skip this row

    # ---------- Handle Head & Shoulders (SELL family) ----------
    if hs_val == 'TRUE' and ihs_val != 'TRUE':
        # Get Real_High10Candle and Real_High10Candle_time
        real_high = row.get('Real_High10Candle', np.nan)
        real_high_time = row.get('Real_High10Candle_time', pd.NaT)

        if pd.isna(real_high) or pd.isna(real_high_time):
            # can't proceed if we don't have the real candle or its time
            continue

        # Find the row whose DateTime corresponds to Real_High10Candle_time
        real_idx = find_row_by_datetime(df, real_high_time)
        if real_idx is None:
            # If exact match not found, skip
            continue

        # Move to the 6th row from that row (skip next 5 rows, take the 6th)
        sixth_idx = real_idx + 6
        if sixth_idx >= n:
            continue  # not enough future candles

        # compute levels
        EntryLevel = real_high - 0.00078
        SL = real_high + 0.00045
        TP = real_high - 0.00965

        # determine where to record the trade info: row with same day and time == 10:15 and same day as the original HEAD row
        # specification: "right on the row where time (Of the same day) == 10:15 (Same row where we have recorded head_and_shoulders as ‘TRUE’)"
        origin_date = row['DateTime']  # the row where head_and_shoulders == 'TRUE'
        origin_idx = find_row_by_date_and_time(df, origin_date, time(10,15))
        if origin_idx is None:
            # if not found, do nothing per spec
            continue

        # Evaluate the 6th candle
        sixth_row = df.loc[sixth_idx]
        sixth_open = sixth_row['Open']
        sixth_high = sixth_row['High']

        # Scenario 1:
        if (sixth_open <= real_high) and (sixth_high <= real_high) and (sixth_open >= EntryLevel) and (sixth_high >= EntryLevel):
            record_origin(origin_idx, trade='SELL', scenario='Scenario1', result='')
            # mark resolved immediately (no pending scan)
            pending_setups.append({
                'type':'SELL','origin_date': origin_date.date(),
                'origin_10_15_idx': origin_idx,
                'entry': EntryLevel, 'sl': SL, 'tp': TP,
                'expire_dt': (sixth_row['DateTime'].normalize() + pd.Timedelta(days=1) + pd.Timedelta(hours=23, minutes=59, seconds=59)) if not pd.isna(sixth_row['DateTime']) else origin_date + pd.Timedelta(days=1),
                'resolved': True,
                'cancelled': False
            })
            continue

        # Scenario 2:
        if ((sixth_open >= EntryLevel) and (sixth_high > SL)) or ((sixth_open < EntryLevel) and (sixth_high > SL)):
            record_origin(origin_idx, trade='SELL', scenario='Scenario2', result='LOSS')
            pending_setups.append({
                'type':'SELL','origin_date': origin_date.date(),
                'origin_10_15_idx': origin_idx,
                'entry': EntryLevel, 'sl': SL, 'tp': TP,
                'expire_dt': (sixth_row['DateTime'].normalize() + pd.Timedelta(days=1) + pd.Timedelta(hours=23, minutes=59, seconds=59)) if not pd.isna(sixth_row['DateTime']) else origin_date + pd.Timedelta(days=1),
                'resolved': True,
                'cancelled': False
            })
            continue    

        # Scenario 3:
        if (sixth_open < EntryLevel) and (sixth_high >= EntryLevel):
            record_origin(origin_idx, trade='SELL', scenario='Scenario3', result='')
            pending_setups.append({
                'type':'SELL','origin_date': origin_date.date(),
                'origin_10_15_idx': origin_idx,
                'entry': EntryLevel, 'sl': SL, 'tp': TP,
                'expire_dt': (sixth_row['DateTime'].normalize() + pd.Timedelta(days=1) + pd.Timedelta(hours=23, minutes=59, seconds=59)) if not pd.isna(sixth_row['DateTime']) else origin_date + pd.Timedelta(days=1),
                'resolved': True,
                'cancelled': False
            })
            continue

        # Fixed Scenario 4 for SELL (Head & Shoulders)
        if (sixth_open < EntryLevel) and (sixth_high < EntryLevel):
            # Start scanning forward from sixth_idx until 23:59 following day (inclusive)
            start_scan_idx = sixth_idx
            origin_day = sixth_row['DateTime'].normalize()
            end_scan_dt = origin_day + pd.Timedelta(days=1) + pd.Timedelta(hours=23, minutes=59, seconds=59)
            
            found = False
            found_idx = None
            found_row = None
            
            # Scan for a candle that meets the condition: High >= EntryLevel AND High <= SL
            for scan_idx in range(start_scan_idx, n):
                scan_row = df.loc[scan_idx]
                dt_scan = scan_row['DateTime']
                if pd.isna(dt_scan):
                    continue
                if dt_scan > end_scan_dt:
                    break
                
                # Check the correct condition: High >= EntryLevel AND High <= SL
                if scan_row['High'] >= EntryLevel and scan_row['High'] <= SL:
                    found = True
                    found_idx = scan_idx
                    found_row = scan_row
                    break
                
                # Also check for immediate loss condition: High >= EntryLevel AND High > SL
                if scan_row['High'] >= EntryLevel and scan_row['High'] > SL:
                    # This triggers immediate loss
                    record_origin(origin_idx, trade='SELL', scenario='Scenario2', result='LOSS')
                    pending_setups.append({
                        'type':'SELL','origin_date': origin_date.date(),
                        'origin_10_15_idx': origin_idx,
                        'entry': EntryLevel, 'sl': SL, 'tp': TP,
                        'expire_dt': end_scan_dt,
                        'resolved': True,
                        'cancelled': False
                    })
                    found = True  # Set to true to avoid double processing
                    break
            
            # Only record Scenario4 if we found a valid candle (High >= EntryLevel AND High <= SL)
            if found and found_row is not None and found_row['High'] <= SL:
                record_origin(origin_idx, trade='SELL', scenario='Scenario4', result='')
                p = {
                    'type':'SELL','origin_date': origin_date.date(),
                    'origin_10_15_idx': origin_idx,
                    'entry': EntryLevel, 'sl': SL, 'tp': TP,
                    'expire_dt': end_scan_dt,
                    'resolved': True,  # Mark as resolved since we found the trigger candle
                    'cancelled': False
                }
                pending_setups.append(p)
            elif not found:
                # No valid candle found in the scanning window - don't record anything yet
                # Create a pending setup that will be resolved later or expire
                record_origin(origin_idx, trade='SELL', scenario='Scenario4_Pending', result='')
                p = {
                    'type':'SELL','origin_date': origin_date.date(),
                    'origin_10_15_idx': origin_idx,
                    'entry': EntryLevel, 'sl': SL, 'tp': TP,
                    'expire_dt': end_scan_dt,
                    'resolved': False,
                    'cancelled': False
                }
                pending_setups.append(p)
            
            continue

    # ---------- Handle Inverted Head & Shoulders (BUY family) ----------
    if ihs_val == 'TRUE' and hs_val != 'TRUE':
        # Get Real_Low10Candle and Real_Low10Candle_time
        real_low = row.get('Real_Low10Candle', np.nan)
        real_low_time = row.get('Real_Low10Candle_time', pd.NaT)

        if pd.isna(real_low) or pd.isna(real_low_time):
            continue

        # Find the row whose DateTime corresponds to Real_Low10Candle_time
        real_idx = find_row_by_datetime(df, real_low_time)
        if real_idx is None:
            continue

        sixth_idx = real_idx + 6
        if sixth_idx >= n:
            continue

        # compute levels for BUY
        EntryLevel = real_low + 0.00078
        SL = real_low - 0.00045
        TP = real_low + 0.00965

        # origin row for record: row where inverted_head_and_shoulders == TRUE, but recorded at same-day 10:15 row
        origin_date = row['DateTime']
        origin_idx = find_row_by_date_and_time(df, origin_date, time(10,15))
        if origin_idx is None:
            continue

        sixth_row = df.loc[sixth_idx]
        sixth_open = sixth_row['Open']
        sixth_low = sixth_row['Low']

        # Scenario 1:
        if (sixth_open >= real_low) and (sixth_low >= real_low) and (sixth_open <= EntryLevel) and (sixth_low <= EntryLevel):
            record_origin(origin_idx, trade='BUY', scenario='Scenario1', result='')
            pending_setups.append({
                'type':'BUY','origin_date': origin_date.date(),
                'origin_10_15_idx': origin_idx,
                'entry': EntryLevel, 'sl': SL, 'tp': TP,
                'expire_dt': (sixth_row['DateTime'].normalize() + pd.Timedelta(days=1) + pd.Timedelta(hours=23, minutes=59, seconds=59)) if not pd.isna(sixth_row['DateTime']) else origin_date + pd.Timedelta(days=1),
                'resolved': True,
                'cancelled': False
            })
            continue

        # Scenario 2:
        if ((sixth_open <= EntryLevel) and (sixth_low < SL)) or ((sixth_open > EntryLevel) and (sixth_low < SL)):
            record_origin(origin_idx, trade='BUY', scenario='Scenario2', result='LOSS')
            pending_setups.append({
                'type':'BUY','origin_date': origin_date.date(),
                'origin_10_15_idx': origin_idx,
                'entry': EntryLevel, 'sl': SL, 'tp': TP,
                'expire_dt': (sixth_row['DateTime'].normalize() + pd.Timedelta(days=1) + pd.Timedelta(hours=23, minutes=59, seconds=59)) if not pd.isna(sixth_row['DateTime']) else origin_date + pd.Timedelta(days=1),
                'resolved': True,
                'cancelled': False
            })
            continue

        # Scenario 3:
        if (sixth_open > EntryLevel) and (sixth_low <= EntryLevel):
            # spec says: "→ Record SELL under ‘Trade’ column ... record Scenario3" (this seems like a typo in spec).
            # For inverted_head_and_shoulders, Scenario3 likely should be a SELL? The spec contains what looks like an inconsistency.
            # We'll follow the spec literally: record SELL & Scenario3 on the origin 10:15 row (but it's questionable).
            record_origin(origin_idx, trade='SELL', scenario='Scenario3', result='')
            pending_setups.append({
                'type':'BUY','origin_date': origin_date.date(),
                'origin_10_15_idx': origin_idx,
                'entry': EntryLevel, 'sl': SL, 'tp': TP,
                'expire_dt': (sixth_row['DateTime'].normalize() + pd.Timedelta(days=1) + pd.Timedelta(hours=23, minutes=59, seconds=59)) if not pd.isna(sixth_row['DateTime']) else origin_date + pd.Timedelta(days=1),
                'resolved': True,
                'cancelled': False
            })
            continue

        # Fixed Scenario 4 for BUY (Inverted Head & Shoulders)
        if (sixth_open > EntryLevel) and (sixth_low > EntryLevel):
            start_scan_idx = sixth_idx
            origin_day = sixth_row['DateTime'].normalize()
            end_scan_dt = origin_day + pd.Timedelta(days=1) + pd.Timedelta(hours=23, minutes=59, seconds=59)
            
            found = False
            found_idx = None
            found_row = None
            
            # Scan for a candle that meets the condition: Low <= EntryLevel AND Low >= SL
            for scan_idx in range(start_scan_idx, n):
                scan_row = df.loc[scan_idx]
                dt_scan = scan_row['DateTime']
                if pd.isna(dt_scan):
                    continue
                if dt_scan > end_scan_dt:
                    break
                
                # Check the correct condition: Low <= EntryLevel AND Low >= SL
                if scan_row['Low'] <= EntryLevel and scan_row['Low'] >= SL:
                    found = True
                    found_idx = scan_idx
                    found_row = scan_row
                    break
                
                # Also check for immediate loss condition: Low <= EntryLevel AND Low < SL
                if scan_row['Low'] <= EntryLevel and scan_row['Low'] < SL:
                    # This triggers immediate loss
                    record_origin(origin_idx, trade='BUY', scenario='Scenario2', result='Lose')
                    pending_setups.append({
                        'type':'BUY','origin_date': origin_date.date(),
                        'origin_10_15_idx': origin_idx,
                        'entry': EntryLevel, 'sl': SL, 'tp': TP,
                        'expire_dt': end_scan_dt,
                        'resolved': True,
                        'cancelled': False
                    })
                    found = True  # Set to true to avoid double processing
                    break
            
                # Only record Scenario4 if we found a valid candle (Low <= EntryLevel AND Low >= SL)
                if found and found_row is not None and found_row['Low'] >= SL:
                    record_origin(origin_idx, trade='BUY', scenario='Scenario4', result='')
                    p = {
                        'type':'BUY','origin_date': origin_date.date(),
                        'origin_10_15_idx': origin_idx,
                        'entry': EntryLevel, 'sl': SL, 'tp': TP,
                        'expire_dt': end_scan_dt,
                        'resolved': True,  # Mark as resolved since we found the trigger candle
                        'cancelled': False
                    }
                    pending_setups.append(p)
                elif not found:
                    # No valid candle found in the scanning window - don't record anything yet
                    # Create a pending setup that will be resolved later or expire
                    record_origin(origin_idx, trade='BUY', scenario='Scenario4_Pending', result='')
                    p = {
                        'type':'BUY','origin_date': origin_date.date(),
                        'origin_10_15_idx': origin_idx,
                        'entry': EntryLevel, 'sl': SL, 'tp': TP,
                        'expire_dt': end_scan_dt,
                        'resolved': False,
                        'cancelled': False
                    }
                    pending_setups.append(p)
                
                continue

    # ---------- Process current candle effects on pending setups ----------
    # For each unresolved pending setup, check if the current candle resolves it (SL or TP or entry triggers), or if special cancellation condition applies
    # Also implement special condition: If on following day there is opposite pattern TRUE and a BUY/SELL setup is generated while still waiting -> cancel pending
    # We'll check for pending setups that originated on the previous day when encountering an opposite pattern generation.
    # For simplicity, when an opposite pattern is processed above we already added/cancelled as needed.
    # Here we will update pending setups by scanning current candle:
    for p in pending_setups:
        if p['resolved'] or p.get('cancelled', False):
            continue
        # Only consider if the current row is within p's scanning window
        if row['DateTime'] < df.loc[p['origin_10_15_idx'], 'DateTime']:
            # current before origin -> skip
            continue
        if row['DateTime'] > p['expire_dt']:
            # expiration handled elsewhere; skip
            continue

        # For SELL pending: check if current High crosses entry zone or SL
        if p['type'] == 'SELL':
            # If this candle's High >= entry:
            if row['High'] >= p['entry']:
                # If High > sl -> immediate lose
                if row['High'] > p['sl']:
                    df.at[p['origin_10_15_idx'], 'Results'] = 'Lose'
                    df.at[p['origin_10_15_idx'], 'Scenario_Setup'] = 'Scenario2'
                    p['resolved'] = True
                else:
                    # High between Entry and SL -> success as scenario4
                    df.at[p['origin_10_15_idx'], 'Results'] = ''
                    df.at[p['origin_10_15_idx'], 'Scenario_Setup'] = 'Scenario4'
                    p['resolved'] = True
        elif p['type'] == 'BUY':
            # For BUY pending: check if current Low <= entry:
            if row['Low'] <= p['entry']:
                if row['Low'] < p['sl']:
                    # lose
                    df.at[p['origin_10_15_idx'], 'Results'] = 'Lose'
                    df.at[p['origin_10_15_idx'], 'Scenario_Setup'] = 'Scenario2'
                    p['resolved'] = True
                else:
                    # success as scenario4
                    df.at[p['origin_10_15_idx'], 'Results'] = ''
                    df.at[p['origin_10_15_idx'], 'Scenario_Setup'] = 'Scenario4'
                    p['resolved'] = True

    # ---------- Special cancellation rule ----------
    # If current row has inverted_head_and_shoulders TRUE and there is a pending SELL that originated the previous day and is unresolved -> cancel it
    # Similarly, if current row has head_and_shoulders TRUE and there is a pending BUY from previous day -> cancel it
    # We interpret "on the following day" to mean origin_date + 1 day == current row's date
    if ihs_val == 'TRUE':
        # cancel pending SELLs from the previous day that are unresolved
        for p in pending_setups:
            if p['type'] == 'SELL' and (not p['resolved']) and (not p.get('cancelled', False)):
                try:
                    origin_date = p['origin_date']
                    if (row['DateTime'].date() == (origin_date + pd.Timedelta(days=1)).date()):
                        # cancel pending SELL
                        cancel_pending(p)
                except Exception:
                    continue
    if hs_val == 'TRUE':
        # cancel pending BUYs from previous day
        for p in pending_setups:
            if p['type'] == 'BUY' and (not p['resolved']) and (not p.get('cancelled', False)):
                try:
                    origin_date = p['origin_date']
                    if (row['DateTime'].date() == (origin_date + pd.Timedelta(days=1)).date()):
                        cancel_pending(p)
                except Exception:
                    continue

# After loop, finalize any remaining unresolved pendings by marking NoFill if expired
for p in pending_setups:
    if (not p['resolved']) and (not p.get('cancelled', False)):
        # if expiry passed, mark NoFill; else still NoFill per end of data
        df.at[p['origin_10_15_idx'], 'Results'] = df.at[p['origin_10_15_idx'], 'Results'] or 'NoFill'
        p['resolved'] = True

# Save output
df.to_csv(OUTPUT_CSV, index=False)
print(f"Done. Output written to {OUTPUT_CSV}")
