import config

import nextcord
from nextcord.ext import commands
from models import ticketui

class TicketTool(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    @commands.Cog.listener("on_ready")
    async def on_ready(self):
        channel = self.client.get_channel(config.TICKET_CHANNEL)
        self.client.add_view(ticketui.OpenTicket())
        self.client.add_view(ticketui.CloseTicket())
        return
def setup(client):
    client.add_cog(TicketTool(client))