from quart import Quart, redirect, url_for, session, request
from quart_discord import DiscordOAuth2Session, requires_authorization, Unauthorized
import os
import json
from discogs import DiscogsOauth1
import secrets, string
import aiosqlite
from cryptography.fernet import Fernet
from dotenv import load_dotenv
from hypercorn.config import Config
from hypercorn.asyncio import serve
import asyncio
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import base64
from secure_kv import SecureKV
import sessiondata

load_dotenv()



class TokenEncryption:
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
    vault = SecureKV("../vault.json")
    AEAD = os.environ["AEAD"].encode() # TODO(security) store in a more secure spot
    crypto = TokenEncryption(base64.b64decode(vault.get("database_key", sessiondata.password)))
except KeyError:
    print("Please generate a Fernet Key first") # TODO(ux) make this a more helpful error
    exit(1)
app = Quart(__name__)

app.secret_key = os.urandom(32) # Yes this currently does clear session state on every reboot. This is not amatzing, but also not catastrophic enough for me to fix right now as you're not really spending time here anyways. Yet, at least.
try:
    with open("discord_config.json") as f: # File is 0o600
        config = json.load(f)
        app.config["DISCORD_CLIENT_ID"] = config["DISCORD_CLIENT_ID"]
        app.config["DISCORD_CLIENT_SECRET"] = config["DISCORD_CLIENT_SECRET"]
        app.config["DISCORD_REDIRECT_URI"] = config["DISCORD_REDIRECT_URI"]

except FileNotFoundError:
    print("E: Please create a file called discord_config.json with the following Keys:")
    for i in ["DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET", "DISCORD_REDIRECT_URI"]:
        print(f"\t{i}")
    print("For security purposes, run `chmod 600 discord_config.json before adding any values")
    exit(1)

except KeyError:

    print("E: Please specify all the following Keys:")
    for i in ["DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET", "DISCORD_REDIRECT_URI"]:
        print(f"\t{i}")
    exit(1)

try:
    with open("discogs_access.json") as fd:
        config = json.load(fd)

        DISCOGS_KEY = config["CONSUMER_KEY"]
        DISCOGS_SECRET = config["CONSUMER_SECRET"]

except FileNotFoundError:
    print("E: Please create a file called discogs_access.json with the following Keys:")
    for i in ["CONSUMER_KEY", "CONSUMER_SECRET"]:
        print(f"\t{i}")
    print("For security purposes, run `chmod 600 discogs_access.json before adding any values")
    exit(1)

except KeyError:

    print("E: Please specify all the following Keys:")
    for i in ["CONSUMER_KEY", "CONSUMER_SECRET"]:
        print(f"\t{i}")
    exit(1)

discord = DiscordOAuth2Session(app)
discogs_sessions: dict[str, DiscogsOauth1] = {}

def discogs_session_required(func):
    async def wrapper(*args, **kwargs):
        if dc_id := session.get("discogs_session_id"):
            if dc_id in discogs_sessions:
                return await func(*args, **kwargs)

        return redirect(url_for(".discogs_login"))
    return wrapper

async def get_discogs():
    """
    Get the Discogs OAuth Object associated with the Session.

    Assumes that there is an Object present.
    """
    return discogs_sessions.get(session.get("discogs_session_id"))

@app.route("/login/")
async def login():
    return await discord.create_session(["identify", "guilds"])


@app.route("/login/to_discogs")
async def login_to_discogs():
    session["TO_DISCOGS"] = 1
    return await discord.create_session(["identify", "guilds"])

@app.route("/discogs_auth")
async def discogs_login():
    discogs_id = "".join(secrets.choice(string.ascii_letters+string.digits) for _ in range(64))
    sobj = DiscogsOauth1(DISCOGS_KEY, DISCOGS_SECRET)
    await sobj.__aenter__() # Hacking my own code here lmfao
    discogs_sessions[discogs_id] = sobj
    session["discogs_session_id"] = discogs_id # Keeping it in session, fine because worst-case scenario user has to relogin
    url = await discogs_sessions[discogs_id].create_oauth_flow()
    return redirect(url)

@app.route("/callback")
async def callback():
    await discord.callback()
    if session.pop("TO_DISCOGS", None) == 1:
        return redirect(url_for(".discogs_login"))
    return redirect(url_for(".me"))

@app.route("/discogs/callback")
@discogs_session_required
async def discogs_callback():
    try:
        dcs = await get_discogs()
        response = await dcs.finish_oauth_flow(request.args.get("oauth_verifier"))
        oauth_token = response["oauth_token"]
        oauth_secret = response["oauth_token_secret"]
        identity = await dcs.request("https://api.discogs.com/oauth/identity")
        user = await discord.fetch_user()
        async with aiosqlite.connect(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "users.db")) as db:
            await db.execute("""
    INSERT INTO discogs_accounts (discord_id, discogs_id, discogs_username, access_token_encrypted, access_token_secret_encrypted) VALUES
    (?,?,?,?,?) ON CONFLICT(discord_id) DO UPDATE SET
        discogs_id = excluded.discogs_id,
        discogs_username = excluded.discogs_username,
        access_token_encrypted = excluded.access_token_encrypted,
        access_token_secret_encrypted = excluded.access_token_secret_encrypted,
        connected_at = CURRENT_TIMESTAMP,
        last_synced_at = NULL;
    """, (user.id, identity["id"], identity["username"], crypto.encrypt(oauth_token), crypto.encrypt(oauth_secret)))
            await db.commit()
        return """

    <!DOCTYPE html>
    <html lang="en">
    <head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>""" + f"Linked @{user.username} to {identity['username']}" + """</title>

    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            background: #000;
            color: #FE7F00;
            height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            font-family: "MS Sans Serif", Tahoma, Arial, sans-serif;
            overflow: hidden;
        }

        .shutdown-screen {
            text-align: center;
            font-size: 24px;
            font-weight: normal;
            letter-spacing: 0;
            line-height: 1.5;
        }

        .message {
            white-space: nowrap;
        }

        @media (max-width: 600px) {
            .shutdown-screen {
                font-size: clamp(14px, 4vw, 24px);
            }
        }
    </style>
    </head>

    <body>
        <div class="shutdown-screen">
            <div class="message">
                It is now safe to <span style="text-decoration: line-through;">turn off<br>
                your computer</span>close this window
            </div>
        </div>
    </body>
    </html>

    """
    except (KeyboardInterrupt, SystemError, SystemExit) as e:
        raise e
    except Exception as e: # I have no idea what exceptions I need to catch anymore, it's been a few days
        print(e)
        raise e
        return redirect("/login/to_discogs")
@app.errorhandler(Unauthorized)
async def redirect_401(e):
    return redirect(url_for("login"))

@app.route("/me")
@requires_authorization
async def me():
    user = await discord.fetch_user()
    return f"""
    <html>
        <head>
            <title>{user.name}</title>
        </head>
        <body>
            <img src='{user.avatar_url}' />
        </body>
    </html>"""


if __name__ == "__main__":
    if os.getenv("PROD_MODE") == "PROD":
        config = Config()
        asyncio.run(serve(app, config))
    else:
        app.run()