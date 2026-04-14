import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
import pickle

df = pd.read_csv("data/inverter_metrics.csv")

def assign_maintenance(voltage, power_kw):
    if voltage >= 225 and power_kw >= 3.2:
        return "No Maintenance"
    elif voltage >= 210 and power_kw >= 2.8:
        return "Preventive"
    else:
        return "Immediate"

df["maintenance_label"] = df.apply(
    lambda row: assign_maintenance(row["voltage"], row["power_kw"]), axis=1
)

X = df[["voltage", "current", "power_kw"]]
y = df["maintenance_label"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42
)

model = RandomForestClassifier(random_state=42)
model.fit(X_train, y_train)

y_pred = model.predict(X_test)
print(classification_report(y_test, y_pred))

with open("maintenance_prediction_model.pkl", "wb") as f:
    pickle.dump(model, f)
