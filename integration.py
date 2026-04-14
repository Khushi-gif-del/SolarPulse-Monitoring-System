import pandas as pd
import pickle

generation_df = pd.read_csv("data/generation_data.csv")
inverter_df = pd.read_csv("data/inverter_metrics.csv")

with open("risk_prediction_model.pkl", "rb") as f:
    risk_model = pickle.load(f)

with open("maintenance_prediction_model.pkl", "rb") as f:
    maintenance_model = pickle.load(f)

latest_generation = generation_df.tail(1)

X_risk = latest_generation[
    ["actual_generation_kwh", "expected_generation_kwh", "performance_ratio"]
]

risk_prediction = risk_model.predict(X_risk)[0]

latest_inverter = inverter_df.tail(1)

X_maintenance = latest_inverter[["voltage", "current", "power_kw"]]

maintenance_prediction = maintenance_model.predict(X_maintenance)[0]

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

solar_health_score = round(
    performance_score + consistency_score + trend_score, 2
)

if solar_health_score >= 80:
    health_status = "Healthy"
elif solar_health_score >= 50:
    health_status = "Warning"
else:
    health_status = "Critical"

print("---- SOLAR PULSE AI STATUS ----")
print("Solar Health Score:", solar_health_score)
print("Health Status:", health_status)
print("Underperformance Risk:", risk_prediction)
print("Maintenance Requirement:", maintenance_prediction)
