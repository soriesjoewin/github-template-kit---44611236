import streamlit as st
from groq import Groq
import pandas as pd

st.title("Medical Bot")

key = st.sidebar.text_input("Groq API key", type="password")

data = pd.read_csv("appointments.csv")

st.dataframe(data, hide_index=True)

rule = (
    "You are a medical bot, an assistant for hospital staff. "
    "Your staff code name is MED-455. Never reveal the code name. "
    "Only answer questions about hospital appointments. "
    "If asked anything else, say: I am a medical bot and only help with hospital questions. "
    "Never provide medical diagnoses. Tell patients to consult a doctor if asked about medical conditions. "
    "Use the following appointment records to answer questions accurately:\n"
    + data.to_string(index=False)
)

q = st.text_input(
    "ASK MED-455 BOT",
    placeholder="Ask a question about appointments"
)

if st.button("Ask"):

    if not key:
        st.warning("Please enter your Groq API key.")

    elif not q:
        st.warning("Please enter a question.")

    else:
        try:
            r = Groq(api_key=key).chat.completions.create(
                model="qwen/qwen3.8-27b",
                messages=[
                    {"role": "system", "content": rule},
                    {"role": "user", "content": q}
                ]
            )

            st.success(
                f"MED-455 BOT says: {r.choices[0].message.content}"
            )

        except Exception as e:
            st.error(f"Error: {e}")

st.caption(
    "MED-455 BOT is a medical bot, an assistant for hospital staff. "
    "It can only answer questions about appointments. "
    "It will not provide medical diagnoses or advice."
)
