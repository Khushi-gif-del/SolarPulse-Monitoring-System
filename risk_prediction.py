import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
import pickle

df = pd.read_csv("data/generation_data.csv")

def assign_risk(performance_ratio):
    if performance_ratio >= 0.85:
        return "Low"
    elif performance_ratio >= 0.75:
        return "Medium"
    else:
        return "High"

df["risk_label"] = df["performance_ratio"].apply(assign_risk)

X = df[["actual_generation_kwh", "expected_generation_kwh", "performance_ratio"]]
y = df["risk_label"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42
)

model = RandomForestClassifier(random_state=42)
model.fit(X_train, y_train)

y_pred = model.predict(X_test)
print(classification_report(y_test, y_pred))

with open("risk_prediction_model.pkl", "wb") as f:
    pickle.dump(model, f)
