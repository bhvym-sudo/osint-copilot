from __future__ import annotations

import ipaddress
import re

from .models import Target


class TargetValidationError(ValueError):
    """Raised when a target is malformed or unsafe for the collection workflow."""


_DOMAIN_LABEL = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")


def _validate_ip(raw: str, allow_non_public: bool) -> Target | None:
    try:
        address = ipaddress.ip_address(raw)
    except ValueError:
        return None

    unsafe = (
        not address.is_global
        or address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
    )
    if not allow_non_public and unsafe:
        raise TargetValidationError(
            "Only public IP addresses are accepted. Private, loopback, link-local, "
            "reserved, multicast, and unspecified addresses are blocked."
        )
    return Target(original=raw, canonical=address.compressed, target_type="ip")


def validate_target(value: str, *, allow_non_public: bool = False) -> Target:
    raw = value.strip()
    if not raw:
        raise TargetValidationError("Enter a domain name or public IP address.")
    if len(raw) > 253:
        raise TargetValidationError("The target is longer than 253 characters.")
    if any(token in raw for token in ("/", "?", "#", "@")) or "://" in raw:
        raise TargetValidationError("Enter only a domain or IP address, not a URL or path.")

    ip_target = _validate_ip(raw, allow_non_public)
    if ip_target:
        return ip_target

    try:
        canonical = raw.rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError as exc:
        raise TargetValidationError("The internationalized domain name is invalid.") from exc

    labels = canonical.split(".")
    if len(labels) < 2:
        raise TargetValidationError("A fully qualified domain name is required.")
    if not all(_DOMAIN_LABEL.fullmatch(label) for label in labels):
        raise TargetValidationError("The domain contains an invalid label.")
    if labels[-1].isdigit() or len(labels[-1]) < 2:
        raise TargetValidationError("The top-level domain is invalid.")

    return Target(original=raw, canonical=canonical, target_type="domain")

