# Somewhat Secure KV Store
# Might protect you against a sack of rice falling over in china. Or not. No guarantees No warranties no batteries
from __future__ import annotations

import base64
import json
import os
import tempfile
from pathlib import Path
from threading import RLock
from typing import Callable, TypeVar

from argon2.low_level import Type, hash_secret_raw
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


T = TypeVar("T")

VERSION = 1

# Argon2id settings: 64 MiB, 3 iterations, 1 lane.
# TODO(deployment) adjust settings for production deployment
ARGON_TIME = 3
ARGON_MEMORY_KIB = 65536
ARGON_PARALLELISM = 1

SALT_BYTES = 16
KEY_BYTES = 32
NONCE_BYTES = 12
VERIFIER = b"secure-kv-password-check-v1" # TODO(security) change this to a secure passphrase when testing is complete

# Defensive limits for this JSON-file implementation.
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_VALUE_BYTES = 1024 * 1024


class VaultError(Exception):
    """Base exception for vault errors."""


class InvalidPasswordOrData(VaultError):
    """Password is wrong or authenticated data is invalid."""


class KeyNotFound(VaultError):
    """Requested key does not exist."""


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(value: str) -> bytes:
    if not isinstance(value, str):
        raise VaultError("Invalid vault format")
    try:
        return base64.b64decode(value, validate=True)
    except Exception as exc:
        raise VaultError("Invalid vault format") from exc


def _derive_key(password: str, salt: bytes) -> bytearray:
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string")

    # UTF-8 encoding creates an immutable bytes object in Python.
    raw = password.encode("utf-8")
    key = hash_secret_raw(
        secret=raw,
        salt=salt,
        time_cost=ARGON_TIME,
        memory_cost=ARGON_MEMORY_KIB,
        parallelism=ARGON_PARALLELISM,
        hash_len=KEY_BYTES,
        type=Type.ID,
    )
    return bytearray(key)


def _aad(key_name: str) -> bytes:
    # Bind each ciphertext to its logical key and format version.
    return (
        b"secure-kv\x00"
        + str(VERSION).encode("ascii")
        + b"\x00"
        + key_name.encode("utf-8")
    )


