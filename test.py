import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime

# ===== USER SETTINGS =====
FILE_PATH = "Data.txt"     # Your notepad file
START_DATE = "23/11/2020"     # First trade date (DD/MM/YYYY)
INITIAL_BALANCE = 1000        # Starting capital
RISK_PER_TRADE = 0.01         # 1% risk per trade
RR_RATIO = 7                  # 1:7 risk-reward
# =========================

def load_results(file_path):
    with open(file_path, "r") as f:
        lines = [line.strip().upper() for line in f.readlines()]
    return lines

def generate_trading_dates(start_date, num_days):
    start = datetime.strptime(start_date, "%d/%m/%Y")
    dates = []
    current = start

    while len(dates) < num_days:
        if current.weekday() < 5:  # 0=Mon, 4=Fri (skip weekends)
            dates.append(current)
        current += pd.Timedelta(days=1)

    return dates

def calculate_equity(results, initial_balance, risk, rr):
    balance = initial_balance
    equity_curve = []
    trade_results = []

    for r in results:
        if r == "W":
            profit = balance * risk * rr
            balance += profit
            trade_results.append(profit)
        elif r == "L":
            loss = balance * risk
            balance -= loss
            trade_results.append(-loss)
        else:
            # Blank line = no trade (balance unchanged)
            trade_results.append(0)

        equity_curve.append(balance)

    return equity_curve, trade_results

def main():
    results = load_results(FILE_PATH)

    # Generate dates for ALL rows (including blank = no trade days)
    dates = generate_trading_dates(START_DATE, len(results))

    equity_curve, trade_pnl = calculate_equity(
        results,
        INITIAL_BALANCE,
        RISK_PER_TRADE,
        RR_RATIO
    )

    df = pd.DataFrame({
        "Date": dates,
        "Result": results,
        "Trade_PnL": trade_pnl,
        "Equity": equity_curve
    })

    # ===== GRAPH PNL (Equity Curve) =====
    plt.figure(figsize=(12, 6))
    plt.plot(df["Date"], df["Equity"])
    plt.title("PnL Equity Curve (Compounded)")
    plt.xlabel("Date (Trading Days Only)")
    plt.ylabel("Account Balance")
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    main()