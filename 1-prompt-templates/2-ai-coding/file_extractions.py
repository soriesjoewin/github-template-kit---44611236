import streamlit as st
import json
import os
from groq import Groq

# Initialize Groq
c = Groq(api_key=os.getenv("Enter the key here"))

st.title("Invoice Information Extractor")

t = st.text_area("Paste a message / invoice / email")

if st.button("Extract"):

    if not t.strip():
        st.warning("Please enter an invoice first!")

    else:
        p = f"""
        Return ONLY valid JSON.
        No markdown, no code fences, no explanation.

        Extract these fields:
        - name: Person being billed
        - invoice_number: Invoice number
        - invoice_date: Invoice date
        - due_date: Payment due date
        - amount: Amount due
        - category: Service or expense category

        If a field is unavailable, return null.

        Invoice:
        {t}
        """

        try:
            with st.spinner("Extracting information..."):

                r = c.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=[
                        {"role": "user", "content": p}
                    ],
                    temperature=0
                )

                response = r.choices[0].message.content

                st.write("Raw AI Response:")
                st.code(response)

                j = json.loads(response)

                st.success("Extraction successful!")
                st.json(j)

        except json.JSONDecodeError:
            st.error("The AI did not return valid JSON.")

        except Exception as e:
            st.error(f"Something went wrong: {e}")