class SecureKV:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        # Protect threads sharing this instance. This is NOT
        # a cross-process lock.
        self._lock = RLock()

    @classmethod
    def create(
        cls, path: str | Path, password: str
    ) -> "SecureKV":
        vault = cls(path)

        vault.path.parent.mkdir(parents=True, exist_ok=True)

        if vault.path.exists():
            raise FileExistsError(vault.path)

        salt = os.urandom(SALT_BYTES)
        key = _derive_key(password, salt)

        try:
            aes = AESGCM(bytes(key))

            verifier_nonce = os.urandom(NONCE_BYTES)
            verifier_ct = aes.encrypt(
                verifier_nonce,
                VERIFIER,
                b"secure-kv-verifier-v1",
            )

            data = {
                "version": VERSION,
                "kdf": {
                    "name": "argon2id",
                    "time": ARGON_TIME,
                    "memory_kib": ARGON_MEMORY_KIB,
                    "parallelism": ARGON_PARALLELISM,
                },
                "salt": _b64(salt),
                "verifier": {
                    "nonce": _b64(verifier_nonce),
                    "ciphertext": _b64(verifier_ct),
                },
                "entries": {},
            }

            vault._write_atomic(data)
        finally:
            key[:] = b"\x00" * len(key)

        return vault

    def _read(self) -> dict:
        try:
            size = self.path.stat().st_size
            if size > MAX_FILE_BYTES:
                raise VaultError("Vault exceeds size limit")

            raw = self.path.read_bytes()
            data = json.loads(raw)

            if (
                not isinstance(data, dict)
                or data.get("version") != VERSION
                or not isinstance(data.get("entries"), dict)
                or not isinstance(data.get("kdf"), dict)
                or data["kdf"] != {
                    "name": "argon2id",
                    "time": ARGON_TIME,
                    "memory_kib": ARGON_MEMORY_KIB,
                    "parallelism": ARGON_PARALLELISM,
                }
            ):
                raise VaultError("Unsupported or invalid vault format")

            # Validate the basic encoding of the salt.
            if len(_unb64(data["salt"])) != SALT_BYTES:
                raise VaultError("Invalid vault salt")

            return data
        except VaultError:
            raise
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise VaultError("Cannot read vault") from exc

    def _write_atomic(self, data: dict) -> None:
        """Write ciphertext to a temporary file, then replace the vault."""
        encoded = json.dumps(
            data, separators=(",", ":"), sort_keys=True
        ).encode("utf-8")

        if len(encoded) > MAX_FILE_BYTES:
            raise VaultError("Vault exceeds size limit")

        fd = None
        temp_name = None

        try:
            fd, temp_name = tempfile.mkstemp(
                prefix=".secure-kv-",
                suffix=".tmp",
                dir=self.path.parent,
            )

            try:
                if os.name == "posix":
                    os.fchmod(fd, 0o600)

                with os.fdopen(fd, "wb") as file:
                    fd = None
                    file.write(encoded)
                    file.flush()
                    os.fsync(file.fileno())

                os.replace(temp_name, self.path)
                temp_name = None

                # Best-effort directory-entry durability on POSIX.
                if os.name == "posix":
                    dir_fd = os.open(self.path.parent, os.O_RDONLY)
                    try:
                        os.fsync(dir_fd)
                    finally:
                        os.close(dir_fd)

            finally:
                if fd is not None:
                    os.close(fd)

        finally:
            if temp_name is not None:
                try:
                    os.unlink(temp_name)
                except FileNotFoundError:
                    pass

    def _unlock(self, data: dict, password: str) -> bytearray:
        """Derive a temporary key and verify the password."""
        key = _derive_key(password, _unb64(data["salt"]))

        try:
            verifier = data["verifier"]
            AESGCM(bytes(key)).decrypt(
                _unb64(verifier["nonce"]),
                _unb64(verifier["ciphertext"]),
                b"secure-kv-verifier-v1",
            )
        except (InvalidTag, KeyError, TypeError, ValueError) as exc:
            key[:] = b"\x00" * len(key)
            raise InvalidPasswordOrData(
                "Wrong password or invalid vault data"
            ) from exc

        return key

    def set(self, name: str, value: str, password: str) -> None:
        """Encrypt and persist one value."""
        if not isinstance(name, str) or not name:
            raise ValueError("Key name must be a non-empty string")
        if not isinstance(value, str):
            raise TypeError("Value must be a string")

        plaintext = value.encode("utf-8")
        if len(plaintext) > MAX_VALUE_BYTES:
            raise ValueError("Value exceeds size limit")

        with self._lock:
            data = self._read()
            key = self._unlock(data, password)

            try:
                nonce = os.urandom(NONCE_BYTES)
                ciphertext = AESGCM(bytes(key)).encrypt(
                    nonce, plaintext, _aad(name)
                )

                data["entries"][name] = {
                    "nonce": _b64(nonce),
                    "ciphertext": _b64(ciphertext),
                }

                self._write_atomic(data)
            finally:
                key[:] = b"\x00" * len(key)

    def with_value(
        self,
        name: str,
        password: str,
        callback: Callable[[str], T],
    ) -> T:
        """
        Decrypt exactly one entry, pass it to callback, then
        release local references and clear a mutable copy.
        """
        with self._lock:
            data = self._read()

            entry = data["entries"].get(name)
            if entry is None:
                raise KeyNotFound(name)

            key = self._unlock(data, password)
            plaintext = None
            buffer = None

            try:
                try:
                    plaintext = AESGCM(bytes(key)).decrypt(
                        _unb64(entry["nonce"]),
                        _unb64(entry["ciphertext"]),
                        _aad(name),
                    )
                except (InvalidTag, KeyError, TypeError, ValueError) as exc:
                    raise InvalidPasswordOrData(
                        "Wrong password or invalid vault data"
                    ) from exc

                if len(plaintext) > MAX_VALUE_BYTES:
                    raise VaultError("Decrypted value exceeds size limit")

                # UTF-8 decoding creates an immutable Python string.
                value = plaintext.decode("utf-8")

                # Callback runs while this instance's lock is held.
                return callback(value)

            finally:
                # Best-effort cleanup only: Python and the crypto
                # backend may have made other immutable copies.
                key[:] = b"\x00" * len(key)

                if plaintext is not None:
                    buffer = bytearray(plaintext)
                    buffer[:] = b"\x00" * len(buffer)

                value = None
                plaintext = None
                buffer = None

    def get(self, name: str, password: str) -> str:
        """
        Convenience API. The returned string remains in the
        caller's memory after this method returns.
        """
        return self.with_value(name, password, lambda value: value)
