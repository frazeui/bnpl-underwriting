import yaml

with open("config/reason_codes.yaml") as f:
    CONFIG=yaml.safe_load(f)

def top_reasons(shap_by_feature,n=3):
    total={
        code: sum(float(shap_by_feature[name]) for name in spec["features"])
        for code,spec in CONFIG["codes"].items()
    }
    risky=[(code,value) for code,value in total.items()if value>0]
    
    return sorted(risky,key=lambda item: item[1],reverse=True)[:n]