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
    equity_compound = start_equity
    equity_peak = start_equity
    peak = start_equity

    compound_curve = []
    peak_based_curve = []
    dates = []

    # Starting date
    current_date = datetime.strptime("23/11/2020", "%d/%m/%Y")

    # --- Core Loop (each row = 1 day) ---
    for line in lines:
        user_input = line.strip().upper()

        # Record date
        dates.append(current_date)

        if user_input in percent_map:
            pct = percent_map[user_input]

            # Standard compounding
            equity_compound *= (1 + pct)

            # Peak-based compounding
            change = peak * pct
            equity_peak += change
            peak = max(peak, equity_peak)

        # If blank or invalid → no change in equity

        compound_curve.append(equity_compound)
        peak_based_curve.append(equity_peak)

        # Move to next day
        current_date += timedelta(days=1)

    if not compound_curve:
        print("No data found. Exiting.")
        return

    # --- Plot ---
    plt.figure(figsize=(12, 6))
    plt.plot(dates, compound_curve, label="Standard Compounding")
    plt.plot(dates, peak_based_curve, label="Peak-Based Compounding")

    plt.xlabel("Date")
    plt.ylabel("Equity")
    plt.title("Equity Curve Comparison")
    plt.legend()
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    main()