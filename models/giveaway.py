import nextcord
import config
from pytimeparse.timeparse import timeparse
from utils import db
from datetime import timedelta, datetime

def duration_to_datetime(duration, start=None):
    seconds = timeparse(duration)

    if seconds is None:
        raise ValueError(f"Invalid duration: {duration}")

    start = start or datetime.now()
    return start + timedelta(seconds=seconds)

class EnterGA(nextcord.ui.View):
    def __init__(self, gid):
        super().__init__(timeout=None)
        self.gid = gid
    @nextcord.ui.button(label="🎉️")
    async def enter(self, _, interaction: nextcord.Interaction):
        cur = await db.raw_execute(f"SELECT 1 FROM users_giveaway_rel WHERE users_id = ? AND giveaway_id = ?", (interaction.user.id, self.gid))
        if cur:
            await db.raw_execute(f"DELETE FROM users_giveaway_rel WHERE users_id = ? AND giveaway_id = ?", (interaction.user.id, self.gid))
            await interaction.response.send_message(f'Unsubscribed from Giveaway!', ephemeral=True)
        elif not cur:
            await db.raw_execute(f"INSERT INTO users_giveaway_rel(users_id,  giveaway_id) VALUES(?, ?)", (interaction.user.id, self.gid))
            await interaction.response.send_message(f'Entered Giveaway!', ephemeral=True)
class Giveaway(nextcord.ui.Modal):
    def __init__(self, client: nextcord.Client):
        self.client = client
        super().__init__("Start a giveaway", timeout=300)
        self.duration = nextcord.ui.TextInput(label="Duration", placeholder="Ex: 10 minutes", max_length=100, required=True)

        self.prize = nextcord.ui.TextInput(label="Prize", required=True)
        self.winners = nextcord.ui.TextInput(label="Number of Winners", max_length=2, min_length=1, default_value="1", required=True)
        self.description = nextcord.ui.TextInput(label="Extra Info", max_length=1000, required=False, style=nextcord.TextInputStyle.paragraph)
        for i in [self.duration, self.prize, self.winners, self.description]:
            self.add_item(i)


    async def callback(self, interaction):
        duration = self.duration.value
        if not self.winners.value.isnumeric():
            return await interaction.response.send_message(f':x: Please specify a number of winners', ephemeral=True)
        tSeconds = int(duration_to_datetime(duration).timestamp())
        try:
            embed = nextcord.Embed(color=nextcord.Colour.blue())
            embed.title = self.prize.value
            embed.description = f"""
Ends: <t:{tSeconds}:R> (<t:{tSeconds}>)
Entries: *TODO*
Winners: **{self.winners.value}**
            """
            if self.description.value:
                embed.description = self.description.value + "\n\n" + embed.description
            c = await db.raw_execute_via_cur("INSERT INTO giveaway (valid_until, price, description, hosted_by, winners) VALUES (?,?,?,?, ?)",
                             (tSeconds, self.prize.value, self.description.value, interaction.user.id, int(self.winners.value)))
            msg = await self.client.get_channel(config.GIVEAWAY_CHANNEL).send(embed=embed, view=EnterGA(c.lastrowid))
            await db.raw_execute("UPDATE giveaway SET message_id = ? WHERE id = ?", (msg.id, c.lastrowid))
            await interaction.response.send_message(f'Created giveaway ({msg.jump_url}. ID: {c.lastrowid})')
        except db.aiosqlite.DatabaseError as e:
            await msg.delete()
            print(e)
            await interaction.followup.send(":x: something went wrong", ephemeral=True)