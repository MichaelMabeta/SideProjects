import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# Load your CSV file (adjust the path if needed)
file_path = r"C:\Users\Matseli\Desktop\Projects\Trading\GBPUSDM15.csv"
df = pd.read_csv(file_path, delimiter="\t", usecols=range(6))

print("Columns in CSV:", df.columns)

# Inspect first few 'Time' values to understand format
print("Sample 'Time' values:", df['Time'].head())


df['Time'] = pd.to_datetime(df['Time'], errors='coerce') # This line converts the Time column from a string to a proper date/time format.

# Check how many failed to convert
num_invalid_times = df['Time'].isna().sum()  # Count how many bad time values
print(f"Number of invalid 'Time' entries after conversion: {num_invalid_times}")
if num_invalid_times > 0:
    print("Here are some invalid 'Time' entries:")
    print(df.loc[df['Time'].isna(), 'Time'])   
# Drop rows where Time conversion failed (optional but recommended for plotting)
df = df.dropna(subset=['Time'])  # If we have at least 1 bad time value, remove it or drop it

# Calculate True Range components
df['high_low'] = df['High'] - df['Low']
df['high_close_prev'] = np.abs(df['High'] - df['Close'].shift(1))
df['low_close_prev'] = np.abs(df['Low'] - df['Close'].shift(1))
df['true_range'] = df[['high_low', 'high_close_prev', 'low_close_prev']].max(axis=1)

# Calculate ATRs for different periods
df['ATR_7'] = df['true_range'].rolling(window=7).mean()
df['ATR_14'] = df['true_range'].rolling(window=14).mean()
df['ATR_21'] = df['true_range'].rolling(window=21).mean()
df['ATR_15'] = df['true_range'].rolling(window=15).mean()


# Select the last 200 rows for plotting (make sure there are at least 200 rows)
atr_plot_data = df[['Time', 'ATR_7', 'ATR_14', 'ATR_21', 'ATR_15']].tail(200).set_index('Time')

# Plot the ATR comparison
plt.figure(figsize=(14, 6))
plt.plot(atr_plot_data.index, atr_plot_data['ATR_7'], label='ATR(7)', color='orange')
plt.plot(atr_plot_data.index, atr_plot_data['ATR_14'], label='ATR(14)', color='blue')
plt.plot(atr_plot_data.index, atr_plot_data['ATR_15'], label='ATR(21)', color='green')
plt.title('ATR Comparison (GBPUSD, 15-Min Chart)')
plt.xlabel('Time')
plt.ylabel('ATR Value')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()
