import os
import httpx
import streamlit as st

API=os.getenv("API_URL","http://localhost:8002")
HEADLINE={
    "APPROVE": "APPROVED",
    "APPROVE_REDUCED":"Approved with a lower limit",
    "REFER": "Your order is under review",
    "DECLINE":"We cannot approve this order"
}

CUSTOMER_TEXT={
    "R02_ID_NOT_VERIFIED": "Your identity is not verified",
    "R03_PHONE_NOT_VERIFIED": "Your phone number is not verified",
    "RO7_LOW_BUREAU_SCORE": "Your bureau score is too low",
    "R30_EXCEEDS_LIMIT": "The basket is above your avialable limit",
    "R23_CREDIT_HISTORY": "Your credit history affected this decision",
    "R24_AFFORDABILITY": "The amount is high for your income and obligations",
    "R25_EMPLOYMENT_PROFILE": "Your employment profile affected this decision",
}

st.title("BNPL Checkout Simulator")


LIMITS={"pay_in_4": (50.0,2000.0),"pay_in_3": (50.0,3000.0),"installments_6m": (500.0,5000.0)}

customer_id= st.text_input("Customer_id","C0000000")
merchant_id=st.text_input("Merchant ID", "M00000")

plan= st.selectbox("Plan",list(LIMITS))
low,high=LIMITS[plan]

amount=st.number_input(f"Amount (SAR {low:.0f} to {high:.0f})",low,high,low,50.0)



body={"customer_id":customer_id,"merchant_id":merchant_id,"amount_sar":amount,"plan":plan}

if st.button("Pay"):
    try:
        response=httpx.post(f"{API}/decision",json=body,timeout=10)
    
    except httpx.HTTPError as e:
        st.error(f"Decision API is not reachable: {e!r} (URL: {API})")
        st.stop()
    
    if response.status_code !=200:
        st.error(f"HTTP {response.status_code}: {response.text}")
        st.stop()
    
    result=response.json()
    decision=result["decision"]
    show={"DECLINE": st.error,"REFER": st.warning,}.get(decision,st.success)
    show(HEADLINE[decision])
    if decision=="DECLINE":
        reasons=[CUSTOMER_TEXT[c] for c in result["codes"] if c in CUSTOMER_TEXT]
        for text in reasons[:2]:
            st.write(f"- {text}")
    
    elif result["step_up"] and decision !="REFER":
        st.info("One more verification step is needed")
    
    with st.expander("Internal view (demo only)"):
        st.json(result)