import time
from typing import Literal

from audit import list_decisions, load, save, save_review
from engine import RULES
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, model_validator
from scoring import UnkownId, score

app=FastAPI(title="BNPL Decision API")


class DecisionRequest(BaseModel):
    customer_id: str
    merchant_id: str
    amount_sar: float=Field(gt=0,lt=5000)
    plan: Literal["pay_in_3","pay_in_4","installments_6m"]
    
    @model_validator(mode="after")
    def checkout_product_range(self):
        product=RULES["products"][self.plan]
        if not product["min"]<=self.amount_sar <=product["max"]:
            raise ValueError("Amount is out of the allowed range for the selected plan")
        return self


class ReviewRequest(BaseModel):
    reviewer_id:str=Field(min_length=1)
    action: Literal["APPROVE","APPROVE_LOWER_LIMIT","DECLINE"]
    reason: str=Field(min_length=10)
    new_limit:float|None=Field(default=None,gt=0)
    
    @model_validator(mode="after")
    def check_limit(self):
        if (self.action=="APPROVE_LOWER_LIMIT") != (self.new_limit is not None):
            raise ValueError("new limit is required only for APPROVE_LOWER_LIMIT")

        return self



@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/decision")
def decision(request: DecisionRequest):
    start=time.perf_counter()
    try:
        result= score(**request.model_dump())
        
    except UnkownId:
        raise HTTPException(404,"Unknown customer or merchant") from None

    features=result.pop("features")
    record=request.model_dump() | result | {
        "features":features,
        "model_version": "pd_model_v1",
        "rules_version":RULES['version'],
        "latency_ms":round((time.perf_counter()-start)*1000,1),
    }
    
    return {"decision_id": save(record)} | result

@app.get("/decision/{decision_id}")
def get_decision(decision_id:str):
    record=load(decision_id)
    if record is None:
        raise HTTPException(404,"Decision not found")
    
    return record

@app.get("/decisions")
def decisions(status:str|None=None,pending:bool=False,limit:int=100):
    return list_decisions(status=status,pending=pending,limit=limit)


@app.post("/decision/{decision_id}/review",status_code=201)
def review(decision_id:str,request:ReviewRequest):
    record=load(decision_id)
    if record is None:
        raise HTTPException(404,"decision not found")
    
    if record["decision"]!="REFER":
        raise HTTPException(409,"only referred decisions can be reviewed")
    
    if not save_review(decision_id,request.model_dump()):
        raise HTTPException(409,"already reviewed")
    
    return {"status":"saved"}