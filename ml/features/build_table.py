import pandas as pd

NUMERIC = [
    "age", "monthly_income_sar", "monthly_obligations_sar", "dti", "bureau_score",
    "amount_sar", "tenor_days", "avg_ticket",
     "basket_to_income", "bureau_missing",
]

CATEGORICAL=[
    "employment_type","category","plan","risk_tier"
]

BOOLEAN=["kyc_verified","phone_verified"]

FEATURES=NUMERIC+CATEGORICAL+BOOLEAN
TARGET="default_flag"

def build_training_table(data_dir="data/raw",include_fraud=False):
    customers=pd.read_parquet(f"{data_dir}/customers.parquet")
    merchants=pd.read_parquet(f"{data_dir}/merchants.parquet")
    labels=pd.read_parquet(f"{data_dir}/labels.parquet")
    orders=pd.read_parquet(f"{data_dir}/orders.parquet")
    
    df= (
        orders
        .merge(
            labels[["order_id","default_flag","is_labeled","is_fraud_order","true_pd","signal_pd"]],
            on="order_id"
        )
        .merge(
            customers.drop(columns=["device_id","phone_id","gender","nationality","is_fraud_profile","fraud_type"]),on="customer_id"
        )
        .merge(
            merchants[["merchant_id","risk_tier","avg_ticket"]],on="merchant_id"
        )
    )
    df["account_age_days"] = (df["order_date"] - df["signup_date"]).dt.total_seconds() / 86400
    df["basket_to_income"]=df["amount_sar"]/df["monthly_income_sar"]
    df["bureau_missing"]=df["bureau_score"].isna().astype(int)
    
    keep=df["is_labeled"]
    if not include_fraud:
        keep=keep & ~df["is_fraud_order"]
    df=df[keep].copy()
    df[TARGET]=df[TARGET].astype(int)
    
    for col in CATEGORICAL:
        df[col]=df[col].astype("category")
    
    return df

def split_by_time(df,train_end="2025-09-01",test_start="2026-01-01"):
    train=df[df["order_date"]<train_end]
    test=df[df["order_date"]>=test_start]
    
    return train,test

if __name__=="__main__":
    df = build_training_table()
    train,test=split_by_time(df)
    
    print(f"all labeled, non-fraud: {len(df):,}")
    print(f"train: {len(train):,} rows, default rate {train[TARGET].mean():.4f}")
    print(f"test:  {len(test):,} rows, default rate {test[TARGET].mean():.4f}")
    print(f"gap rows dropped: {len(df) - len(train) - len(test):,}")
    print(f"features ({len(FEATURES)}): {FEATURES}")