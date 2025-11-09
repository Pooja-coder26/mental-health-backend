from typing import Tuple

# Option 1: Use Hugging Face transformers if installed and model available
# from transformers import pipeline
# sentiment_pipe = pipeline("sentiment-analysis")
# emotion_pipe = pipeline("text-classification", model="nateraw/bert-base-uncased-emotion")

# def analyze_text(text: str) -> Tuple[str, str]:
#     s = sentiment_pipe(text)[0]  # e.g. {'label':'POSITIVE','score':0.99}
#     e = emotion_pipe(text)[0]    # e.g. {'label':'joy','score':0.8}
#     return s["label"], e["label"]

# Option 2: Lightweight rule-based fallback (works offline)
def analyze_text(text: str):
    t = text.lower()
    # quick sentiment heuristics
    positive_words = ["good", "happy", "great", "ok", "fine", "better", "love"]
    negative_words = ["sad", "bad", "depressed", "angry", "hate", "terrible", "anxious"]

    if any(w in t for w in negative_words):
        sentiment = "NEGATIVE"
    elif any(w in t for w in positive_words):
        sentiment = "POSITIVE"
    else:
        sentiment = "NEUTRAL"

    # rough emotion detection
    if "sad" in t or "depress" in t:
        emotion = "sadness"
    elif "angry" in t or "hate" in t:
        emotion = "anger"
    elif "anxious" in t or "anxiety" in t:
        emotion = "fear"
    elif "happy" in t or "joy" in t or "love" in t:
        emotion = "joy"
    else:
        emotion = "neutral"

    return sentiment, emotion


# ✅ Add this at the end — for quick testing
if __name__ == "__main__":
    # Simple manual tests (won't run when used by FastAPI)
    tests = [
        "I am feeling great today!",
        "I am very sad and depressed.",
        "I hate everything right now.",
        "I'm anxious about my exams.",
        "I am okay, just neutral."
    ]
    for text in tests:
        sentiment, emotion = analyze_text(text)
        print(f"Input: {text}\n→ Sentiment: {sentiment}, Emotion: {emotion}\n")
