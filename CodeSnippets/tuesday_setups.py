import pandas as pd
from datetime import datetime
from tqdm import tqdm

# Load the data
print("⏳ Loading data...")
df = pd.read_csv('gbpusd_with_patterns_final.csv', parse_dates=['DateTime'])
df = df.sort_values('DateTime').reset_index(drop=True)

# Track the current year to detect year changes
current_year = df['DateTime'].iloc[0].year
print(f"📅 Starting year: {current_year}")

# Initialize variables
found = False
last_day = None

# Iterate through the DataFrame with a progress bar
print("🔍 Scanning for patterns on Tuesdays...")
for index, row in tqdm(df.iterrows(), total=len(df), desc="Processing rows"):
    date = row['DateTime']
    day = date.day
    weekday = date.weekday()  # Monday=0, Tuesday=1, ..., Sunday=6

    # Check if the year has changed
    if date.year != current_year:
        current_year = date.year
        print(f"\n📅 New year detected: {current_year}")

    # Check if previous row was Monday (detected by day difference)
    if last_day is not None and (day - last_day) == -3:  # Detected Monday (day decreased by 3)
        # Now check if the next row is Tuesday
        if index + 1 < len(df):
            next_row = df.iloc[index + 1]
            next_weekday = next_row['DateTime'].weekday()

            if next_weekday == 1:  # Tuesday
                # Check for patterns
                if next_row['head_and_shoulders'] or next_row['inverted_head_and_shoulders']:
                    print("\n🎯 Found a Tuesday with a pattern!")
                    print(f"📅 Date: {next_row['DateTime']}")
                    print(f"• Head & Shoulders: {next_row['head_and_shoulders']}")
                    print(f"• Inverted H&S: {next_row['inverted_head_and_shoulders']}")
                    found = True
                    break

    last_day = day  # Update last_day for the next iteration

if not found:
    print("\n❌ No Tuesday with patterns found in the dataset.")

print("\n✅ Scan completed.")