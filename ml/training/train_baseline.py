import sys

import lightgbm as lgb
import mlflow
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)

sys.path.insert(0, "ml/features")

from build_table import FEATURES, TARGET, build_training_table, split_by_time

PARAMS = {
    "n_estimators": 600,
    "learning_rate": 0.03,
    "num_leaves": 15,
    "min_child_samples": 500,
    "reg_lambda":10.0,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "random_state": 42,
    "verbose": -1,
}


def ks_stat(y, p):
    order = np.argsort(p)
    y = np.asarray(y)[order]
    cum_bad = np.cumsum(y) / y.sum()
    cum_good = np.cumsum(1 - y) / (1 - y).sum()

    return float(np.max(np.abs(cum_bad - cum_good)))


def main():
    df = build_training_table()
    train, test = split_by_time(df)

    model = lgb.LGBMClassifier(**PARAMS)

    model.fit(train[FEATURES], train[TARGET])
    p = model.predict_proba(test[FEATURES])[:, 1]
    y = test[TARGET].to_numpy()

    true_pd = test["true_pd"].to_numpy()
    signal_pd=test['signal_pd'].to_numpy()

    base_rate = train[TARGET].mean()

    metrics = {
        "auc": roc_auc_score(y, p),
        "auc_ceiling_true_pd": roc_auc_score(y, true_pd),
        "auc_ceiling_signal_pd": roc_auc_score(y, signal_pd),
        "ks": ks_stat(y, p),
        "pr_auc": average_precision_score(y, p),
        "log_loss": log_loss(y, p),
        "log_loss_constant": log_loss(y, np.full(len(y), base_rate)),
        "brier": brier_score_loss(y,p),
        "mean_pred": float(p.mean()),
        "mean_actual": float(y.mean()),
        "spearman_vs_signal_pd": float(spearmanr(p, signal_pd)[0]),
        "spearman_vs_true_pd": float(spearmanr(p, true_pd)[0]),
        "mae_vs_true_pd": float(np.abs(p - true_pd).mean()),
        "mae_vs_signal_pd": float(np.abs(p - signal_pd).mean()),
    }

    for k, v in metrics.items():
        print(f"{k:24s} {v:.4f}")

    print(
        "\nCalibration by risk decile (pred = model, actual = real, true = hidden rule)"
    )
    bands = pd.qcut(p, 10, duplicates="drop")
    cal = pd.DataFrame({"pred": p, "actual": y, "true": true_pd,"signal_pd":signal_pd})
    print(cal.groupby(bands, observed=True).mean().round(4).to_string())

    gain = pd.Series(model.booster_.feature_importance(importance_type="gain"),index=FEATURES).sort_values(ascending=False)
    print("\nTop features by gain (share of total)")
    print((gain / gain.sum()).head(10).round(3).to_string())
    
    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("bnpl-pd-model")
    with mlflow.start_run(run_name="lgbm_regularized"):
        mlflow.log_params(PARAMS)
        mlflow.log_param("n_features", len(FEATURES))
        mlflow.log_param("train_rows", len(train))
        mlflow.log_param("test_rows", len(test))
        mlflow.log_metrics(metrics)
        mlflow.lightgbm.log_model(model, name="model")
        print("\nLogged to MLflow")

if __name__ == "__main__":
    main()
