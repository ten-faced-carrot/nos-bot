import nextcord
from utils import db
import aiohttp
from pprint import pprint

def displayPokemon(embed: nextcord.Embed, pokemon: dict):
    embed.title = f'{pokemon["name"]} ({pokemon['hp']})'
    embed.set_author(name=pokemon["category"])
    if "image" in pokemon:
        embed.set_image(pokemon["image"] + "/high.png")
    for attack in pokemon.get("attacks", []):
        embed.add_field(name=f'{attack["name"]} - {attack["damage"]}', value=attack.get("effect", "\0"), inline=True)
    embed.description = pokemon["description"]

    return embed



class PokemonCardpicker(nextcord.ui.View):
    def __init__(self, card_infos, cs: aiohttp.ClientSession = None):
        super().__init__(timeout=900)
        self.session = cs
        options = []
        for info in card_infos:
            options.append(nextcord.SelectOption(
                label=info["name"],
                value=info["id"],
            ))
        self.cardPicker = nextcord.ui.StringSelect(options=options, custom_id="cardChoice")
        self.cardPicker.callback = self.pickCard_callback

        self.add_item(self.cardPicker)

    @classmethod
    async def setup(cls, card_infos):
        cs = aiohttp.ClientSession()
        return cls(card_infos, cs)

    async def pickCard_callback(self, interaction: nextcord.Interaction):
        await interaction.response.defer()
        try:
            res = await self.session.get("https://api.tcgdex.net/v2/en/cards/" + self.cardPicker.values[0])
            pprint(await res.json())
            await interaction.followup.send(embed=displayPokemon(nextcord.Embed(), await res.json()))
            
        except Exception as e:
            await interaction.followup.send(f":x: Unhandled Exception {e}")
            raise e

    async def on_timeout(self):
        await self.session.close()
        return await super().on_timeout()