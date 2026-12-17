

import nextcord
from nextcord.ext import commands
from models.giveaway import Giveaway as GModal

class Giveaway(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    @nextcord.slash_command()
    async def giveaway(self, ctx):
        pass

    @giveaway.subcommand()
    async def add(self, interaction: nextcord.Interaction):
        return await interaction.response.send_modal(GModal(self.client))

def setup(client):
    client.add_cog(Giveaway(client))