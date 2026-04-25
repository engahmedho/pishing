from transformers import pipeline

# Tiny model just to verify transformers downloading works
clf = pipeline(
    "sentiment-analysis",
    model="sshleifer/tiny-distilroberta-base"
)

text = "Your account has been suspended. Click here to verify your information."
print(clf(text))
