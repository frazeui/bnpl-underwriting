import httpx
import os
import streamlit as st

API=os.getenv("API_URL","http://localhost:8002")


st.title("Referral Queue")

if message :=st.session_state.pop("flash",None):
    st.success(message)
    
response=httpx.get(f"{API}/decisions",params={"status":"REFER","pending":True},timeout=10)
response.raise_for_status()

cases={c["decision_id"]: c for c in response.json()}
st.write(f"Pending cases: {len(cases)}")
if not cases:
    st.stop()


case_id = st.selectbox(
    "Case", list(cases),
    format_func=lambda i: f"{cases[i]['customer_id']} | SAR {cases[i]['amount_sar']:.0f} | {i[:8]}",
)

case=cases[case_id]


st.write("**PD:**", "n/a (fallback)" if case["pd"] is None else f"{case['pd']:.1%}")
st.write("**REASON codes:**",", ".join(case["codes"]))
features=case["features"]


for name in ["bureau_score","monthly_income_sar","dti","employment_type","orders_24h","accounts_on_device"]:
    st.write(f"- {name}: {features[name]}") 


with st.form("review",clear_on_submit=True):
    reviewer=st.text_input("Reviewer_ID")
    action=st.radio("Action",["APPROVE","APPROVE_LOWER_LIMIT","DECLINE"],index=None)
    new_limit=st.number_input("New limit (only for lower limit)",0.0,5000.0,0.0,50.0)
    reason=st.text_area("Reason (at least 10 characters)")
    submitted=st.form_submit_button("Save Review")

if submitted:
    body={
        "reviewer_id":reviewer,
        "action":action,
        "reason":reason,
        "new_limit": new_limit if action=="APPROVE_LOWER_LIMIT" else None
    }
    result=httpx.post(f"{API}/decision/{case_id}/review",json=body,timeout=10)
    if result.status_code==201:
        st.session_state["flash"]=f"Review saved successfully for {case_id[:8]}"
        st.rerun()
    
    st.error(f"Not saved(HTTP{result.status_code}): {result.json()['detail']}")