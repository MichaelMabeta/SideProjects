import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# =========================
# CONFIGURATION
# =========================

START_DATE = "2020-11-23"
RISK_FREE_RATE = 0.0
VAR_CONFIDENCE = 0.95

VALUE_MAP = {
    "4W": {"return": 0.04, "wins": 1, "losses": 1},
    "5W": {"return": 0.05, "wins": 1, "losses": 0},
    "10W": {"return": 0.10, "wins": 2, "losses": 0},
    "1L": {"return": -0.01, "wins": 0, "losses": 1},
    "2L": {"return": -0.02, "wins": 0, "losses": 2},
}

# =========================
# LOAD RESULTS FILE
# =========================

file_path = input("Enter results .txt file path: ")
starting_balance = float(input("Enter starting account balance: "))

df = pd.read_csv(file_path, header=None, names=["Result"])
df["Result"] = df["Result"].fillna("").astype(str).str.strip().str.upper()

# Auto-assign business dates
df["Date"] = pd.bdate_range(start=START_DATE, periods=len(df))
df.set_index("Date", inplace=True)

# =========================
# MAP RETURNS & TRADE DATA
# =========================

returns = []
wins = []
losses = []
trades = []

for r in df["Result"]:
    if r in VALUE_MAP:
        returns.append(VALUE_MAP[r]["return"])
        wins.append(VALUE_MAP[r]["wins"])
        losses.append(VALUE_MAP[r]["losses"])
        trades.append(VALUE_MAP[r]["wins"] + VALUE_MAP[r]["losses"])
    else:
        returns.append(0.0)
        wins.append(0)
        losses.append(0)
        trades.append(0)

df["Return"] = returns
df["Wins"] = wins
df["Losses"] = losses
df["Trades"] = trades

# =========================
# EQUITY (COMPOUNDED)
# =========================

df["Equity"] = starting_balance * (1 + df["Return"]).cumprod()

# =========================
# DRAWDOWN + RECOVERY
# =========================

df["Peak"] = df["Equity"].cummax()
df["Drawdown"] = (df["Equity"] - df["Peak"]) / df["Peak"]

recovery_times = []
peak_index = 0

for i in range(1, len(df)):
    if df["Equity"].iloc[i] >= df["Peak"].iloc[i - 1]:
        if df["Drawdown"].iloc[i - 1] < 0:
            recovery_times.append(i - peak_index)
        peak_index = i

avg_recovery = np.mean(recovery_times) if recovery_times else 0

# =========================
# SHARPE, STD, VARIANCE
# =========================

excess = df["Return"] - RISK_FREE_RATE
exp_mean = excess.expanding().mean()
exp_std = excess.expanding().std()

df["Sharpe"] = exp_mean / exp_std
df["StdDev"] = exp_std
df["Variance"] = exp_std ** 2

var_95 = np.percentile(df["Return"], (1 - VAR_CONFIDENCE) * 100)

# =========================
# WIN RATE BY PERIOD
# =========================

def win_rate_by_period(freq):
    grouped = df.groupby(pd.Grouper(freq=freq))
    rates = []
    dates = []

    for date, g in grouped:
        total_wins = g["Wins"].sum()
        total_trades = g["Trades"].sum()
        rate = total_wins / total_trades if total_trades > 0 else np.nan
        rates.append(rate)
        dates.append(date)

    return pd.Series(rates, index=dates)

weekly_wr = win_rate_by_period("W")
monthly_wr = win_rate_by_period("M")
quarterly_wr = win_rate_by_period("Q")
yearly_wr = win_rate_by_period("Y")

avg_weekly_wr = weekly_wr.mean()
avg_monthly_wr = monthly_wr.mean()
avg_quarterly_wr = quarterly_wr.mean()
avg_yearly_wr = yearly_wr.mean()

# =========================
# STREAK CALCULATIONS
# =========================

df["Positive"] = df["Return"] > 0
df["Negative"] = df["Return"] < 0

