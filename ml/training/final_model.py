import sys

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import GroupKFold

sys.path.insert(0,"ml/features")
from build_table import FEATURES, TARGET, build_training_table, split_by_time
from train_baseline import PARAMS


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p)).reshape(-1, 1)

def gap(y,p,bins=10):
    
    b=pd.qcut(p,bins,duplicates="drop")
    t=pd.DataFrame({"p":p,"y":y}).groupby(b,observed=True).mean()
    return float((t["p"]-t["y"]).abs().mean())


def main():
    df=build_training_table()
    train,test=split_by_time(df)
    X=train[FEATURES]
    y=train[TARGET].to_numpy()
    
    oof=np.zeros(len(train))
    for fit_idx,val_idx in GroupKFold(n_splits=5).split(X,y,groups=train["customer_id"]):
        m=lgb.LGBMClassifier(**PARAMS)
        m.fit(X.iloc[fit_idx],y[fit_idx])
        oof[val_idx]=m.predict_proba(X.iloc[val_idx])[:,1]
        
    platt=LogisticRegression(C=1e-6).fit(logit(oof),y)
    
    print("slope",platt.coef_[0][0].round(3),"intercept",platt.intercept_[0].round(3))
    
    final=lgb.LGBMClassifier(**PARAMS).fit(X,y)
    p_raw=final.predict_proba(test[FEATURES])[:,1]
    p_cal=platt.predict_proba(logit(p_raw))[:,1]
    y_test=test[TARGET].to_numpy()
    
    for name,p in [("raw",p_raw),("platt",p_cal)]:
        print(
            f"{name:6s} auc {roc_auc_score(y_test,p):.4f} "
            f"log_loss {log_loss(y_test,p):.4f} brier {brier_score_loss(y_test,p):.4f} "
            f"gap {gap(y_test,p):.4f} mean_pred {p.mean():.4f} "
            f"mean_actual {y_test.mean():.4f}"
        )

if __name__=="__main__":
    main()