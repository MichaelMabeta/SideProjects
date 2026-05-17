import matplotlib.pyplot as plt

def main():
    print("Reading trade results from Data.txt...\n")

    # Percent change mapping
    percent_map = {
        "4W": 0.04,
        "5W": 0.05,
        "10W": 0.10,
        "1L": -0.01,
        "2L": -0.02
    }

    trades = []

    # --- Read from file instead of terminal ---
    try:
        with open("Data.txt", "r") as file:
            lines = file.readlines()
    except FileNotFoundError:
        print("Error: Data.txt not found in this folder.")
        return

    for line in lines:
        user_input = line.strip().upper()

        if user_input == "":
            continue  # skip blank lines

        if user_input in percent_map:
            trades.append(percent_map[user_input])
        else:
            print(f"Ignored invalid entry: {user_input}")

    if not trades:
        print("No valid data found. Exiting.")
        return

    # --- Initialization ---
    start_equity = 100.0

    equity_compound = start_equity
    equity_peak = start_equity
    peak = start_equity

    compound_curve = []
    peak_based_curve = []

    # --- Core Loop ---
    for pct in trades:
        # Standard compounding
        equity_compound *= (1 + pct)
        compound_curve.append(equity_compound)

        # Peak-based compounding
        change = peak * pct
        equity_peak += change
        peak = max(peak, equity_peak)
        peak_based_curve.append(equity_peak)

    # Time axis
    time = range(1, len(trades) + 1)

    # --- Plot ---
    plt.figure()
    plt.plot(time, compound_curve, label="Standard Compounding")
    plt.plot(time, peak_based_curve, label="Peak-Based Compounding")
    plt.xlabel("Trade Number")
    plt.ylabel("Equity")
    plt.title("Equity Curve Comparison")
    plt.legend()
    plt.grid(True)
    plt.show()

if __name__ == "__main__":
    main()