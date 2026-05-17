import pandas as pd

df = pd.read_csv("GBPUSDM15_.csv")

df_dropped = df.drop([ 'Head and Shoulders', 'Inverted Head and Shoulders', 'Asia High', 'Asia Low', 'Breakout', 'First leg',
          'Second leg', 'Trade/No Trade', '1:01', '1:02', '1:03', '1:04', '1:06', '1:07', '1:08', '1:09', '1:10',
           '1:11', '1:12', '1:13', '1:14', '1:15', '1:16', '1:17', '1:18', '1:19', '1:20', 'loss_streak_length',
         'time_since_last_win', 'month_day_position', 'arg_rr_last_10', 'market_phase', 'cumulative_profit_this_month', 
         'Session', 'W_Formation1', 'W_Formation2', 'M_Formation1', 'M_Formation2', 'Day'], axis=1)

# Lets save our thing

print(df_dropped.columns.tolist())

df_dropped.to_csv("GBPUSDM15__.csv", index=False)

