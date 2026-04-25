import os
import joblib
import torch
import torch.nn as nn
import torch.optim as optim
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# ----------------------------
# 1) Demo dataset (تقدرين تبدلينه لاحقًا ببيانات حقيقية)
# ----------------------------
texts = [
    "Your account has been suspended. Click here to verify.",
    "Please review the attached document for your meeting.",
    "Urgent! Update your password immediately.",
    "Let's schedule a meeting tomorrow.",
    "Confirm your account information now.",
    "Invoice attached, please check and confirm.",
]
labels = [1, 0, 1, 0, 1, 0]  # 1=phishing, 0=legit

# ----------------------------
# 2) TF-IDF
# ----------------------------
vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(texts)

# ----------------------------
# 3) ML Model (Logistic Regression)
# ----------------------------
ml_model = LogisticRegression(max_iter=1000)
ml_model.fit(X, labels)

# ----------------------------
# 4) DL Model (Simple NN) على نفس features
# ----------------------------
class SimpleNN(nn.Module):
    def __init__(self, input_size):
        super().__init__()
        self.fc1 = nn.Linear(input_size, 64)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(64, 2)

    def forward(self, x):
        x = self.fc1(x)
        x = self.relu(x)
        return self.fc2(x)

input_size = X.shape[1]
dl_model = SimpleNN(input_size)

criterion = nn.CrossEntropyLoss()
optimizer = optim.Adam(dl_model.parameters(), lr=0.01)

X_tensor = torch.tensor(X.toarray(), dtype=torch.float32)
y_tensor = torch.tensor(labels, dtype=torch.long)

dl_model.train()
for epoch in range(80):
    optimizer.zero_grad()
    outputs = dl_model(X_tensor)
    loss = criterion(outputs, y_tensor)
    loss.backward()
    optimizer.step()

# ----------------------------
# 5) Save everything
# ----------------------------
os.makedirs("app/models", exist_ok=True)

joblib.dump(vectorizer, "app/models/vectorizer.joblib")
joblib.dump(ml_model, "app/models/ml_model.joblib")
torch.save(dl_model.state_dict(), "app/models/dl_model.pth")
joblib.dump({"input_size": input_size}, "app/models/dl_meta.joblib")

print("Saved: vectorizer, ml_model, dl_model into app/models/")
