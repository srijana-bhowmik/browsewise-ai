"""Category taxonomy and the rule layer."""
PRODUCTIVE = {"Programming", "Learning", "Productivity"}
DISTRACTING = {"Social Media", "Entertainment", "Shopping"}
NEUTRAL = {"Communication", "Search", "News"}
CATEGORIES = sorted(PRODUCTIVE | DISTRACTING | NEUTRAL) + ["Sensitive", "Unknown"]

# Never sent to an LLM. Extend this list for your own needs.
SENSITIVE_HINTS = ("health", "clinic", "hospital", "pharma", "therapy", "bank", "loan",
                   "porn", "xxx", "dating", "tinder", "netbanking", "insurance")


def group_of(category: str) -> str:
    if category in PRODUCTIVE:
        return "productive"
    if category in DISTRACTING:
        return "distracting"
    return "neutral" if category in NEUTRAL else "unknown"


def matching_suffix(domain: str, table: dict[str, str]) -> str | None:
    """Look up mail.google.com, then google.com."""
    parts = domain.split(".")
    for start in range(len(parts) - 1):
        hit = table.get(".".join(parts[start:]))
        if hit:
            return hit
    return None
