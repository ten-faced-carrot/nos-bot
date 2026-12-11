import mcstatus
import os
import nextcord
from nextcord.ext import commands
import socket
import time
import asyncio
import io, base64

class MCServer(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        self.server_ip = "98.142.3.25"
        self.server_port = 2581
        print("Server Initialized")
        super().__init__()


    @nextcord.slash_command()
    async def status(self, ctx):
        pass

    @status.subcommand()
    async def anarchy(self, interaction: nextcord.Interaction):
        await interaction.response.defer()
        icon = None
        try:
            server = mcstatus.JavaServer.lookup("feratu.playit.pub")
            status = await server.async_status()
            icon_url = status.icon.split(",", 1)[1]
            icon = io.BytesIO(base64.b64decode(icon_url))
            embed = nextcord.Embed(title="Anarchy Server", color=nextcord.Color.green())
            embed.description = f"🗈{status.motd.to_plain()}\n🌐Join: feratu.playit.pub\n🔧 Modded: {'Yes' if status.is_modded else 'No'}\n🪨 Bedrock: {'Yes' if status.motd.bedrock else 'No'}"
            embed.set_author(name=status.version.name)
            embed.set_thumbnail("attachment://icon.png")
            embed.add_field(name="Players online", value = f'{status.players.online} / {status.players.max}')
            embed.add_field(name="Secure chat", value = ("🔒 Enforced" if status.enforces_secure_chat else "🔓 Unenforced"))

        except BrokenPipeError:
            embed = nextcord.Embed(title="Anarchy Server", description="The Anarchy server is unreachable!", color=0xFF0000)
        if icon:
            await interaction.followup.send(embed=embed, ephemeral=True, file=nextcord.File(icon, filename="icon.png"))
        else:
            await interaction.followup.send(embed=embed, ephemeral=True)

    @status.subcommand()
    async def beta(self, interaction: nextcord.Interaction):
        """Ping the Beta Server"""
        try:
            start = time.monotonic()
            gutter, drain = await asyncio.open_connection(self.server_ip, self.server_port, timeout=5) # Rawdogging the connection because god knows what Server software is running, and until that is figured out it's best-effort time
            drain.close()
            await drain.wait_closed()
            latency = (time.monotonic() - start) * 1000
            await interaction.response.send_message(embed=nextcord.Embed(color=0x00FF00, title="Server online", description=f"The Beta server is online\n\nLatency: {round(latency)}ms"))
        except: # OSError, DNSError, Nuclear War, third impact, whatever
            await interaction.response.send_message(embed=nextcord.Embed(color=0xFF0000, title="Server offline", description="The Beta server is not online"))

def setup(client):
    client.add_cog(MCServer(client))