"""Reject factual text containing numbers that are not in the analytics."""
import re

NUMBER = re.compile(r"(?<![\w.])\d+(?:,\d{3})*(?:\.\d+)?")


def numbers_in(value) -> set[float]:
    if isinstance(value, bool) or value is None:
        return set()
    if isinstance(value, (int, float)):
        return {abs(float(value))}
    if isinstance(value, str):
        return {float(n.replace(",", "")) for n in NUMBER.findall(value)}
    items = value.values() if isinstance(value, dict) else value
    return set().union(*(numbers_in(v) for v in items)) if items else set()


def ungrounded_numbers(text: str, context: dict) -> list[float]:
    """This checks that numbers exist, not that they are attached to the right thing."""
    allowed = numbers_in(context)
    claimed = numbers_in(re.sub(r"site_\d+", "", text))
    return sorted(n for n in claimed if not any(abs(n - a) <= 0.5 for a in allowed))
