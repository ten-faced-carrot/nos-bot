from urllib.parse import quote, urlencode
from utils import db
import nextcord
from nextcord.ext import commands, menus
import aiohttp
from models.addCard2collect import AddCard
from models.pokemon import PokemonCardpicker
from pprint import pprint

class YGOCardInventory(menus.ListPageSource):  # Not to horn my own toot here but this actually doesn't look *that* rancid.
    def __init__(self, entries):
        super().__init__(entries, per_page=1)

    async def format_page(self, menu, card):
        embed = nextcord.Embed(title="Entries")
        embed = nextcord.Embed(title=f"{card[1]} / {card[2]}")
        embed.set_author(name=f"{card[14]} ({YGO_LEVEL_EMOJIS.get(card[11], '⚪') * card[12]})", url=card[13])
        embed.description = f"{card[3]}\nATK: {card[9]}\nDEF: {card[10]}"
        for i, (key, label) in enumerate([("amazon_price", "Amazon Price"), ("cardmarket_price", "Cardmarket Price"), ("coolstuffinc_price", "Cool Stuff Inc. Price"), ("ebay_price", "eBay Price"), ("tcgplayer_price", "TCGPlayer Price")]):
            embed.add_field(name=label, value=f"${card[4+i]}")

        embed.set_footer(text=f"Page {menu.current_page + 1}/{self.get_max_pages()}")
        return embed
    
YGO_LEVEL_EMOJIS = {
    "WIND": "🌪️",
    "DARK": "🌙",
    "DIVINE": "🔱",
    "EARTH": "🌎",
    "FIRE": "🔥",
    "WATER": "🌊",
    "LIGHT": "☀️"
}

class CardControl(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()


    @nextcord.slash_command(name="pokemon")
    async def pokemon(self, ctx):
        pass

    @pokemon.subcommand(name="card")
    async def okmn_card(self, ctx): pass # typo of uncertainty and stress

    @okmn_card.subcommand(name="info")
    async def pkmn_info(self, interaction: nextcord.Interaction, name: str = nextcord.SlashOption(name="name", description="The card name", required=True)):
        await interaction.response.defer()
        try:
            async with aiohttp.ClientSession() as cs:
                resp = await cs.get(f"https://api.tcgdex.net/v2/en/cards?{urlencode({"name":name})}")
                resp.raise_for_status()
                json_resp = (await resp.json())
                pprint(json_resp)
            mbed = nextcord.Embed(title="Results found!", description=f"Your Search returned {len(json_resp)} results.")
            if len(json_resp) > 25:
                mbed.set_footer(text="Only displaying 25 Results - Please make your search more specific")
            return await interaction.followup.send(embed=mbed, view=await PokemonCardpicker.setup(json_resp[:25])) # TODO theres way more options
        except aiohttp.ClientResponseError as e:
            return await interaction.followup.send(f":x: Connection to {e.url} failed - {e.code}: {e.message}", ephemeral=True)

    @nextcord.slash_command(name="yu-gi-oh")
    async def yugioh(self, ctx):
        pass

    @yugioh.subcommand()
    async def card(self, ctx): pass
    @card.subcommand() # Entirely useless nesting, jsut so we can write `/yu-gi-oh card info` instead of `/yu-gi-oh card_info` because snake-case is for LOSERS
    async def info(self, interaction: nextcord.Interaction, name: str = nextcord.SlashOption(name="name", description="The card name", required=True)):
        await interaction.response.defer()
        try:
            async with aiohttp.ClientSession() as cs:
                resp = await cs.get(f"https://db.ygoprodeck.com/api/v7/cardinfo.php?fname={quote(name)}")
                resp.raise_for_status()
                json_resp = (await resp.json())
            if not "data" in json_resp or not json_resp["data"]:
                return await interaction.followup.send(f":x: No card found labelled {name}", ephemeral=True)
            card = json_resp["data"][0]
            embed = nextcord.Embed(title=f"{card['type']} / {card['race']}")
            embed.set_author(name=f"{card['name']} ({YGO_LEVEL_EMOJIS.get(card.get('attribute'), '⚪') * card.get('level', 1)})", url=card['ygoprodeck_url'])
            embed.description = f"{card['desc']}\nATK: {card.get('atk', 0)}\nDEF: {card.get('def', 0)}"
            for price in card["card_prices"]:
                for key, label in [("amazon_price", "Amazon Price"), ("cardmarket_price", "Cardmarket Price"), ("coolstuffinc_price", "Cool Stuff Inc. Price"), ("ebay_price", "eBay Price"), ("tcgplayer_price", "TCGPlayer Price")]:
                    embed.add_field(name=label, value=f"${price[key]}")

            await interaction.followup.send(embed=embed, view=AddCard(card), ephemeral=True)
            

        except (aiohttp.ClientConnectionError, nextcord.errors.ApplicationInvokeError, KeyError):
            await interaction.followup.send(f":x: An unhandled Error has occured.", ephemeral=True)

    @yugioh.subcommand()
    async def inventory(self, interaction: nextcord.Interaction):
        """
        View all Yu-Gi-Oh! Cards in your inventory
        """
        # Horrendous SQLite Query 2: Electric Boogaloo
        stmt = """
SELECT yugiohcards.* FROM yugiohcards 
INNER JOIN collectibles 
    ON collectibles.external_id = yugiohcards.id 
INNER JOIN user_collectibles_rel 
    ON user_collectibles_rel.collectible_id = collectibles.id
WHERE
    user_collectibles_rel.user_id = ?
"""
        cards = await db.raw_execute(stmt, (interaction.user.id, ))
        pages = menus.ButtonMenuPages(
            source=YGOCardInventory(cards),
            clear_buttons_after = True
        )

        await pages.start(interaction=interaction)

def setup(client):
    client.add_cog(CardControl(client))