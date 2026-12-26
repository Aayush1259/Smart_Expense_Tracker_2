"""Suggests a category for an expense from its description."""
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union

from .paths import data_dir

DATA_FILE = Path(__file__).resolve().parent / "training" / "transactions.csv"
MIN_CONFIDENCE = 0.5

# Bank lines are mostly store names, so these add the plain words people type.
EVERYDAY_WORDS = {
    "Food": "lunch dinner breakfast restaurant food groceries pizza coffee snacks milk vegetables",
    "Transport": "uber taxi bus train flight fuel petrol gas parking metro ticket",
    "Housing": "rent apartment house mortgage deposit furniture repairs",
    "Utilities": "electricity water internet phone bill recharge heating",
    "Entertainment": "movie cinema concert game netflix music party",
    "Healthcare": "doctor hospital medicine pharmacy dentist checkup",
    "Education": "books school college tuition course exam stationery",
    "Shopping": "clothes shoes mall shopping perfume electronics gift",
    "Insurance": "insurance policy premium",
    "Other": "miscellaneous other donation",
}

CATEGORIES = list(EVERYDAY_WORDS)


def training_data():
    lines = pd.read_csv(DATA_FILE)
    words = [(word, category) for category, text in EVERYDAY_WORDS.items() for word in text.split()]
    return pd.concat([lines, pd.DataFrame(words, columns=lines.columns)], ignore_index=True)


def new_model():
    """Whole words catch known stores. Groups of letters help with stores the model has not seen."""
    features = make_union(
        TfidfVectorizer(sublinear_tf=True),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4), min_df=3, max_features=20000, sublinear_tf=True),
    )
    return make_pipeline(features, LogisticRegression(C=5, max_iter=300))


@lru_cache(maxsize=1)
def load_model():
    """Train once, save the model in the data folder, and keep it in memory."""
    model_file = data_dir() / f"category_model_{sklearn.__version__}.joblib"
    if model_file.exists() and model_file.stat().st_mtime > max(
        DATA_FILE.stat().st_mtime, Path(__file__).stat().st_mtime
    ):
        return joblib.load(model_file)
    data = training_data()
    model = new_model().fit(data["description"], data["category"])
    joblib.dump(model, model_file)
    return model


def category_chances(description):
    """Return {category: chance}, or an empty dict when there is no text."""
    if not description or not description.strip():
        return {}
    model = load_model()
    return {str(name): float(chance) for name, chance in zip(model.classes_, model.predict_proba([description])[0])}


def suggest_category(description):
    """Return a category, or None when the model is not sure enough."""
    chances = category_chances(description)
    best = max(chances, key=chances.get, default=None)
    return best if best and chances[best] >= MIN_CONFIDENCE else None
