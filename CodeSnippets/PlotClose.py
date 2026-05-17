import pandas as pd
import matplotlib.pyplot as plt

# Load the CSV with DateTime column
df = pd.read_csv("updated_file.csv", parse_dates=['DateTime'])

# Sort by DateTime (just in case)
df.sort_values(by='DateTime', inplace=True)

# Plot Close price
plt.figure(figsize=(12, 6))
plt.plot(df['DateTime'], df['Close'], label='Close Price', color='blue')

# Add labels and title
plt.xlabel('DateTime')
plt.ylabel('Close Price')
plt.title('GBPUSD Close Price Over Time')
plt.grid(True)
plt.legend()

# Rotate x-axis labels for better readability
plt.xticks(rotation=45)

# Show the plot
plt.tight_layout()
plt.show()
