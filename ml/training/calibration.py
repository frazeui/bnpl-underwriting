import sys

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

sys.path.insert(0, "ml/features")
from build_table import FEATURES, TARGET, build_training_table
from train_baseline import PARAMS

FIT_END = "2025-06-01"
CAL_END = "2025-09-01"
TEST_START = "2026-01-01"


def report(name, y, p):
    print(
        f"{name:12s} auc {roc_auc_score(y, p):.4f} log_loss {log_loss(y, p):.4f}  "
        f"brier {brier_score_loss(y, p):.4f} mean_pred {p.mean():.4f}  "
        f"mean actual {y.mean():.4f}"
    )


def logit(p):
    p=np.clip(p,1e-6,1-1e-6)
    return np.log(p/(1-p)).reshape(-1,1)

def main():
    df = build_training_table()
    fit = df[df["order_date"] < FIT_END]
    cal = df[(df["order_date"] < CAL_END) & (df["order_date"] >= FIT_END)]
    test = df[df["order_date"] >= TEST_START]

    print(f"fit {len(fit):,} cal {len(cal):,} test {len(test):,}")

    model = lgb.LGBMClassifier(**PARAMS)
    model.fit(fit[FEATURES], fit[TARGET])

    p_cal = model.predict_proba(cal[FEATURES])[:,1]
    p_test = model.predict_proba(test[FEATURES])[:,1]
    y_cal = cal[TARGET].to_numpy()
    y_test = test[TARGET].to_numpy()

    iso = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip")
    iso.fit(p_cal, y_cal)
    p_iso = iso.predict(p_test)

    platt=LogisticRegression(C=1e6)
    platt.fit(logit(p_cal),y_cal)
    p_platt=platt.predict_proba(logit(p_test))[:,1]
    
    report("platt",y_test,p_platt)
    report("raw", y_test, p_test)
    report("calibrated", y_test, p_iso)

    print("slope", platt.coef_[0][0].round(3), "intercept", platt.intercept_[0].round(3))
     
    bands = pd.qcut(p_test, 10, duplicates="drop")
    table = pd.DataFrame({"raw": p_test, "calibrated": p_iso, "actual": y_test,"platt":p_platt})

    print(table.groupby(bands, observed=True).mean().round(4).to_string())
    print(f"default rate: fit {fit[TARGET].mean():.4f}  cal {y_cal.mean():.4f}  test {y_test.mean():.4f}")

if __name__ == "__main__":
    main()
