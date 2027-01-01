import json
import sys
from datetime import datetime

import lightgbm as lgb
import pandas as pd
from audit import recent_customer

sys.path.insert(0,"ml")
from engine import RULES, decide
from reasons import top_reasons

CUSTOMERS_COL=["age","employment_type","monthly_income_sar","monthly_obligations_sar","dti","bureau_score","kyc_verified","phone_verified"]

customers=pd.read_parquet("data/raw/customers.parquet").set_index("customer_id")
merchants=pd.read_parquet("data/raw/merchants.parquet").set_index("merchant_id")
history=pd.read_parquet("data/raw/orders.parquet",columns=["customer_id"])
past_orders=history["customer_id"].value_counts()
device_accounts=customers["device_id"].value_counts()

with open("models/feature_list.json") as f:
    META=json.load(f)

MODEL=lgb.Booster(model_file="models/pd_model.txt")

class UnkownId(Exception):
    pass

def build_order(customer_id,merchant_id,amount_sar,plan):
    if customer_id not in customers.index:
        raise UnkownId
    
    c=customers.loc[customer_id]
    order=c[CUSTOMERS_COL].to_dict() | merchants.loc[merchant_id].to_dict()
    if pd.isna(order["bureau_score"]):
        order["bureau_score"]=None
    
    order |= {
        "amount_sar":amount_sar,
        "plan":plan,
        "tenor_days": RULES["products"][plan]["tenor_days"],
        "basket_to_income": amount_sar /order["monthly_income_sar"],
        "bureau_missing": int(order["bureau_score"] is None),
        "account_age_hours": (datetime.now()-c["signup_date"]).total_seconds() / 3600,
        "accounts_on_device": int(device_accounts[c["device_id"]]),
        "completed_orders":int(past_orders.get(customer_id,0)),
        "orders_1h": 1,"orders_24h":1,"active_orders":0,"outstanding_sar": 0,
        "sanctions_hit": False,"confirmed_fraud": False,
        "max_days_overdue": 0,"merchant_blocked": False, 
    }
    last_hour,last_day=recent_customer(customer_id)
    order["orders_1h"]=last_hour+1
    order["orders_24h"]=last_day+1
    return order 

def to_frame(order):
    X=pd.DataFrame([order])[META["features"]]
    for col in META["features"]:
        if col in META["categories"]:
            X[col]=pd.Categorical(X[col],categories=META["categories"][col])
        
        else: 
            X[col]=X[col].astype(float)
        
    return X

def score(**request):
    order=build_order(**request)
    result=decide(order,lambda o: float(MODEL.predict(to_frame(o))[0]))
    if result["pd"] is not None and result["pd"]>=0.03:
        contrib=MODEL.predict(to_frame(order),pred_contrib=True)[0][:-1]
        reasons=top_reasons(dict(zip(META["features"],contrib)))
        result["codes"]+=[code for code,_ in reasons]

    result["features"]=order
    return result