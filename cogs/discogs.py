
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import base64
from utils.secure_kv import SecureKV
from utils import sessiondata
import nextcord
from nextcord.ext import commands
import os
from utils import db
from cryptography.fernet import Fernet
from dotenv import load_dotenv
from utils.discogs import DiscogsOauth1
import json
import config

import nextcord
from nextcord.ext import commands, menus
from utils import db
from itertools import islice
import json

def take(n, iterable):
    """Return the first n items of the iterable as a list."""
    return list(islice(iterable, n))

class UserWantlist(menus.ListPageSource):  # Not to horn my own toot here but this actually doesn't look *that* rancid.
    def __init__(self, entries):
        super().__init__(entries, per_page=5)

    
    async def format_page(self, menu, entries):
        embed = nextcord.Embed(title="Entries")
        for entry in entries: # TODO add more info
            desc_string = f"[See more]({entry['resource_url']})\n\n**Artists**\n"
            for artist in entry["basic_information"]["artists"]:
                desc_string += f"🔺 [{artist['name']}]({artist['resource_url']})"
            desc_string += f"\n**Formats**\n"

            for fmt in entry["basic_information"]["formats"]:
                desc_string += f"🔺 {fmt['qty']}x {fmt['name']}"

            desc_string += f"\n**Genres**\n"
            
            for gen in entry["basic_information"]["genres"]:
                desc_string += f"🔺 {gen}"
            desc_string += f"\n**Styles**\n"
            
            for gen in entry["basic_information"]["styles"]:
                desc_string += f"🔺 {gen}"

            desc_string += f"\n\n⭐ {entry['rating']}"
                
            embed.add_field(name=entry["basic_information"]["title"], value=desc_string[:1024])
        embed.set_footer(text=f"Page {menu.current_page + 1}/{self.get_max_pages()}")
        return embed

class UserInventory(menus.ListPageSource): # Wish I could test this but that'd require buying something
    def __init__(self, entries):
        super().__init__(entries, per_page=5)

    
    async def format_page(self, menu, entries):
        embed = nextcord.Embed(title="Your inventory")
        for entry in entries: 
            desc_string = f"🚢 Ships from {entry['ships_from']}\n✨ Condition: {entry['condition']}"
            desc_string += f"\n💵 {entry['price']['value']} {entry['price']['currency']}"
            desc_string += f"\n📝 {entry['release']['description']}"
            desc_string += f"\n🗣️ {entry['comments']}"
            desc_string += f"\n💿 {entry['release']['format']}"
                
            desc_string += f"\n[Interested?]({entry['uri']})"
            embed.add_field(name=entry["release"]["title"], value=desc_string[:1024])
        embed.set_footer(text=f"Page {menu.current_page + 1}/{self.get_max_pages()}")
        return embed

load_dotenv()

try: # Reduce, Reuse, Recycle (your code)
    with open(os.path.join("utils", "discogs_access.json")) as fd:
        discogs_config = json.load(fd)

        DISCOGS_KEY = discogs_config["CONSUMER_KEY"]
        DISCOGS_SECRET = discogs_config["CONSUMER_SECRET"]

except FileNotFoundError:
    print("E: Please create a file called discogs_access.json with the following Keys:")
    for i in ["CONSUMER_KEY", "CONSUMER_SECRET"]:
        print(f"\t{i}")
    print("For security purposes, run `chmod 600 discogs_access.json before adding any values")
    exit(1)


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
    vault = SecureKV("vault.json")
    AEAD = os.environ["AEAD"].encode() # TODO(security) store in a more secure spot
    crypto = TokenEncryption(base64.b64decode(
        vault.get("database_key", password=sessiondata.password)))
except KeyError:
    print("Please set AEAD in .env") # TODO(ux) make this a more helpful error
    exit(1)


class Discogs(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    @nextcord.slash_command()
    async def discogs(self, ctx):
        pass
    @discogs.subcommand()
    async def wantlist(self, interaction: nextcord.Interaction):
        try:
            username, tok, tok_sec = (await db.raw_execute("SELECT discogs_username, access_token_encrypted, access_token_secret_encrypted FROM discogs_accounts WHERE discord_id = ?", (interaction.user.id, )))[0]
            token, token_secret = crypto.decrypt(tok), crypto.decrypt(tok_sec)
            async with DiscogsOauth1(DISCOGS_KEY, DISCOGS_SECRET) as session:
                session.token = token
                session.token_secret = token_secret
                wantlist = await session.request(f"/users/{username}/wants")
                
                pages = menus.ButtonMenuPages(
                    source=UserWantlist(wantlist["wants"]),
                    clear_buttons_after = True
                )

                await pages.start(interaction=interaction)

        except IndexError:
            await interaction.response.send_message(f":x: Discogs not linked - Visit {config.DASHBOARD_URL}login/to_discogs to link")

    
    @discogs.subcommand()
    async def inventory(self, interaction: nextcord.Interaction, _username: str = None):
        try:
            username, tok, tok_sec = (await db.raw_execute("SELECT discogs_username, access_token_encrypted, access_token_secret_encrypted FROM discogs_accounts WHERE discord_id = ?", (interaction.user.id, )))[0]
            if _username:
                username = _username
            token, token_secret = crypto.decrypt(tok), crypto.decrypt(tok_sec)
            async with DiscogsOauth1(DISCOGS_KEY, DISCOGS_SECRET) as session:
                session.token = token
                session.token_secret = token_secret
                wantlist = await session.request(f"/users/{username}/inventory")
                
                pages = menus.ButtonMenuPages(
                    source=UserInventory(wantlist["listings"]),
                    clear_buttons_after = True
                )

                await pages.start(interaction=interaction)

        except IndexError:
            await interaction.response.send_message(f":x: Discogs not linked - Visit {config.DASHBOARD_URL}login/to_discogs to link")
def setup(client):
    client.add_cog(Discogs(client))