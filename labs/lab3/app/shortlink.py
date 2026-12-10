"""Small, testable URL-shortening domain logic (no Azure dependencies)."""

import re
import secrets
import string
from urllib.parse import urlsplit

CODE_PATTERN = re.compile(r"[A-Za-z0-9]{8}\Z")
ALPHABET = string.ascii_letters + string.digits


class InvalidURL(ValueError):
    pass


class DuplicateCode(Exception):
    pass


class LinkNotFound(Exception):
    pass


class StorageBusy(Exception):
    pass


def validate_url(value):
    if not isinstance(value, str):
        raise InvalidURL("Enter a valid http:// or https:// URL.")
    value = value.strip()
    if not value or len(value) > 2048 or any(
        ch.isspace() or ord(ch) < 32 or ord(ch) >= 127 or ch == "\\" for ch in value
    ):
        raise InvalidURL("Use an ASCII URL of at most 2048 characters without spaces.")
    try:
        parsed = urlsplit(value)
        if (parsed.scheme not in ("http", "https") or not parsed.hostname
                or parsed.username is not None or parsed.password is not None):
            raise ValueError()
        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            raise ValueError()
        # Reject malformed hostnames and percent-encoded host tricks.
        if not re.fullmatch(r"[A-Za-z0-9.:-]+", parsed.hostname):
            raise ValueError()
    except ValueError as exc:
        raise InvalidURL("Enter a valid http:// or https:// URL without credentials.") from exc
    return value


def validate_code(code):
    if not isinstance(code, str) or not CODE_PATTERN.fullmatch(code):
        raise LinkNotFound()
    return code


def new_code():
    return "".join(secrets.choice(ALPHABET) for _ in range(8))


def create_link(store, url, code_factory=new_code):
    url = validate_url(url)
    for _ in range(8):
        code = code_factory()
        try:
            store.create(code, url)
            return {"code": code, "url": url, "visits": 0}
        except DuplicateCode:
            continue
    raise StorageBusy()


def get_link(store, code):
    return store.get(validate_code(code))


def follow_link(store, code):
    return store.increment(validate_code(code))
