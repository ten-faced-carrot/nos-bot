import nextcord
import config
from utils import db

class Confession(nextcord.ui.Modal):
    def __init__(self, client: nextcord.Client):
        self.client = client
        super().__init__("Submit an anonymous Confession", timeout=300)
        self.confession_title = nextcord.ui.TextInput(label="Title", placeholder="How do you want to title your Confession?", max_length=100, required=False)

        self.confession_body = nextcord.ui.TextInput(label="Content", placeholder="What do you want to confess?", max_length=924, required=True, style=nextcord.TextInputStyle.paragraph)
        self.add_item(self.confession_title)
        self.add_item(self.confession_body)


    async def callback(self, interaction):
        id = await db.add_confession(self.confession_title.value, self.confession_body.value)
        await interaction.response.send_message(f"Your confession has been added to <#{config.CONFESS_CHANNEL}>!\n> **Note:** Your confession has been logged to a private channel. Your User information is still anonymous.", ephemeral=True)
        embed = nextcord.Embed(
            title=f"{self.confession_title.value or ''}",
            description=self.confession_body.value,
            color=nextcord.Color.blurple()
        )
        embed.set_author(name=f"Anonymous confession (#{id})")
        await (self.client.get_channel(config.CONFESS_CHANNEL)).send(embed=embed)
        print(f"Sent Confession (id {id} to Confessions and Stafflog Channel)")
        await (self.client.get_channel(config.LOG_TO)).send(embed=embed)