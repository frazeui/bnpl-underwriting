import json
import sys

import lightgbm as lgb
import numpy as np
import pandas as pd

sys.path.insert(0,"ml/features")
from build_table import build_training_table, split_by_time

with open("models/feature_list.json") as f:
    meta=json.load(f)
model=lgb.Booster(model_file="models/pd_model.txt")

_,test=split_by_time(build_training_table())
X=test[meta["features"]].copy()

for col,values in meta["categories"].items():
    X[col]=pd.Categorical(X[col],categories=values)

p=model.predict(X)
rows=X.iloc[[int(np.argmax(p))]]

contrib=model.predict(rows,pred_contrib=True)[0]
shap,base=contrib[:-1],contrib[-1]

print(f"PD: {p.max()}")
print(f"from SHAP: {1/(1+np.exp(-(base+shap.sum()))):.4f}")
print(rows.T.to_string())
print("\nTop 3 risk-increasing:")

top=pd.Series(shap,index=meta["features"]).sort_values(ascending=False).head(3)
print(top.round(3).to_string())


sys.path.insert(0,"ml")
from reasons import top_reasons

print("\nReasons Code")
for code,value in top_reasons(dict(zip(meta["features"],shap))):
   print(f"{code:24s} {value:.3f}")