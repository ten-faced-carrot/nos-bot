

import nextcord
from nextcord.ext import commands
from models.confess_ui import Confession


class Confessions(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    @nextcord.slash_command()
    async def confess(self, ctx):
        await ctx.response.send_modal(Confession(self.client))

def setup(client):
    client.add_cog(Confessions(client))