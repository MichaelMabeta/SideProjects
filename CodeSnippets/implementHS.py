import pandas as pd
from tqdm import tqdm
from datetime import time

def implement_strategy(df):
    # Initialize new columns
    df['Setup'] = None
    df['Results'] = None
    df['IsSecondTrade'] = None
    df['High10'] = None
    df['EntryLevel'] = None
    df['TakeProfit'] = None
    df['StopLoss'] = None
    
    # Constants
    HIGH10_OFFSET = 0.00010
    ENTRY_LEVEL_OFFSET = 0.00065
    TAKE_PROFIT_OFFSET = 0.00930
    STOP_LOSS_OFFSET = 0.00058
    
    # Asian session time range
    ASIAN_START = time(0, 0)
    ASIAN_END = time(10, 15)
    
    current_day = None
    losses_today = 0
    active_setup = False
    high10_candle_index = None
    high10_value = None
    high_breakout = False
    low_breakout = False
    
    # Convert DateTime to datetime if it's not already
    df['DateTime'] = pd.to_datetime(df['DateTime'])
    
    # Iterate through the dataframe with progress bar
    for i in tqdm(range(len(df)), desc="Processing data"):
        row = df.iloc[i]
        date = row['DateTime'].date()
        time_of_day = row['DateTime'].time()
        
        # Reset daily counters if it's a new day
        if date != current_day:
            current_day = date
            losses_today = 0
            active_setup = False
            high10_candle_index = None
            asian_high = None
            asian_low = None
            asian_data_calculated = False
        
        # Step 1: Detect Breakout (After Pattern Day 3, Post 10:15)
        if not active_setup and time_of_day > time(10, 15):
            # Calculate Asian session high/low if not done yet
            if not asian_data_calculated:
                asian_session = df[(df['DateTime'].dt.date == date) & 
                                  (df['DateTime'].dt.time >= ASIAN_START) & 
                                  (df['DateTime'].dt.time <= ASIAN_END)]
                if not asian_session.empty:
                    asian_high = asian_session['High'].max()
                    asian_low = asian_session['Low'].min()
                    asian_data_calculated = True
            
            # Check for pattern
            if row['head_and_shoulders']:
                # Check for high breakout
                if row['High'] >= asian_high:
                    high10_candle_index = i
                    high10_value = row['High'] + HIGH10_OFFSET
                    df.at[high10_candle_index, 'High10'] = high10_value
                    active_setup = True
                    high_breakout = True
                    low_breakout = False
                    continue
                
                # Check for low breakout
                elif row['Low'] <= asian_low:
                    # Search forward for first candle with Close >= Open
                    for j in range(i+1, len(df)):
                        next_row = df.iloc[j]
                        if next_row['DateTime'].date() != date:  # Day ended
                            break
                        if next_row['Close'] >= next_row['Open']:
                            high10_candle_index = j
                            high10_value = next_row['High'] + HIGH10_OFFSET
                            df.at[high10_candle_index, 'High10'] = high10_value
                            active_setup = True
                            high_breakout = False
                            low_breakout = True
                            break
                    continue
        
        # Step 2: Already handled in Step 1
        
        # Step 3: Evaluate 5 Candles After High10Candle
        if active_setup and high10_candle_index is not None and i == high10_candle_index + 6:
            # Check if High10 > all of their Highs
            next_five = df.iloc[high10_candle_index+1 : high10_candle_index+6]
            if all(high10_value > h for h in next_five['High']):
                current_row = df.iloc[i]
                entry_level = high10_value - ENTRY_LEVEL_OFFSET
                
                if current_row['Open'] <= high10_value and current_row['High'] <= high10_value:
                    if current_row['Open'] < high10_value and current_row['Open'] > entry_level:
                        # From this 6th candle onward, look for first candle with Close <= Entry Level
                        for j in range(i, len(df)):
                            trade_row = df.iloc[j]
                            if trade_row['Close'] <= entry_level:
                                # Record setup
                                if high_breakout:
                                    df.at[j, 'Setup'] = "M-Formation1"
                                elif low_breakout:
                                    df.at[j, 'Setup'] = "M-Formation2"
                                
                                # Set TP/SL
                                df.at[j, 'EntryLevel'] = entry_level
                                df.at[j, 'TakeProfit'] = high10_value - TAKE_PROFIT_OFFSET
                                df.at[j, 'StopLoss'] = high10_value + STOP_LOSS_OFFSET
                                
                                # Set IsSecondTrade
                                if losses_today >= 1:
                                    df.at[j, 'IsSecondTrade'] = True
                                else:
                                    df.at[j, 'IsSecondTrade'] = False
                                
                                # Move to trade management
                                break
                    elif current_row['Open'] > high10_value:
                        # Discard setup
                        active_setup = False
                        high10_candle_index = None
        
        # Step 4: Trade Management (Dynamic Restart Rules)
        if 'Setup' in df.columns and pd.notna(df.at[i, 'Setup']):
            # Check for TP/SL
            if df.at[i, 'Low'] <= df.at[i, 'TakeProfit']:
                df.at[i, 'Results'] = "Win"
                active_setup = False
                high10_candle_index = None
            elif df.at[i, 'High'] > df.at[i, 'StopLoss']:
                df.at[i, 'Results'] = "Loss"
                losses_today += 1
                active_setup = False
                high10_candle_index = None
            
            # Check if we've hit max losses for the day
            if losses_today >= 2:
                active_setup = False
                high10_candle_index = None
            
            # Check for new High10
            if df.at[i, 'High'] > high10_value:
                high10_candle_index = i
                high10_value = df.at[i, 'High'] + HIGH10_OFFSET
                df.at[i, 'High10'] = high10_value
    
    return df

# Example usage:
df = pd.read_csv('gbpusd_with_patterns_final.csv')
result_df = implement_strategy(df)
result_df.to_csv('results.csv', index=False)