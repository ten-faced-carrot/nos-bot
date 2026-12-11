import nextcord
from nextcord.ext import commands
import config
import asyncio

class MusicController(nextcord.ui.View):
    def __init__(self, voice_client: nextcord.VoiceClient, client: commands.Cog):
        super().__init__()
        self.vc = voice_client
        self.client = client


    @nextcord.ui.button( emoji="⏮️", style=nextcord.ButtonStyle.blurple)
    async def previous_track(self, button: nextcord.Button, interaction: nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        try:
            if self.vc.is_playing(): 
                if not self.client.previous_song:
                    return await interaction.response.send_message(":x: No previous song to skip back to", ephemeral=True)
                previous_title = self.client.previous_song[1]
                self.client.queue.insert(0, self.client.previous_song) # This is objectively the worst way to do it, but not only does it work, it was actually pretty reasonable
                self.client.queue.insert(1, self.client.current_song)
                self.vc.stop()
                await interaction.response.send_message(f"⏮️ Skipped back to {previous_title}", ephemeral=True)
        except asyncio.TimeoutError:
            await interaction.channel.send(":x: Interaction timed out, please try again.")

    @nextcord.ui.button( emoji="⏹️", style=nextcord.ButtonStyle.blurple)
    async def stop(self, button: nextcord.Button, interaction: nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        try:
            if self.vc.is_playing(): 
                self.client.manual_stop = True
                await interaction.guild.voice_client.stop()
                await interaction.response.send_message(
                    "⏹️ Playback stopped"
                )

            else:
                return await interaction.response.send_message(":x: I am not playing Music", ephemeral=True)

        except asyncio.TimeoutError:
            await interaction.channel.send(":x: Interaction timed out, please try again.")

    @nextcord.ui.button(emoji="⏯️", style=nextcord.ButtonStyle.blurple)
    async def pause_resume(self, button: nextcord.Button, interaction: nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        try:
            if self.vc.is_paused(): 
                self.vc.resume()
                await interaction.response.send_message("▶️ Resumed Playback", ephemeral=True)
            elif self.vc.is_playing(): 
                self.vc.pause()
                await interaction.response.send_message("⏸️ Paused Playback", ephemeral=True)
            else:
                return await interaction.response.send_message(":x: Not playing Music!", ephemeral=True)

        except asyncio.TimeoutError:
            await interaction.channel.send(":x: Interaction timed out, please try again.")

        
    @nextcord.ui.button( emoji="⏭️", style=nextcord.ButtonStyle.blurple)
    async def next_track(self, button: nextcord.Button, interaction: nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        try:
            if self.vc.is_playing(): 
                self.vc.stop()
                await interaction.response.send_message("⏭️ Skipped track", ephemeral=True)
        except asyncio.TimeoutError:
            await interaction.channel.send(":x: Interaction timed out, please try again.")

