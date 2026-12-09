"""Encrypted, self-contained tokens, so remote mode needs no database.

Every client id, authorization code and token is an AES-GCM sealed JSON blob. The ``purpose``
is bound as associated data, so a code can never be replayed as a token or a client id.
"""

import base64
import json
import os
import time
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

NONCE = 12


class Sealer:
    """Seal and open small JSON payloads with one 256-bit key."""

    def __init__(self, key: bytes) -> None:
        """Use ``key`` (32 bytes) for every seal."""
        self._aead = AESGCM(key)

    def seal(self, purpose: str, payload: dict[str, Any], ttl: int | None = None) -> str:
        """Return an opaque URL-safe string; it stops opening after ``ttl`` seconds."""
        body = {**payload, "exp": int(time.time()) + ttl if ttl else None}
        nonce = os.urandom(NONCE)
        sealed = self._aead.encrypt(nonce, json.dumps(body).encode(), purpose.encode())
        return base64.urlsafe_b64encode(nonce + sealed).rstrip(b"=").decode()

    def open(self, purpose: str, token: str) -> dict[str, Any] | None:
        """Return the payload, or None if forged, for another purpose, or expired."""
        try:
            raw = base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))
            plain = self._aead.decrypt(raw[:NONCE], raw[NONCE:], purpose.encode())
        except (ValueError, InvalidTag):
            return None
        body: dict[str, Any] = json.loads(plain)
        exp = body.pop("exp")
        return None if exp is not None and exp < time.time() else body
