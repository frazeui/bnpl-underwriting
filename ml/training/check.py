import sys

import lightgbm as lgb
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, "ml/features")
from build_table import FEATURES, TARGET, build_training_table, split_by_time
from train_baseline import PARAMS


def mean_gap(y, p, bins=10):
    b = pd.qcut(p, bins, duplicates="drop")
    t = pd.DataFrame({"p": p, "y": y}).groupby(b, observed=True).mean()
    return float((t["p"] - t["y"]).abs().mean())


def run(name, features, train, test):
    model = lgb.LGBMClassifier(**PARAMS)
    model.fit(train[features], train[TARGET])
    p = model.predict_proba(test[features])[:, 1]
    y = test[TARGET].to_numpy()
    print(f"{name:28s} auc {roc_auc_score(y, p):.4f}  gap {mean_gap(y, p):.4f}  "
          f"mean_pred {p.mean():.4f}")


def main():
    df = build_training_table()
    train, test = split_by_time(df)
    print("train account age max:", round(train["account_age_days"].max()),
          "| test account age median:", round(test["account_age_days"].median()))
    print("default rate train:", round(train[TARGET].mean(), 4),
          "test:", round(test[TARGET].mean(), 4))

    run("all 18 features", FEATURES, train, test)
    stable = [f for f in FEATURES if f not in ("account_age_days", "city")]
    run("without account_age, city", stable, train, test)


if __name__ == "__main__":
    main()