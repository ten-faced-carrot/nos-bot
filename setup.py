"""
Important clarification: The combination of Argon2id (+ AES) + AES is considered "Secure" and "Quantum safe" for now, but we don't want to play with fire.
This might still be subject to SNDL Attacks, so don't pass aroudn the vault and DEFINITELY put the Password into a space you WILL find it again, because not even I can recover this if we all lose the password

And if the combination ever turns out to NOT be quantum safe, we should all start praying to a deity of our choice.
"""
from getpass import getpass
from utils.secure_kv import SecureKV
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import base64
import os
import math
import re
import string

COMMON_PASSWORDS = {
    "password", "123456", "123456789", "qwerty", "abc123",
    "password1", "admin", "letmein", "welcome", "iloveyou",
    "12345678", "1234567", "12345", "123123", "111111",
    "000000", "1234567890", "qwerty123", "1q2w3e4r",
    "123qwe", "qwertyuiop", "asdfghjkl", "zxcvbnm",
    "admin123", "root", "toor", "passw0rd", "p@ssword",
    "Password1", "Password123", "welcome123", "admin1234",
    "login", "guest", "master", "changeme", "default",
    "secret", "secret123", "test", "test123", "demo",
    "11111111", "222222", "654321", "987654321",
    "qazwsx", "qazwsxedc", "1qaz2wsx", "1q2w3e",
    "iloveyou1", "monkey", "dragon", "sunshine",
    "princess", "football", "baseball", "soccer",
    "superman", "trustno1", "shadow", "whatever",
    "freedom", "hello", "hello123", "starwars",
    "michael", "jordan", "charlie", "donald",
    "lovely", "computer", "internet", "access",
    "password123", "pass123", "pass1234", "abc12345",
    "abcd1234", "welcome1", "manager", "administrator",
    "user", "user123", "root123", "system",
}


def evaluate_password(password: str) -> dict:
    pool = 0
    checks = {
        "length_12_plus": len(password) >= 12,
        "lowercase": bool(re.search(r"[a-z]", password)),
        "uppercase": bool(re.search(r"[A-Z]", password)),
        "digit": bool(re.search(r"\d", password)),
        "symbol": bool(re.search(rf"[{re.escape(string.punctuation)}]", password)),
        "not_common": password.lower() not in COMMON_PASSWORDS,
    }

    if checks["lowercase"]:
        pool += 26
    if checks["uppercase"]:
        pool += 26
    if checks["digit"]:
        pool += 10
    if checks["symbol"]:
        pool += len(string.punctuation)

    entropy_bits = round(len(password) * math.log2(pool), 1) if pool and password else 0.0

    score = sum([
        len(password) >= 8,
        checks["length_12_plus"],
        checks["lowercase"],
        checks["uppercase"],
        checks["digit"],
        checks["symbol"],
    ])
    if not checks["not_common"]:
        score = 0

    if score <= 2 or entropy_bits < 40:
        rating = "Weak"
    elif score <= 4 or entropy_bits < 60:
        rating = "Moderate"
    elif entropy_bits < 80:
        rating = "Strong"
    else:
        rating = "Very Strong"

    feedback = []
    if not checks["not_common"]:
        feedback.append("Avoid common or predictable passwords.")
    if len(password) < 12:
        feedback.append("Use at least 12 characters.")
    if not checks["lowercase"]:
        feedback.append("Add lowercase letters.")
    if not checks["uppercase"]:
        feedback.append("Add uppercase letters.")
    if not checks["digit"]:
        feedback.append("Add numbers.")
    if not checks["symbol"]:
        feedback.append("Add special characters.")

    return {
        "rating": rating,
        "entropy_bits": entropy_bits,
        "checks": checks,
        "feedback": feedback,
    }
if os.path.exists("vault.json"):
    raise FileExistsError("vault.json exists - If you really need to overwirte it, remove it by hand.") # Bailing out because I don't wanna accidentally override the storage
password = getpass("Choose a vault password: ")
while(True):
    pw_info = evaluate_password(password)
    if pw_info["rating"] in ["Strong", "Very Strong"]: break
    print(f'{pw_info["rating"]} Password ({pw_info["entropy_bits"]} bits of entropy).')
    for rating, value in pw_info["checks"].items():
        print(f"{rating}: {value}")
    print("Consider the following:")
    for r in pw_info["feedback"]:
        print("\t- "+r)
    password = getpass("Choose a (secure) vault password: ")
p_check = getpass("Repeat vault password: ")
assert p_check == password
vault = SecureKV.create("vault.json", password)

key = AESGCM.generate_key(bit_length=256)
key_b64 = base64.b64encode(key).decode()
vault.set("database_key", key_b64, password)
token_key = AESGCM.generate_key(bit_length=256)
token_key_b64 = base64.b64encode(token_key).decode()
vault.set("secrets_key", token_key_b64, password) # Used for the bots internal secrets