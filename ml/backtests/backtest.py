import json
import sys

import lightgbm as lgb
import pandas as pd

sys.path.insert(0,"ml/features")
sys.path.insert(0,"services/decision")

from build_table import build_training_table
from engine import decide

df=build_training_table(include_fraud=True)
devices=pd.read_parquet("data/raw/customers.parquet").set_index("customer_id")["device_id"]

df["device_id"]=df["customer_id"].map(devices)

df=df.sort_values(["customer_id","order_date"]).reset_index(drop=True)

for col,window in [('orders_1h','1h'),('orders_24h','24h')]:
    rolled=df.groupby("customer_id").rolling(window,on="order_date")["amount_sar"].count()
    df[col]=rolled.to_numpy()

df["completed_orders"]=df.groupby("customer_id").cumcount()
df["account_age_hours"]=df["account_age_days"]*24

df=df.sort_values("order_date")
first_seen=~df.duplicated(["device_id","customer_id"])
df["accounts_on_device"]=first_seen.astype(int).groupby(df['device_id']).cumsum()

test=df[df['order_date']>='2026-01-01'].copy()

with open("models/feature_list.json") as f:
    meta=json.load(f)

X=test[meta["features"]].copy()
for col,values in meta["categories"].items():
    X[col]=pd.Categorical(X[col],categories=values)

test["pd"]=lgb.Booster(model_file="models/pd_model.txt").predict(X)

ASSUMED = {"sanctions_hit": False, "confirmed_fraud": False, "max_days_overdue": 0,
               "active_orders": 0, "merchant_blocked": False, "outstanding_sar": 0}

results= []

for row in test.to_dict("records"):
    if pd.isna(row["bureau_score"]):
        row["bureau_score"]=None
    
    results.append(decide(row|ASSUMED,lambda o: o["pd"]))

test["decision"]=[r["decision"]for r in results]
test["step_up"]=[r["step_up"]for r in results]

summary = test.groupby("decision").agg(
    orders=("order_id", "size"),
    default_rate=("default_flag", "mean"),
    fraud_orders=("is_fraud_order", "sum"),
)

summary['share']=summary["orders"]/len(test)

print(summary.round(4).to_string())
print(f"\nall orders default rate: {test['default_flag'].mean():.4f}")

fraud = test[test["is_fraud_order"]]
clean_pass = fraud["decision"].str.startswith("APPROVE") & ~fraud["step_up"]
print(f"fraud orders: {len(fraud)}, stopped or checked: {(~clean_pass).sum()}")

types = pd.read_parquet("data/raw/customers.parquet").set_index("customer_id")["fraud_type"]
fraud_type = fraud["customer_id"].map(types)
print(pd.crosstab(fraud_type, fraud["decision"]))

test["codes"] = [r["codes"] for r in results]
print("\nDecline reasons:")
print(test.loc[test["decision"] == "DECLINE", "codes"].explode().value_counts())

for col, values in meta["categories"].items():
    unknown = set(test[col].dropna()) - set(values)
    if unknown:
        print("unknown categories:", col, unknown)