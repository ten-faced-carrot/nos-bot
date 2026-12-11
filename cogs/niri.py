import secrets # we only use TRUE and SECURE random here.

import nextcord
from nextcord.ext import commands
from utils.niri import get_response
import datetime

weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
monthsoftheyear = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

# Niri = NOS-Siri, a really stupid """"AI"""" I built. An asshole might deadname Niri as "NELIZA"
class Niri(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        print("Server Initialized")
        super().__init__()

    async def format_response(srlf, resp):
        if resp == "__PING__":
            ping = round(srlf.client.latency*1000)
            return f'Reaching the discord API takes {ping} milliseconds - ' + (secrets.choice(['pretty slow tbh', 'the gigabit update is coming any day now', 'can\'t wait for this to become faster']) if ping >= 100 else secrets.choice(['reasonable, if you ask me', 'probably okay', 'could be worse']) if ping > 50 else secrets.choice(['quite good, actually!', 'huh, that\'s better than expected']))
        elif resp == "__DATE__":
            now = datetime.date.today()
            suffix = "st" if str(now.day)[-1] == "1" and now.day != 11 else "nd" if str(now.day)[-1] == "2" and now.day != 12 else "rd" if str(now.day)[-1] == "3" and now.day != 13 else "th" 
            return f'Today we have {weekdays[now.weekday()]} the {now.day}{suffix} {monthsoftheyear[now.month-1]} {now.year} '


        return resp
    @commands.Cog.listener("on_message")
    async def on_message(self, message : nextcord.Message):
        if message.author.bot: return
        if message.content.startswith(self.client.user.mention) or self.client.user in message.mentions:
            mcontent = message.content.removeprefix(self.client.user.mention)
            await message.reply(await self.format_response(get_response(mcontent)))

def setup(client):
    client.add_cog(Niri(client))