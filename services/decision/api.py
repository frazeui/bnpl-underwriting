from typing import Literal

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

@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/decision")
def decision(request: DecisionRequest):

    try:
        return score(**request.model_dump())

    except UnkownId:
        raise HTTPException(404,"Unknown customer or merchant") from None