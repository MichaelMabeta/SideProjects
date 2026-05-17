import pandas as pd

column_labels = ['DateTime', 'Open', 'High', 'Low', 'Close', 'Volume', 'Extra']

df = pd.read_csv("GBPUSDM15.csv", header=None, names=column_labels)

df['DateTime'] = df['DateTime'].astype(str)

df.drop(columns='Extra', inplace=True)

df.to_csv("GBPUSDM15_.csv",  index=False)

print("Fixed column names")