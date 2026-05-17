# next_candle_rounds.py
# Reads GBPUSDM15__.csv and writes GBPUSDM15__withRounds.csv
# Requirements: pandas, tqdm

import pandas as pd
from tqdm import tqdm
from datetime import time

INPUT_CSV = "GBPUSDM15__.csv"
OUTPUT_CSV = "GBPUSDM15__withRounds.csv"

# Session definitions (inclusive)
SESSIONS = {
    "Asian":  (time(3,0),  time(9,15)),
    "Europe": (time(9,30), time(15,15)),
    "NewYork":(time(15,30),time(21,15)),
}

def get_session(dt):
    """Return session name for a datetime, or None if outside sessions."""
    t = dt.time()
    for name, (start, end) in SESSIONS.items():
        if start <= t <= end:
            return name
    return None

def classify_candle(open_, close_):
    if close_ > open_:
        return "Up"
    if close_ < open_:
        return "Down"
    return "Neutral"

def main():
    df = pd.read_csv(INPUT_CSV)
    if "DateTime" not in df.columns:
        raise KeyError("Input CSV must contain a 'DateTime' column.")
    df['DateTime'] = pd.to_datetime(df['DateTime'])
    df = df.sort_values('DateTime').reset_index(drop=True)

    # Add helper classification columns
    df['Session'] = df['DateTime'].apply(get_session)
    df['CandleDir'] = df.apply(lambda r: classify_candle(r['Open'], r['Close']), axis=1)

    # Initialize output fields
    df['Rounds'] = pd.NA
    df['Up_Candle'] = pd.NA
    df['Down_Candle'] = pd.NA

    prev_dir = None
    streak_count = 0
    streak_start_idx = None
    streak_start_session = None
    current_session = None
    session_round_num = 0

    # Iterate with progress bar
    for idx, row in tqdm(df.iterrows(), total=len(df), desc="Processing candles"):
        sess = row['Session']
        dir_ = row['CandleDir']

        # If session changed, reset round numbering
        if sess != current_session:
            current_session = sess
            session_round_num = 0

        # Detect start of new streak
        if prev_dir is None or dir_ != prev_dir:
            # finalize previous streak if exists
            if streak_start_idx is not None:
                if prev_dir == "Up":
                    df.at[streak_start_idx, 'Up_Candle'] = streak_count
                elif prev_dir == "Down":
                    df.at[streak_start_idx, 'Down_Candle'] = streak_count

            # start new streak
            streak_count = 1
            streak_start_idx = idx
            streak_start_session = sess

            if sess is not None and dir_ in ("Up", "Down"):
                session_round_num += 1
                df.at[idx, 'Rounds'] = session_round_num
                if dir_ == "Up":
                    df.at[idx, 'Up_Candle'] = 1
                else:
                    df.at[idx, 'Down_Candle'] = 1

        else:
            streak_count += 1

        prev_dir = dir_

    # finalize last streak
    if streak_start_idx is not None:
        if prev_dir == "Up":
            df.at[streak_start_idx, 'Up_Candle'] = streak_count
        elif prev_dir == "Down":
            df.at[streak_start_idx, 'Down_Candle'] = streak_count

    df.to_csv(OUTPUT_CSV, index=False)
    print(f"\nDone! Wrote output to {OUTPUT_CSV}")

if __name__ == main:
    main()


