"""Rules for shared expenses. All money is in whole cents, so no cent is ever lost."""
from decimal import Decimal, InvalidOperation


def to_cents(text) -> int:
    try:
        cents = Decimal(str(text).strip()) * 100
        if not cents.is_finite() or cents != cents.to_integral_value():
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError(f"'{text}' is not an amount of money.") from None
    return int(cents)


def split_by_weight(total: int, weights: dict) -> dict:
    """Split by any weights. Left-over cents go to the people whose share was rounded down the most."""
    if total <= 0:
        raise ValueError("The amount must be more than zero.")
    if any(w < 0 for w in weights.values()) or sum(weights.values()) <= 0:
        raise ValueError("Choose at least one person to split with.")
    whole = sum(weights.values())
    shares = {name: total * weight // whole for name, weight in weights.items()}
    left = total - sum(shares.values())
    # sorted() keeps the original order for ties, so the result is always the same.
    for name in sorted(weights, key=lambda n: -(total * weights[n] % whole))[:left]:
        shares[name] += 1
    return shares


def split(total: int, how: str, values: dict) -> dict:
    """values: who takes part (equal: 1 or 0), cents (exact), hundredths of a percent (percent) or shares."""
    if how == "exact":
        if any(v < 0 for v in values.values()) or total <= 0:
            raise ValueError("Amounts must not be negative.")
        if sum(values.values()) != total:
            raise ValueError("The amounts must add up to the total.")
        return dict(values)
    if how == "percent" and sum(values.values()) != 10_000:
        raise ValueError("The percentages must add up to 100.")
    return split_by_weight(total, values)


def balances(people, expenses, payments=()) -> dict:
    """Positive: gets money back. Negative: owes money.

    expenses: (who paid, {person: share}). payments: (from, to, cents).
    """
    result = {person: 0 for person in people}
    for paid_by, shares in expenses:
        result[paid_by] += sum(shares.values())
        for person, share in shares.items():
            result[person] -= share
    for payer, receiver, cents in payments:
        result[payer] += cents
        result[receiver] -= cents
    return result


def settle_up(balance: dict) -> list:
    """A short list of payments that clears every debt: (from, to, cents).

    The person who owes most pays the person who is owed most, again and again. For a group
    of n people this never needs more than n - 1 payments.
    """
    owed = {p: b for p, b in balance.items() if b > 0}
    owes = {p: -b for p, b in balance.items() if b < 0}
    payments = []
    while owed and owes:
        payer, receiver = max(owes, key=owes.get), max(owed, key=owed.get)
        cents = min(owes[payer], owed[receiver])
        payments.append((payer, receiver, cents))
        for side, person in ((owes, payer), (owed, receiver)):
            side[person] -= cents
            if not side[person]:
                del side[person]
    return payments
