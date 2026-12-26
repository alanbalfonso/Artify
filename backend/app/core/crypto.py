"""Optional authenticated encryption for persisted OAuth tokens using stdlib only."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

_TOKEN_PREFIX = "enc:v1:"
_NONCE_SIZE = 16
_TAG_SIZE = 32
_PBKDF2_ITERATIONS = 100_000


def _derive_keys(secret: str, nonce: bytes) -> tuple[bytes, bytes]:
    """Derive independent encryption and MAC keys from secret + per-record nonce."""
    material = hashlib.pbkdf2_hmac(
        "sha256",
        secret.encode("utf-8"),
        b"artify-session-v1:" + nonce,
        _PBKDF2_ITERATIONS,
        dklen=64,
    )
    return material[:32], material[32:]


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    """Generate a deterministic SHA-256 CTR keystream."""
    chunks: list[bytes] = []
    counter = 0
    generated = 0
    while generated < length:
        block = hashlib.sha256(enc_key + nonce + counter.to_bytes(8, "big")).digest()
        chunks.append(block)
        generated += len(block)
        counter += 1
    return b"".join(chunks)[:length]


def encrypt_secret(plaintext: str, secret: str) -> str:
    """Encrypt plaintext with Encrypt-then-MAC when secret is set; otherwise return plaintext."""
    if not secret:
        return plaintext

    data = plaintext.encode("utf-8")
    nonce = secrets.token_bytes(_NONCE_SIZE)
    enc_key, mac_key = _derive_keys(secret, nonce)
    stream = _keystream(enc_key, nonce, len(data))
    ciphertext = bytes(a ^ b for a, b in zip(data, stream, strict=True))
    tag = hmac.new(mac_key, nonce + ciphertext, hashlib.sha256).digest()
    encoded = base64.urlsafe_b64encode(nonce + ciphertext + tag).decode("ascii")
    return f"{_TOKEN_PREFIX}{encoded}"


def decrypt_secret(blob: str, secret: str) -> str:
    """Decrypt an enc:v1: blob or return legacy plaintext values unchanged."""
    if not blob.startswith(_TOKEN_PREFIX):
        return blob
    if not secret:
        raise ValueError("SESSION_SECRET es requerido para descifrar sesiones almacenadas.")

    try:
        raw = base64.urlsafe_b64decode(blob[len(_TOKEN_PREFIX) :].encode("ascii"))
    except Exception as exc:
        raise ValueError("Formato de sesión cifrada inválido.") from exc

    if len(raw) < _NONCE_SIZE + _TAG_SIZE:
        raise ValueError("Carga de sesión cifrada truncada.")

    nonce = raw[:_NONCE_SIZE]
    tag = raw[-_TAG_SIZE:]
    ciphertext = raw[_NONCE_SIZE:-_TAG_SIZE]

    enc_key, mac_key = _derive_keys(secret, nonce)
    expected_tag = hmac.new(mac_key, nonce + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("No se pudo verificar la integridad de la sesión cifrada.")

    stream = _keystream(enc_key, nonce, len(ciphertext))
    plaintext = bytes(a ^ b for a, b in zip(ciphertext, stream, strict=True))
    return plaintext.decode("utf-8")
