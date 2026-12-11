

import nextcord
from nextcord.ext import commands
import yt_dlp
import asyncio
from utils import synthesize
import contextlib, io

class Basic(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    @nextcord.slash_command()
    async def ping(self, ctx):
        await ctx.response.send_message(f"Pong! Client Latency: {round(self.client.latency*1000, 2)}ms")

    @nextcord.slash_command()
    async def credits(self, interaction: nextcord.Interaction):
        await interaction.response.send_message(embed=nextcord.Embed(color=nextcord.Color.blurple(), title="Credits", description="This bot's design was sketched up by Orangerry. All credit goes to them and their Server and amazing Ideas.\nThe limited feature-set that has been implemented from that request has been implemented by Izzy Wizzy (@tulip.161).\n\nThanks to every person on obscure tech forums who had the same problems I did 10 years ago."))

def setup(client):
    client.add_cog(Basic(client))