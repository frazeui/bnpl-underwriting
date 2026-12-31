import sys

import pytest

sys.path.insert(0,"services/decision")
from engine import decide

BASE = {
    "age": 30, "kyc_verified": True, "phone_verified": True, "sanctions_hit": False,
    "confirmed_fraud": False, "max_days_overdue": 0, "bureau_score": 700,
    "active_orders": 0, "merchant_blocked": False, "completed_orders": 3,
    "outstanding_sar": 0, "amount_sar": 200,"orders_1h":1, "orders_24h":1, "accounts_on_device":1, "account_age_hours":1000
}

@pytest.mark.parametrize(
    "pd_value,change,decision,available",
    [
        (0.01,{},"APPROVE",3000),
        (0.05,{"amount_sar":1500},"DECLINE",1000),
        (0.10,{},"REFER",None),
        (0.20,{},"DECLINE",None),
        (0.01,{"amount_sar":800,"outstanding_sar":2500},"DECLINE",500),
        (0.01,{"bureau_score":500},"DECLINE",0),
        (0.01,{"bureau_score":None,"completed_orders":0},"APPROVE_REDUCED",500),
    ],
)

def test_decide(pd_value,change,decision,available):
    result=decide(BASE|change,lambda order: pd_value)
    assert result["decision"]==decision
    assert result["available"]==available
    
@pytest.mark.parametrize(
    "pd_value,decision",
    [
        (0.01,"REFER"),
        (0.20,"DECLINE"),
    ],
)

def test_shared_device(pd_value,decision):
    result=decide(BASE|{"accounts_on_device":5},lambda order:pd_value)
    assert result["decision"]==decision
    assert "R52_SHARED_DEVICE" in result["codes"]
    
def test_hard_decline_has_some_keys():
    approved=decide(BASE,lambda order: 0.01)
    declined=decide(BASE|{"bureau_score":500},lambda order: 0.01)
    assert approved.keys()==declined.keys()
    

def broken_model(order):
    raise RuntimeError("model down")

@pytest.mark.parametrize(
    "change , decision, step_up",
    [
        ({},"APPROVE_REDUCED",False),
        ({"completed_orders":0},"APPROVE_REDUCED",True),
        ({"amount_sar":800},"DECLINE",False),
    ],
)

def test_fallback(change,decision,step_up):
    result=decide(BASE | change, broken_model)
    assert result["decision"]==decision
    assert result["step_up"]==step_up
    assert "FALLBACK_MODE" in result["code"]
