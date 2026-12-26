import json
import random
from pathlib import Path

import pytest

from expense_tracker.splitting import balances, settle_up, split, to_cents

# The web app is tested with the same file.
CASES = json.loads((Path(__file__).parent / "split_cases.json").read_text())


def test_shared_cases():
    for case in CASES["split"]:
        assert split(case["total"], case["how"], case["values"]) == case["shares"]
    for case in CASES["refused"]:
        with pytest.raises(ValueError):
            split(case["total"], case["how"], case["values"])
    for case in CASES["settle"]:
        assert [list(p) for p in settle_up(case["balances"])] == case["payments"]


def test_money():
    assert to_cents("19.99") == 1999
    for text in ("", "abc", "1.999", "nan", "inf"):
        with pytest.raises(ValueError):
            to_cents(text)


def test_random_groups_always_settle():
    """1,000 random groups: no cent is lost, and n people never need more than n - 1 payments."""
    r = random.Random(0)
    for _ in range(1000):
        people = [f"P{i}" for i in range(r.randint(2, 8))]
        expenses = []
        for _ in range(r.randint(1, 15)):
            total = r.randint(1, 50_000)
            shares = split(total, "shares", {p: r.randint(0, 3) for p in people} | {people[0]: 1})
            assert sum(shares.values()) == total
            expenses.append((r.choice(people), shares))
        before = balances(people, expenses)
        assert sum(before.values()) == 0
        payments = settle_up(before)
        assert len(payments) < len(people)
        assert set(balances(people, expenses, payments).values()) == {0}
