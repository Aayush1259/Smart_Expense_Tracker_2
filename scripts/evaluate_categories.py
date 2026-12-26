"""Test the category model on stores it has never seen.

Run: python scripts/evaluate_categories.py
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GroupShuffleSplit
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from expense_tracker.categories import DATA_FILE, EVERYDAY_WORDS, MIN_CONFIDENCE, new_model

# Words that say how something was paid, not where.
PAYMENT_WORDS = set(
    "pp pypl tst paypal preapproved payment bill user express checkout web ppd purchase authorized "
    "card pos debit recurring the online inc llc ach pmt autopay visa www com from".split()
)


# The 10 lines the first version of this app learned from, with its Naive Bayes model.
FIRST_VERSION = {
    "Food": "lunch restaurant food dinner", "Transport": "uber taxi bus transport",
    "Housing": "rent apartment housing", "Utilities": "electricity water utilities",
    "Entertainment": "movie cinema entertainment", "Healthcare": "doctor hospital healthcare",
    "Education": "books school education", "Shopping": "shopping mall clothes",
    "Insurance": "insurance policy", "Other": "miscellaneous",
}


def store(line):
    words = [w for w in re.findall(r"[a-z]{3,}", line.lower()) if w not in PAYMENT_WORDS]
    return words[0] if words else line.lower()


def main():
    data = pd.read_csv(DATA_FILE)
    data["store"] = data["description"].map(store)
    words = [(w, c) for c, text in EVERYDAY_WORDS.items() for w in text.split()]
    words = pd.DataFrame(words, columns=["description", "category"])
    first = make_pipeline(TfidfVectorizer(), MultinomialNB()).fit(list(FIRST_VERSION.values()), list(FIRST_VERSION))
    rows = []
    splits = GroupShuffleSplit(n_splits=5, test_size=0.2, random_state=0)
    for train_index, test_index in splits.split(data, groups=data["store"]):
        train, test = data.iloc[train_index], data.iloc[test_index]
        assert not set(train["store"]) & set(test["store"])
        both = pd.concat([train[["description", "category"]], words])
        model = new_model().fit(both["description"], both["category"])
        chances = model.predict_proba(test["description"])
        right = model.classes_[chances.argmax(axis=1)] == test["category"].to_numpy()
        sure = chances.max(axis=1) >= MIN_CONFIDENCE
        first_right = first.predict(test["description"]) == test["category"]
        rows.append([right.mean(), first_right.mean(), sure.mean(), right[sure].mean()])
    print(f"{len(data)} lines, {data['store'].nunique()} stores, 5 different splits")
    names = ["Right on new stores", "First version, same lines", "How often it is sure enough", "Right when it is sure"]
    for name, values in zip(names, np.array(rows).T * 100):
        print(f"{name:30} average {values.mean():5.1f}%   lowest {values.min():5.1f}%   highest {values.max():5.1f}%")


if __name__ == "__main__":
    main()
