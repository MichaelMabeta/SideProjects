import pandas as pd
import numpy as np
from datetime import datetime
from tqdm import tqdm

def process_trades(input_file, output_file):
    print("Loading data...")
    df = pd.read_csv(input_file)
    
    # Convert DateTime to datetime object
    df['DateTime'] = pd.to_datetime(df['DateTime'])
    
    # Add Results_time column if it doesn't exist
    if 'Results_time' not in df.columns:
        df['Results_time'] = None
    
    # Pre-process data for faster lookups
    print("Preprocessing data for optimization...")
    
    # Create datetime index mapping for O(1) lookups
    datetime_to_idx = {dt: idx for idx, dt in enumerate(df['DateTime'])}
    
    # Pre-filter target rows (10:15 with patterns) for faster lookup
    target_mask_sell = (
        (df['DateTime'].dt.hour == 10) & 
        (df['DateTime'].dt.minute == 15) & 
        (df['head_and_shoulders'].fillna(False) == True)
    )
    target_mask_buy = (
        (df['DateTime'].dt.hour == 10) & 
        (df['DateTime'].dt.minute == 15) & 
        (df['inverted_head_and_shoulders'].fillna(False) == True)
    )
    
    # Create date-based lookup for target rows
    target_rows_sell = {}
    target_rows_buy = {}
    
    for idx in df[target_mask_sell].index:
        date = df.iloc[idx]['DateTime'].date()
        target_rows_sell[date] = idx
    
    for idx in df[target_mask_buy].index:
        date = df.iloc[idx]['DateTime'].date()
        target_rows_buy[date] = idx
    
    # Find all trade signals upfront
    trade_signals = df[df['Trade'].notna()].copy()
    trade_signals['Trade'] = trade_signals['Trade'].str.strip().str.upper()
    
    print(f"Found {len(trade_signals)} trade signals to process...")
    
    # Process trades
    current_trade = None
    results_data = []  # Store results to batch update later
    
    print("Processing trades...")
    for i in tqdm(range(len(df)), desc="Processing trades"):
        row = df.iloc[i]
        
        # Check if current row has a trade signal
        if i in trade_signals.index and current_trade is None:  # Only start new trade if not already tracking
            trade_type = trade_signals.loc[i, 'Trade']
            
            if trade_type == 'SELL':
                real_high = row['Real_High10Candle']
                real_high_time = pd.to_datetime(row['Real_High10Candle_time'])
                
                if pd.notna(real_high) and pd.notna(real_high_time):
                    sl = real_high + 0.00045
                    tp = real_high - 0.00965
                    
                    # Use hash lookup instead of linear search
                    start_idx = datetime_to_idx.get(real_high_time)
                    
                    if start_idx is not None:
                        current_trade = {
                            'type': 'SELL',
                            'sl': sl,
                            'tp': tp,
                            'start_idx': start_idx,
                            'original_row_idx': i,
                            'original_date': row['DateTime'].date()
                        }
            
            elif trade_type == 'BUY':
                real_low = row['Real_Low10Candle']
                real_low_time = pd.to_datetime(row['Real_Low10Candle_time'])
                
                if pd.notna(real_low) and pd.notna(real_low_time):
                    sl = real_low - 0.00045
                    tp = real_low + 0.00965
                    
                    # Use hash lookup instead of linear search
                    start_idx = datetime_to_idx.get(real_low_time)
                    
                    if start_idx is not None:
                        current_trade = {
                            'type': 'BUY',
                            'sl': sl,
                            'tp': tp,
                            'start_idx': start_idx,
                            'original_row_idx': i,
                            'original_date': row['DateTime'].date()
                        }
        
        # Check for trade resolution if we're tracking a trade
        if current_trade is not None and i >= current_trade['start_idx']:
            trade_resolved = False
            result = None
            result_time = None
            
            if current_trade['type'] == 'SELL':
                # Vectorized condition checking
                if pd.notna(row['High']) and row['High'] > current_trade['sl']:
                    result = 'LOSS'
                    result_time = row['DateTime']
                    trade_resolved = True
                elif pd.notna(row['Low']) and row['Low'] <= current_trade['tp']:
                    result = 'WIN'
                    result_time = row['DateTime']
                    trade_resolved = True
                    
            elif current_trade['type'] == 'BUY':
                if pd.notna(row['Low']) and row['Low'] < current_trade['sl']:
                    result = 'LOSS'
                    result_time = row['DateTime']
                    trade_resolved = True
                elif pd.notna(row['High']) and row['High'] >= current_trade['tp']:
                    result = 'WIN'
                    result_time = row['DateTime']
                    trade_resolved = True
            
            # If trade is resolved, find target row using pre-built lookup
            if trade_resolved:
                target_row_idx = None
                original_date = current_trade['original_date']
                
                # Try exact date first, then adjacent dates
                search_dates = [original_date]
                from datetime import timedelta
                search_dates.extend([
                    original_date - timedelta(days=1),
                    original_date + timedelta(days=1)
                ])
                
                if current_trade['type'] == 'SELL':
                    for date in search_dates:
                        if date in target_rows_sell:
                            target_row_idx = target_rows_sell[date]
                            break
                
                elif current_trade['type'] == 'BUY':
                    for date in search_dates:
                        if date in target_rows_buy:
                            target_row_idx = target_rows_buy[date]
                            break
                
                # Store result for batch update
                if target_row_idx is not None:
                    results_data.append({
                        'idx': target_row_idx,
                        'result': result,
                        'result_time': result_time
                    })
                
                # Clear current trade
                current_trade = None
    
    # Batch update results (much faster than individual updates)
    print("Updating results...")
    if results_data:
        results_df = pd.DataFrame(results_data)
        for _, result_row in results_df.iterrows():
            idx = result_row['idx']
            df.iloc[idx, df.columns.get_loc('Results')] = result_row['result']
            df.iloc[idx, df.columns.get_loc('Results_time')] = result_row['result_time']
    
    # Save the results
    print(f"Saving results to {output_file}...")
    df.to_csv(output_file, index=False)
    print("Processing complete!")
    
    # Print summary
    results_count = df['Results'].value_counts()
    print(f"\nSummary of results:")
    for result, count in results_count.items():
        print(f"{result}: {count}")

if __name__ == "__main__":
    input_file = "gbpusd_trades_output.csv"
    output_file = "gbpusd_trades_with_results.csv"
    
    process_trades(input_file, output_file)