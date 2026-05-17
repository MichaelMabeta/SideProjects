import pandas as pd
from tqdm import tqdm

# Input and output files
INPUT_FILE = "gbpusd_trades_with_results.csv"
OUTPUT_FILE = "analysis_results.txt"

def main():
    # Load CSV
    df = pd.read_csv(INPUT_FILE)

    # Ensure correct types
    df['Results_time'] = pd.to_datetime(df['Results_time'], errors='coerce')
    df['DateTime'] = pd.to_datetime(df['DateTime'], errors='coerce')

    # Separate WINs and LOSSes
    wins = df[df['Results'] == "WIN"]
    losses = df[df['Results'] == "LOSS"]

    # Open output file
    with open(OUTPUT_FILE, "w") as f:

        # 1. Dates of WINs and LOSSes
        f.write("=== WIN Dates ===\n")
        for t in wins['Results_time']:
            f.write(str(t) + "\n")

        f.write("\n=== LOSS Dates ===\n")
        for t in losses['Results_time']:
            f.write(str(t) + "\n")

        # 2. Count how many LOSSes before each WIN
        f.write("\n=== Losses before each WIN ===\n")
        loss_count = 0
        for _, row in tqdm(df.iterrows(), total=len(df)):
            if row['Results'] == "LOSS":
                loss_count += 1
            elif row['Results'] == "WIN":
                f.write(f"WIN at {row['Results_time']} had {loss_count} LOSS(es) before it\n")
                loss_count = 0

        # 3. Setup counts
        f.write("\n=== Setup counts (WINs vs LOSSes) ===\n")
        setup_targets = ["WFormation1", "MFormation1", "WFormation2", "MFormation2"]

        for setup in setup_targets:
            win_count = len(wins[wins['Setup'] == setup])
            loss_count = len(losses[losses['Setup'] == setup])
            f.write(f"{setup}: WINs={win_count}, LOSSes={loss_count}\n")

        # 4. Scenario_Setup counts
        f.write("\n=== Scenario_Setup counts (WINs vs LOSSes) ===\n")
        scenarios = ["Scenario1", "Scenario2", "Scenario3", "Scenario4"]

        for scenario in scenarios:
            win_count = len(wins[wins['Scenario_Setup'] == scenario])
            loss_count = len(losses[losses['Scenario_Setup'] == scenario])
            f.write(f"{scenario}: WINs={win_count}, LOSSes={loss_count}\n")

        # 5. Difference statistics
        f.write("\n=== Difference Statistics ===\n")
        if not wins.empty:
            f.write(f"WINs - Avg: {wins['Difference'].mean():.2f}, "
                    f"Min: {wins['Difference'].min()}, "
                    f"Max: {wins['Difference'].max()}\n")
        else:
            f.write("No WINs found.\n")

        if not losses.empty:
            f.write(f"LOSSes - Avg: {losses['Difference'].mean():.2f}, "
                    f"Min: {losses['Difference'].min()}, "
                    f"Max: {losses['Difference'].max()}\n")
        else:
            f.write("No LOSSes found.\n")

    print(f"\n✅ Analysis complete. Results written to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()

