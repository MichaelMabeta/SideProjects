# Interactive Python program to calculate net account growth after costs

# Constants
TRADING_COST_PER_TRADE = 0.2  # % of account lost per trade (spread + slippage + commission)
SWAP_PER_DAY = 0.5             # % per night for long trades (simplified)

def calculate_final_growth(trades):
    """
    trades: list of tuples -> (percent_gain, holding_days)
    percent_gain: e.g., -1, +13
    holding_days: number of nights trade was held (0 for intraday)
    """
    account = 100.0  # start with 100%
    
    for i, (pct, days_held) in enumerate(trades, 1):
        net_pct = pct - TRADING_COST_PER_TRADE  # subtract trading cost
        # Apply swap fees if held overnight
        if days_held > 0:
            net_pct -= SWAP_PER_DAY * days_held
        account *= (1 + net_pct / 100)
        print(f"After Trade {i}: {account:.2f}%")
    
    return account

def main():
    print("=== Net Account Growth Calculator ===")
    trades = []
    trade_num = 1

    while True:
        pct = float(input(f"Enter Trade #{trade_num} result (%) : "))
        days = int(input(f"Enter Trade #{trade_num} holding days (0 if intraday): "))
        trades.append((pct, days))
        cont = input("Add another trade? (y/n): ").lower()
        if cont != 'y':
            break
        trade_num += 1

    final_account = calculate_final_growth(trades)
    net_growth = final_account - 100
    print(f"\nFinal account growth after trading costs and swaps: {final_account:.2f}%")
    print(f"Net gain/loss: {net_growth:.2f}%")

if __name__ == "__main__":
    main()
