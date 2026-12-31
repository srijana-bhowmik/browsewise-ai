"""The only path data takes towards an LLM: aliasing and masking."""
import re

PATTERNS = [
    (re.compile(r"https?://\S+"), "[url]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
    (re.compile(r"\b\d{6,}\b"), "[number]"),
]
DOMAIN_LIKE = re.compile(r"\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b", re.I)


class Pseudonymiser:
    def __init__(self, domains: list[str], sensitive: set[str] = frozenset()):
        self.sensitive = set(sensitive)
        visible = [d for d in domains if d not in self.sensitive]
        self.alias = {d: f"site_{i}" for i, d in enumerate(visible, 1)}
        self.real = {a: d for d, a in self.alias.items()}

    @staticmethod
    def _swap(text: str, domain: str, replacement: str) -> str:
        """Match whole domains only, so x.com does not match inside dropbox.com."""
        return re.sub(rf"(?<![\w.-])(?:www\.)?{re.escape(domain)}(?![\w-])", replacement, text, flags=re.I)

    def mask(self, text: str) -> str:
        for pattern, replacement in PATTERNS:
            text = pattern.sub(replacement, text)
        for domain in sorted(self.sensitive, key=len, reverse=True):
            text = self._swap(text, domain, "[private site]")
        for domain, alias in sorted(self.alias.items(), key=lambda kv: len(kv[0]), reverse=True):
            text = self._swap(text, domain, alias)
        return DOMAIN_LIKE.sub("[domain]", text)

    def restore(self, text: str) -> str:
        return re.sub(r"site_\d+", lambda m: self.real.get(m.group(), m.group()), text)
