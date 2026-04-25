import os
import re
import joblib
import torch
import torch.nn as nn

BASE_DIR = os.path.dirname(__file__)
MODELS_DIR = os.path.join(BASE_DIR, "models")


# -------- DL model definition --------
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


# -------- Load models once --------
vectorizer = joblib.load(os.path.join(MODELS_DIR, "vectorizer.joblib"))
ml_model = joblib.load(os.path.join(MODELS_DIR, "ml_model.joblib"))
meta = joblib.load(os.path.join(MODELS_DIR, "dl_meta.joblib"))

dl_model = SimpleNN(meta["input_size"])
dl_model.load_state_dict(
    torch.load(os.path.join(MODELS_DIR, "dl_model.pth"), map_location="cpu")
)
dl_model.eval()

softmax = nn.Softmax(dim=1)


def extract_urls(text: str):
    return re.findall(r'https?://[^\s]+|www\.[^\s]+', text)


def analyze_urls(urls):
    suspicious_url_keywords = [
        "login", "verify", "secure", "account", "update",
        "bank", "confirm", "reset", "password", "signin"
    ]

    suspicious_score = 0
    suspicious_urls = []

    for url in urls:
        url_lower = url.lower()

        if any(word in url_lower for word in suspicious_url_keywords):
            suspicious_score += 1
            suspicious_urls.append(url)

        if "@" in url_lower:
            suspicious_score += 1
            suspicious_urls.append(url)

        if url_lower.count("-") >= 2:
            suspicious_score += 1
            suspicious_urls.append(url)

        if url_lower.count(".") > 3:
            suspicious_score += 1
            suspicious_urls.append(url)

    return suspicious_score, suspicious_urls


def predict_phishing(text: str):
    # ML probability
    v = vectorizer.transform([text])
    ml_prob = float(ml_model.predict_proba(v)[0][1])

    # DL probability
    with torch.no_grad():
        x = torch.tensor(v.toarray(), dtype=torch.float32)
        dl_prob = float(softmax(dl_model(x))[0][1].item())

    text_lower = text.lower()

    suspicious_keywords = [
        "verify", "urgent", "suspended", "click here", "password",
        "bank", "account", "login", "confirm", "immediately",
        "security alert", "reset your password", "limited time",
        "update your account", "action required"
    ]

    safe_keywords = [
        "welcome", "update", "new feature", "product update",
        "extension", "browser", "available", "release notes",
        "announcement", "newsletter", "chrome extension"
    ]

    suspicious_hits = sum(1 for word in suspicious_keywords if word in text_lower)
    safe_hits = sum(1 for word in safe_keywords if word in text_lower)

    # URL analysis
    urls = extract_urls(text)
    url_score, suspicious_urls = analyze_urls(urls)

    # Weighted hybrid
    hybrid_prob = (0.8 * ml_prob) + (0.2 * dl_prob)

    # Text indicators
    if suspicious_hits >= 2:
        hybrid_prob += 0.15
    elif suspicious_hits == 1:
        hybrid_prob += 0.07

    if safe_hits >= 2 and suspicious_hits == 0:
        hybrid_prob -= 0.20

    # URL indicators
    if url_score >= 2:
        hybrid_prob += 0.15
    elif url_score == 1:
        hybrid_prob += 0.08

    # Clamp to [0, 1]
    hybrid_prob = max(0.0, min(1.0, hybrid_prob))

    risk_score = int(round(hybrid_prob * 100))

    if hybrid_prob >= 0.80:
        label = "Phishing"
    elif hybrid_prob <= 0.45:
        label = "Legitimate"
    else:
        label = "Suspicious"

    details = {
        "ml_prob": ml_prob,
        "dl_prob": dl_prob,
        "hybrid_prob": float(hybrid_prob),
        "suspicious_keyword_hits": suspicious_hits,
        "safe_keyword_hits": safe_hits,
        "urls_found": urls,
        "url_score": url_score,
        "suspicious_urls": suspicious_urls,
    }

    return label, risk_score, details