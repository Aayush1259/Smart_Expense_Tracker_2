"""Compare the high-expense warnings with the first version, which used an Isolation Forest.

The spending is made up by this script, so real spending may give different results.
Run: python scripts/compare_warnings.py
"""
import sys
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed
from sklearn.ensemble import IsolationForest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from expense_tracker.ml import is_unusually_high

# Category: usual amount, how much it varies, how often it happens
SPENDING = {"Housing": (1400, 0.05, 0.03), "Food": (18, 0.6, 0.50), "Transport": (15, 0.5, 0.25),
            "Utilities": (90, 0.25, 0.05), "Shopping": (45, 0.7, 0.17)}


def first_warning(amount, amounts):
    model = IsolationForest(contamination=0.05, random_state=0).fit(amounts.reshape(-1, 1))
    return model.predict([[amount]])[0] == -1


def make_spending(random, count):
    names = random.choice(list(SPENDING), count, p=[s[2] for s in SPENDING.values()])
    return names, np.array([SPENDING[n][0] * np.exp(random.normal(0, SPENDING[n][1])) for n in names])


def one_history(seed, checks=40):
    """One person's 400 expenses, then new normal ones and mistakes 10 times too big."""
    random = np.random.default_rng(seed)
    names, amounts = make_spending(random, 400)
    result = np.zeros(4, dtype=int)
    for _ in range(checks):
        name, amount = (x[0] for x in make_spending(random, 1))
        result[0] += first_warning(amount, np.append(amounts, amount))
        result[1] += is_unusually_high(amount, amounts[names == name])
        name = random.choice(["Food", "Transport", "Utilities", "Shopping"])
        amount = SPENDING[name][0] * 10
        result[2] += first_warning(amount, np.append(amounts, amount))
        result[3] += is_unusually_high(amount, amounts[names == name])
    return result


def main():
    histories, checks = 20, 40
    totals = sum(Parallel(n_jobs=4)(delayed(one_history)(seed, checks) for seed in range(histories)))
    tests = histories * checks
    for when, false_alarms, caught in (("before", totals[0], totals[2]), ("now", totals[1], totals[3])):
        print(f"Warnings {when}: caught {caught} of {tests} mistakes, {false_alarms} false warnings on {tests} normal expenses")


if __name__ == "__main__":
    main()
