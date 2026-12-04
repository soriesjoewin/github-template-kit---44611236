import streamlit as st
from groq import Groq
st.title("Image classifier")
key = st.sidebar.text_input("Groq API key", type="password")
img = st.file_uploader("Upload an image", type=["jpg", "jpeg", "png"])
if img and key:
    st.image(img, width = 300)
    url = f"data: {img.type};base64,{base64.b64encode(img.getvalue()).decode()}"
    r = Groq(api_key = key).chat.completions.create(model = "meta-llama/llama-4-scout-17b-16e-insruct", 
        messages = [{"role": "user", "content": [{"type": "text", "text": "What is in this image? 2 lines."}, 
                                                {"type": "image_url", "image_url": {"url": url}}]}])
st.success(r.choices[0].message.content)