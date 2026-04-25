from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# Sample emails
emails = [
    "Your account has been suspended. Click here to verify.",
    "Please review the attached document for your meeting.",
    "Urgent! Update your password immediately.",
    "Let's schedule a meeting tomorrow."
]

labels = [1, 0, 1, 0]  # 1 = Phishing, 0 = Legitimate

# Convert text to features
vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(emails)

# Train model
model = LogisticRegression()
model.fit(X, labels)

# Test prediction
test_email = ["Confirm your account information now."]
test_vector = vectorizer.transform(test_email)

prediction = model.predict(test_vector)

print("Prediction:", "Phishing" if prediction[0] == 1 else "Legitimate")
