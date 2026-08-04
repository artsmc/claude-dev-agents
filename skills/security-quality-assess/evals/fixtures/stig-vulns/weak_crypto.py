"""Synthetic STIG fixture: weak cryptography.

THIS FILE CONTAINS INTENTIONALLY VULNERABLE CODE FOR TESTING PURPOSES.
Placeholder values only; no real secrets or credentials.

Expected findings:
  - weak-hash (MD5 used for password hashing)
  - weak-cipher (DES in ECB mode)
  - hardcoded-iv (static initialization vector)
  - insecure-random (non-cryptographic RNG for security tokens)
"""

import hashlib
import random
import string
from Crypto.Cipher import DES  # pycryptodome, used insecurely below


# VULN: MD5 for password hashing (fast, broken, unsalted)
def hash_password(password: str) -> str:
    return hashlib.md5(password.encode()).hexdigest()


# VULN: DES cipher in ECB mode with a hardcoded key and IV
STATIC_KEY = b"8bytekey"          # placeholder-not-real
STATIC_IV = b"00000000"           # VULN: hardcoded IV


def encrypt_record(plaintext: bytes) -> bytes:
    # DES is a broken 56-bit cipher; ECB leaks structure
    cipher = DES.new(STATIC_KEY, DES.MODE_ECB)
    pad = 8 - (len(plaintext) % 8)
    return cipher.encrypt(plaintext + bytes([pad]) * pad)


# VULN: insecure random used to mint security-sensitive tokens
def generate_session_token(length: int = 32) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(random.choice(alphabet) for _ in range(length))


# VULN: SHA1 (deprecated) used to sign API payloads
def sign_payload(payload: str, secret: str = "example-secret-not-real") -> str:
    return hashlib.sha1((secret + payload).encode()).hexdigest()


if __name__ == "__main__":
    print(hash_password("hunter2"))
    print(generate_session_token())
