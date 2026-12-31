import logging
import operator

import yaml

logger = logging.getLogger(__name__)



OPS={"lt":operator.lt,"gt":operator.gt,"eq":operator.eq}

with open("config/rules.yaml") as f: 
    RULES=yaml.safe_load(f)
    
def check_hard_rules(order):
    failed=[]
    for rule in RULES["hard_rules"]:
        value=order[rule['field']]
        if value is None:
            if rule["field"]=="bureau_score":
                continue
            raise ValueError(f"missing value: {rule['field']}")

        if OPS[rule['op']](value,rule['value']):
            failed.append(rule['code'])
    
    return failed

def pd_band(pd_value,thin_file):
    bands=RULES["bands"]
    band=next(b for b in bands if pd_value<b["below"])
    if thin_file and band["band"]=="A":
        band=bands[1]
    return band["band"],band["decision"],band["code"]

def apply_fraud_rules(order,result):
    result.setdefault("step_up",False)
    for rule in RULES["fraud_rules"]:
        hit=all(OPS[c["op"]](order[c["field"]],c["value"])for c in rule["when"])
        if not hit:
            continue
        
        result["codes"].append(rule["code"])
        if rule["action"]=="STEP_UP":
            result["step_up"]=True
        
        elif result["decision"]!="DECLINE":
            result['decision']="REFER"
            result["available"]=None
    
    return result

def fallback(order):
    available=max(RULES["limits"]["fallback"]-order["outstanding_sar"],0)
    code=["FALLBACK_MODE"]
    decision="APPROVE_REDUCED"
    if order['amount_sar'] > available:
        decision="DECLINE"
        code.append("R30_EXCEEDS_LIMIT")    
    
    return {"decision":decision,"pd":None,"code":code,"available":available,"step_up":order["completed_orders"]<1}
        
def decide(order,score_fn):
    failed=check_hard_rules(order)
    if failed:
        return {"decision":'DECLINE',"pd":None,"codes":failed,"available": 0,"step_up":False}
    
    try:
        pd_value=score_fn(order)
    
    except Exception:
        logger.exception("model failed,using fallback")
        return apply_fraud_rules(order,fallback(order))
    
    thin=order["bureau_score"] is None and order["completed_orders"] < 2
    band,decision,code=pd_band(pd_value,thin)
    codes=[code] if code else []
    
    available=None
    limits=RULES["limits"]
    if band in limits["by_band"]:
        limit=limits["thin_file"] if thin else limits["by_band"][band]
        available=max(limit-order["outstanding_sar"],0)
        if order["amount_sar"]>available:
            decision="DECLINE"
            codes.append("R30_EXCEEDS_LIMIT")
    
    result= {"decision":decision,"pd":pd_value,"codes":codes,"available":available}
    return apply_fraud_rules(order,result=result)