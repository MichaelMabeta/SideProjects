import pandas as pd
from datetime import time, datetime
from tqdm import tqdm

# Load the pre-processed data
print("⏳ Loading data...")
df = pd.read_csv('gbpusd_with_patterns_final.csv', parse_dates=['DateTime'])
df = df.sort_values('DateTime').reset_index(drop=True)

# Extract date and day of week
df['Date'] = df['DateTime'].dt.date
df['DayOfWeek'] = df['DateTime'].dt.dayofweek  # Monday=0, Sunday=6

# Get unique dates and their day of week
daily_data = df.groupby('Date').agg({
    'High': 'max',
    'Low': 'min',
    'DayOfWeek': 'first'
}).reset_index()

# Initialize counters and found patterns
hns_count = 0
inv_hns_count = 0
max_patterns = 3

print("🔍 Scanning for Friday-Monday-Tuesday patterns...")

# Create a list to store pattern dates
found_patterns = []

# Scan through the data with a 3-day window
for i in tqdm(range(2, len(daily_data)), desc="Pattern scanning"):
    # Get the three-day window
    day_0 = daily_data.iloc[i-2]  # Friday
    day_1 = daily_data.iloc[i-1]  # Monday
    day_2 = daily_data.iloc[i]    # Tuesday
    
    # Check if we have the correct day sequence (Friday, Monday, Tuesday)
    if not (day_0['DayOfWeek'] == 4 and day_1['DayOfWeek'] == 0 and day_2['DayOfWeek'] == 1):
        continue
    
    # Head & Shoulders pattern (Bearish)
    if (day_0['High'] < day_1['High']) and (day_2['High'] < day_1['High']):
        hns_count += 1
        pattern_info = {
            'type': 'Head & Shoulders',
            'dates': {
                'left_shoulder': day_0['Date'],
                'head': day_1['Date'],
                'right_shoulder': day_2['Date']
            },
            'timestamp': datetime.combine(day_2['Date'], time(10, 15))
        }
        found_patterns.append(pattern_info)
        print(f"\n✅ Found Head & Shoulders (Bearish) pattern #{hns_count}:")
        print(f"   Left Shoulder: {day_0['Date']} (Friday)")
        print(f"   Head: {day_1['Date']} (Monday)")
        print(f"   Right Shoulder: {day_2['Date']} (Tuesday)")
    
    # Inverted Head & Shoulders pattern (Bullish)
    if (day_0['Low'] > day_1['Low']) and (day_2['Low'] > day_1['Low']):
        inv_hns_count += 1
        pattern_info = {
            'type': 'Inverted Head & Shoulders',
            'dates': {
                'left_shoulder': day_0['Date'],
                'head': day_1['Date'],
                'right_shoulder': day_2['Date']
            },
            'timestamp': datetime.combine(day_2['Date'], time(10, 15))
        }
        found_patterns.append(pattern_info)
        print(f"\n✅ Found Inverted Head & Shoulders (Bullish) pattern #{inv_hns_count}:")
        print(f"   Left Shoulder: {day_0['Date']} (Friday)")
        print(f"   Head: {day_1['Date']} (Monday)")
        print(f"   Right Shoulder: {day_2['Date']} (Tuesday)")
    
    # Stop if we've found enough patterns
    if hns_count >= max_patterns and inv_hns_count >= max_patterns:
        break

# Mark the patterns in the DataFrame
print("\n⏳ Marking patterns in DataFrame...")
df['friday_hns'] = False
df['friday_inv_hns'] = False

for pattern in found_patterns:
    if pattern['type'] == 'Head & Shoulders':
        df.loc[df['DateTime'] == pattern['timestamp'], 'friday_hns'] = True
    else:
        df.loc[df['DateTime'] == pattern['timestamp'], 'friday_inv_hns'] = True

# Save the results
output_file = 'gbpusd_friday_patterns.csv'
print(f"\n💾 Saving results to {output_file}...")
df.to_csv(output_file, index=False)

# Final report
print(f"""
🎉 Pattern Detection Complete!
Total patterns found:
- Friday-Monday-Tuesday Head & Shoulders: {hns_count}
- Friday-Monday-Tuesday Inverted Head & Shoulders: {inv_hns_count}

Pattern details saved to: {output_file}
""")