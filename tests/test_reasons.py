import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0,"ml")
from reasons import CONFIG

FEATURES=json.loads(Path("models/feature_list.json").read_text())["features"]
POLICY=Path("docs/policy/credit_policy_v1.md").read_text()

def test_every_feature_mapped_exactly_once():
    mapped=[f for spec in CONFIG["codes"].values() for f in spec["features"]]
    assert sorted(mapped+CONFIG["excluded"])==sorted(FEATURES)

def test_every_code_is_in_policy():
    for code in CONFIG["codes"]:
        assert f"`{code}`" in POLICY,code

def test_every_rule_code_is_in_policy():
    rules=yaml.safe_load(Path("config/rules.yaml").read_text())
    for section in ("hard_rules","bands","fraud_rules"):
        for rule in rules[section]:
            if rule["code"]:
                assert f"`{rule['code']}`" in POLICY,rule["code"]