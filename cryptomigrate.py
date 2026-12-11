"""
Cryptography 2: Electric boogaloo. Now with *extra* AES.

Again, Honi soit qui mal y pense. This is probably still basic, but I think good enough for a discord bot at least.
"""

from utils.secure_kv import SecureKV
from getpass import getpass
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import base64
from dotenv import load_dotenv
import os
import sqlite3 # Synch database is okay here cause this is a synch script
def yes_or_no(question):
    reply = str(input(question+' (y/n): ')).lower().strip()
    if reply[0] == 'y':
        return True
    if reply[0] == 'n':
        return False
    else:
        return yes_or_no("Uhhhh... please enter ")
load_dotenv()
AEAD = os.environ["AEAD"].encode()


class TokenEncryption:
    def __init__(self, key):
        self.fernet = Fernet(key.encode())

    def encrypt(self, value: str) -> bytes:
        return self.fernet.encrypt(value.encode())

    def decrypt(self, value: bytes) -> str:
        return self.fernet.decrypt(value).decode()

class ReEncrypt:
    def __init__(self, key):
        self.key = key
        self.aes = AESGCM(self.key)

    def encrypt(self, value: str) -> bytes:
        nonce = os.urandom(12)

        return nonce + self.aes.encrypt(nonce, value.encode(), AEAD)

    def decrypt(self, value: str) -> str:
        nonce = value[:12]
        ciphertext = value[12:]
        return self.aes.decrypt(nonce, ciphertext, AEAD).decode()

    

try:
    FERNET_KEY = os.environ["FERNET_KEY"] # TODO(security) store in a more secure spot
    crypto = TokenEncryption(FERNET_KEY)
except KeyError:
    print("Please generate a Fernet Key first") # TODO(ux) make this a more helpful error
    exit(1)

master_password = getpass("Enter vault password: ")
store = SecureKV("vault.json")

AES_KEY = store.get("database_key", master_password)
aescrypto = ReEncrypt(base64.b64decode(AES_KEY.encode()))
db = sqlite3.connect("users.db")

data = db.execute("SELECT discogs_id, access_token_encrypted, access_token_secret_encrypted FROM discogs_accounts").fetchall()
for (discord_id, access_token_e, access_token_secret_e) in data:
    access_token = crypto.decrypt(access_token_e)
    access_token_secret = crypto.decrypt(access_token_secret_e)
    db.execute("UPDATE discogs_accounts SET access_token_encrypted = ?, access_token_secret_encrypted = ? WHERE discogs_id = ?", (aescrypto.encrypt(access_token), aescrypto.encrypt(access_token_secret), discord_id))

if yes_or_no("Write changes to database?"): # At this point only my very own account is in the database, but still
    db.commit()