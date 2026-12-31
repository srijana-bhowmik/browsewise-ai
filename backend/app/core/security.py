"""Local API token shared by the backend and the Streamlit client."""
import secrets
from pathlib import Path

TOKEN_FILE = ".api_token"


def load_or_create_token(data_dir: Path) -> str:
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / TOKEN_FILE
    try:
        # "x" fails if the file exists, so two processes cannot overwrite each other.
        with path.open("x", encoding="utf-8") as handle:
            handle.write(secrets.token_urlsafe(32))
        path.chmod(0o600)  # Limited effect on Windows.
    except FileExistsError:
        pass
    return path.read_text(encoding="utf-8").strip()


def token_matches(supplied: str | None, expected: str) -> bool:
    if not supplied or not expected:
        return False
    return secrets.compare_digest(supplied.encode(), expected.encode())