def calculate_streaks(condition):
    streaks = []
    length = 0
    total_return = 0

    for i in range(len(df)):
        if condition.iloc[i]:
            length += 1
            total_return += df["Return"].iloc[i]
        else:
            if length > 0:
                streaks.append((length, total_return))
            length = 0
            total_return = 0

    if length > 0:
        streaks.append((length, total_return))

    return streaks

winning_streaks = calculate_streaks(df["Positive"])
losing_streaks = calculate_streaks(df["Negative"])

max_win = max(winning_streaks, default=(0, 0), key=lambda x: x[0])
max_loss = min(losing_streaks, default=(0, 0), key=lambda x: x[1])

avg_win_length = np.mean([s[0] for s in winning_streaks]) if winning_streaks else 0
avg_loss_length = np.mean([s[0] for s in losing_streaks]) if losing_streaks else 0

# =========================
# PERFORMANCE REPORT
# =========================

total_trades = df["Trades"].sum()
total_wins = df["Wins"].sum()
overall_wr = total_wins / total_trades if total_trades > 0 else 0

print("\n========== PERFORMANCE REPORT ==========")
print(f"Starting Balance: {starting_balance}")
print(f"Final Balance: {df['Equity'].iloc[-1]:.2f}")
print(f"Total Trades: {total_trades}")
print(f"Total Wins: {total_wins}")
print(f"Overall Win Rate: {overall_wr:.2%}")
print(f"Average Weekly Win Rate: {avg_weekly_wr:.2%}")
print(f"Average Monthly Win Rate: {avg_monthly_wr:.2%}")
print(f"Average Quarterly Win Rate: {avg_quarterly_wr:.2%}")
print(f"Average Yearly Win Rate: {avg_yearly_wr:.2%}")
print(f"Max Winning Streak: {max_win[0]} days | {max_win[1]:.2%}")
print(f"Max Losing Streak: {max_loss[0]} days | {max_loss[1]:.2%}")
print(f"Average Winning Streak Length: {avg_win_length:.2f} days")
print(f"Average Losing Streak Length: {avg_loss_length:.2f} days")
print(f"Sharpe Ratio (Final): {df['Sharpe'].iloc[-1]:.4f}")
print(f"Std Dev (Final): {df['StdDev'].iloc[-1]:.4f}")
print(f"Variance (Final): {df['Variance'].iloc[-1]:.6f}")
print(f"95% VaR (Daily): {var_95:.2%}")
print(f"Max Drawdown: {df['Drawdown'].min():.2%}")
print(f"Average Recovery Time: {avg_recovery:.2f} trading days")
print("=========================================\n")

# =========================
# PLOTS
# =========================

weekly_wr.plot(title="Weekly Win Rate")
plt.show()

monthly_wr.plot(title="Monthly Win Rate")
plt.show()

quarterly_wr.plot(title="Quarterly Win Rate")
plt.show()

yearly_wr.plot(title="Yearly Win Rate")
plt.show()

# Winning streak dual plot
if winning_streaks:
    lengths = [s[0] for s in winning_streaks]
    returns = [s[1] for s in winning_streaks]

    plt.figure()
    plt.plot(lengths)
    plt.plot(returns)
    plt.title("Winning Streaks (Length & %)")
    plt.show()

# Losing streak dual plot
if losing_streaks:
    lengths = [s[0] for s in losing_streaks]
    returns = [s[1] for s in losing_streaks]

    plt.figure()
    plt.plot(lengths)
    plt.plot(returns)
    plt.title("Losing Streaks (Length & %)")
    plt.show()

df["Sharpe"].plot(title="Cumulative Sharpe Ratio")
plt.show()

df["StdDev"].plot(title="Cumulative Standard Deviation")
plt.show()

df["Variance"].plot(title="Cumulative Variance")
plt.show()

df["Equity"].plot(title="Equity Curve")
plt.show()

df["Drawdown"].plot(title="Drawdown")
plt.show()