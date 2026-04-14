import pandas as pd
import matplotlib.pyplot as plt

generation_df = pd.read_csv("data/generation_data.csv")
inverter_df = pd.read_csv("data/inverter_metrics.csv")
maintenance_df = pd.read_csv("data/maintenance_logs.csv")

print(generation_df.head())
print(inverter_df.head())
print(maintenance_df.head())

generation_df["date"] = pd.to_datetime(generation_df["date"])

plt.figure()
plt.plot(generation_df["date"], generation_df["actual_generation_kwh"])
plt.plot(generation_df["date"], generation_df["expected_generation_kwh"])
plt.xlabel("Date")
plt.ylabel("Energy (kWh)")
plt.title("Actual vs Expected Generation")
plt.show()

plt.figure()
plt.plot(generation_df["date"], generation_df["performance_ratio"])
plt.axhline(0.8, linestyle="--")
plt.xlabel("Date")
plt.ylabel("Performance Ratio")
plt.title("Performance Ratio Trend")
plt.show()

inverter_df["date"] = pd.to_datetime(inverter_df["date"])

plt.figure()
plt.plot(inverter_df["date"], inverter_df["voltage"])
plt.xlabel("Date")
plt.ylabel("Voltage (V)")
plt.title("Inverter Voltage Trend")
plt.show()
