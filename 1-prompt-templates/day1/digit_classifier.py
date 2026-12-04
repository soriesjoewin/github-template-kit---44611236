import streamlit as st
from sklearn.neural_network import MLPClassifier
from sklearn.datasets import load_digits

# 1. Load the dataset
X, y = load_digits(return_X_y=True)

# 2. Train the model
model = MLPClassifier(max_iter=500, random_state=42)
model.fit(X[:1500], y[:1500])

# 3. Calculate accuracy
accuracy = model.score(X[1500:], y[1500:])

# 4. Streamlit interface
st.title("Handwritten Digit Classification")

st.metric("Model Accuracy", f"{accuracy * 100:.2f}%")

# 5. Display dataset information
st.write("Dataset Information")
st.write("Total Images:", len(X))
st.write("Training Images:", len(X[:1500]))
st.write("Testing Images:", len(X[1500:]))

# 6. Display sample predictions
st.subheader("Sample Predictions")

predictions = model.predict(X[1500:1510])

for i, prediction in enumerate(predictions):
    st.write(f"Actual: {y[1500+i]} | Predicted: {prediction}")
