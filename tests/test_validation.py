from __future__ import annotations

import pytest

from osint_copilot.validation import TargetValidationError, validate_target


@pytest.mark.parametrize(
    ("raw", "canonical", "kind"),
    [
        ("example.com", "example.com", "domain"),
        (" EXAMPLE.COM. ", "example.com", "domain"),
        ("bücher.de", "xn--bcher-kva.de", "domain"),
        ("8.8.8.8", "8.8.8.8", "ip"),
        ("2606:4700:4700::1111", "2606:4700:4700::1111", "ip"),
    ],
)
def test_valid_targets(raw: str, canonical: str, kind: str) -> None:
    target = validate_target(raw)
    assert target.canonical == canonical
    assert target.target_type == kind


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "localhost",
        "https://example.com/path",
        "example..com",
        "-bad.example",
        "192.168.1.10",
        "127.0.0.1",
        "169.254.169.254",
        "224.0.0.1",
        "example.com?x=1",
    ],
)
def test_invalid_or_unsafe_targets(raw: str) -> None:
    with pytest.raises(TargetValidationError):
        validate_target(raw)


def test_non_public_address_can_only_be_enabled_explicitly() -> None:
    target = validate_target("192.0.2.10", allow_non_public=True)
    assert target.target_type == "ip"

