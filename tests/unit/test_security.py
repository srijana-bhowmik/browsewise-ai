from app.core.security import load_or_create_token, token_matches


def test_token_is_created_once(tmp_path):
    first = load_or_create_token(tmp_path)
    assert len(first) >= 32
    assert load_or_create_token(tmp_path) == first


def test_token_matching():
    assert token_matches("abc", "abc")
    assert not token_matches("abd", "abc")
    assert not token_matches(None, "abc")
    assert not token_matches("", "")
