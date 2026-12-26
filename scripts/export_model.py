"""Write the trained category model to docs/model.json, so the web app uses the same model as Python.

Run: python scripts/export_model.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from expense_tracker.categories import MIN_CONFIDENCE, load_model, training_data


def main():
    model = load_model()
    features, classifier = model.steps[0][1], model.steps[1][1]
    (_, words), (_, letters) = features.transformer_list
    result = {"classes": list(classifier.classes_), "minConfidence": MIN_CONFIDENCE,
              "intercept": [round(float(x), 4) for x in classifier.intercept_]}
    start = 0
    for name, part in (("words", words), ("letters", letters)):
        terms = part.get_feature_names_out()
        weights = classifier.coef_[:, start:start + len(terms)].T
        start += len(terms)
        result[name] = {term: [round(float(idf), 3), *(round(float(w), 2) for w in row)]
                        for term, idf, row in zip(terms, part.idf_, weights)}
    (ROOT / "docs" / "model.json").write_text(json.dumps(result, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")

    # Lines the tests use to check that the browser gives the same answers as Python.
    lines = training_data()["description"].sample(150, random_state=1).tolist()
    lines += ["uber ride", "Cafe  Pizza!", "zzqx", "a", "rent", "Lunch with Mia"]
    chances = model.predict_proba(lines)
    cases = [{"text": t, "category": str(classifier.classes_[c.argmax()]), "chance": round(float(c.max()), 3)}
             for t, c in zip(lines, chances)]
    (ROOT / "tests" / "model_cases.json").write_text(json.dumps(cases, indent=0, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
