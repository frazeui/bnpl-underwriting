import os
import httpx
import pandas as pd
import streamlit as st


API=os.getenv("API_URL","http://localhost:8002")

st.title("Risk Dashboard")
response=httpx.get(f"{API}/decisions",params={"limit":500},timeout=10)
response.raise_for_status()

df=pd.DataFrame(response.json())
if df.empty:
    st.info("No decisions yet")
    st.stop()
    
st.caption(f"Last {len(df)} decisions request")
a,b,c=st.columns(3)
a.metric("Approval rate",f"{df['decision'].str.startswith('APPROVE').mean():.0%}")
b.metric("Referred",int((df['decision']=="REFER").sum()))
c.metric("p95 latency",f"{df['latency_ms'].quantile(0.95):.0f}ms")

st.subheader("Decisions")
st.bar_chart(df['decision'].value_counts())
st.subheader("Top reason codes")
st.bar_chart(df['codes'].explode().value_counts().head(8))