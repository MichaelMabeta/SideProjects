import matplotlib.pyplot as plt
from datetime import datetime, timedelta

def main():
    print("Reading trade results from Data.txt...\n")

    # Percent change mapping
    percent_map = {
        "4W": 0.04,
        "5W": 0.05,
        "10W": 0.10,
        "1L": -0.01,
        "2L": -0.02,
        "2W": 0.02,
        "1w": 0.01,
    }

    # --- Read from file ---
    try:
        with open("Data1.txt", "r") as file:
            lines = file.readlines()
    except FileNotFoundError:
        print("Error: Data.txt not found in this folder.")
        return

    start_equity = 100.0
    equity = start_equity

    pnl_curve = []
    dates = []

    # Starting date
    current_date = datetime.strptime("23/11/2020", "%d/%m/%Y")

    # --- Core Loop (each row = 1 day) ---
    for line in lines:
        user_input = line.strip().upper()

        # Store date (every row = one day)
        dates.append(current_date)

        if user_input in percent_map:
            pct = percent_map[user_input]

            # Normal (non-compounded) PnL change
            change = start_equity * pct
            equity += change
        # Blank or invalid lines = no trade day (flat equity)

        pnl_curve.append(equity)

        # Move to next calendar day
        current_date += timedelta(days=1)

    if not pnl_curve:
        print("No data found. Exiting.")
        return
    
    
    # --- Plot Normal (Non-Compounded) PnL Curve ---
    plt.figure(figsize=(12, 6))
    plt.plot(dates, pnl_curve)
    plt.xlabel("Date")
    plt.ylabel("Equity (Linear PnL)")
    plt.title("PnL Curve (Non-Compounded)")
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    main()

