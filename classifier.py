
import joblib

model = joblib.load("ml/model.pkl")


def classify_document(text):

    if not text or len(text.strip()) < 20:
        return {
            "category": "Other",
            "confidence": None
        }

    probabilities = model.predict_proba([text])[0]

    best_index = probabilities.argmax()

    category = model.classes_[best_index]
    confidence = probabilities[best_index]

    return {
        "category": category,
        "confidence": round(float(confidence) * 100, 2)
    }
