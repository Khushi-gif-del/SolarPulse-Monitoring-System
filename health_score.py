import pandas as pd

generation_df = pd.read_csv("data/generation_data.csv")
generation_df["date"] = pd.to_datetime(generation_df["date"])

avg_performance = generation_df["performance_ratio"].mean()

performance_score = avg_performance * 60

performance_std = generation_df["performance_ratio"].std()

if performance_std < 0.05:
    consistency_score = 20
elif performance_std < 0.1:
    consistency_score = 12
else:
    consistency_score = 5

recent_avg = generation_df.tail(3)["performance_ratio"].mean()
past_avg = generation_df.head(len(generation_df) - 3)["performance_ratio"].mean()

if recent_avg >= past_avg:
    trend_score = 20
else:
    trend_score = 10

solar_health_score = performance_score + consistency_score + trend_score

solar_health_score = round(solar_health_score, 2)

if solar_health_score >= 80:
    health_status = "Healthy"
elif solar_health_score >= 50:
    health_status = "Warning"
else:
    health_status = "Critical"

print("Solar Health Score:", solar_health_score)
print("Health Status:", health_status)
