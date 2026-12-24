import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
from train_baseline import PARAMS

sys.path.insert(0,"ml/features")
from build_table import (
    CATEGORICAL,
    FEATURES,
    TARGET,
    build_training_table,
    split_by_time,
)

train,test=split_by_time(build_training_table())

model=lgb.LGBMClassifier(**PARAMS).fit(train[FEATURES],train[TARGET])

out=Path("models")
out.mkdir(exist_ok=True)
model.booster_.save_model(str(out/"pd_model.txt"))

meta={
    "features":FEATURES,
    "categories":{c:list(train[c].cat.categories)for c in CATEGORICAL},
}
(out/"feature_list.json").write_text(json.dumps(meta,indent=2))

loaded=lgb.Booster(model_file=str(out/"pd_model.txt"))
diff=np.abs(loaded.predict(test[FEATURES])-model.predict_proba(test[FEATURES])[:,1])

print(f"max diff: {diff.max():.10f}") 