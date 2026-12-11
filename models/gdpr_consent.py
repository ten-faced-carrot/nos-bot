import nextcord
from utils import db


class Consent(nextcord.ui.View):
    def __init__(self):
        super().__init__()


    @nextcord.ui.button(label="I do not consent")
    async def rev_consent(self, _, interaction: nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You aren't in a voice channel", ephemeral=True) 
        await db.raw_execute("INSERT OR IGNORE INTO users (id, record_consent) VALUES(?, ?)", (interaction.user.id, 0)) # I have no idea if INSERT OR REPLACE INTO would work, but whatever ¯\_(ツ)_/¯
        await db.raw_execute("UPDATE users SET record_consent=? WHERE id=?", (0, interaction.user.id))
        await interaction.response.send_message(":white_check_mark: Preference saved. You will not be recorded.", ephemeral=True)

    @nextcord.ui.button(label="I consent")
    async def consent(self, _, interaction: nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You aren't in a voice channel", ephemeral=True)
        await db.raw_execute("INSERT OR IGNORE INTO users (id, record_consent) VALUES(?, ?)", (interaction.user.id, 1))
        await db.raw_execute("UPDATE users SET record_consent=? WHERE id=?", (1, interaction.user.id))
        await interaction.response.send_message(":white_check_mark: Preference saved. Your voice will be recorded", ephemeral=True)