FFMPEG_OPTIONS = {
    "executable": "ffmpeg",
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
    "options": "-vn -ac 2 -ar 48000 -loglevel panic"
}

YDL_OPTIONS = {
    "format": "bestaudio[acodec=opus]/bestaudio",
    "quiet": True,
    "default_search": "ytsearch",
    "source_address": "0.0.0.0",
    "noplaylist": True,
    "extract_flat": False,
}

import nextcord
from nextcord.ext import commands
import yt_dlp
import asyncio
from models.music_controls import MusicController
import config
import time

class Music_cog(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()
        self.queue: list[(nextcord.PCMVolumeTransformer, str)] = [] # Public Bots have separate Queues, but this is a private bot
        self.previous_song = None
        self.current_song = None
        self.manual_stop = False
        self.volume = 1
        self.playback_message = None
    def get_position(self):
        if self.song_start_time is None:
            return self.current_position

        return self.current_position + (time.time() - self.song_start_time)

    async def play_next(self, ctx: nextcord.Interaction):
        print(f"PlayNext Called - Remaining Items in queue: {len(self.queue)}")
        if self.manual_stop:
            self.manual_stop = False
            if self.playback_message:
                await self.playback_message.delete()
                self.playback_message = None
            return print("Playback stopped manually")
        if len(self.queue) > 0:
            # Get Next song
            next_source, next_title = self.queue.pop(0)
            print("Now playing:", next_title)
            self.previous_song = self.current_song
            self.current_song = (next_source, next_title)
            controller = MusicController(ctx.guild.voice_client, self)
        
            mbd = nextcord.Embed(color=nextcord.Color.blurple())
            mbd.set_author(name=f"🎶 Now playing: **{next_title}**")
            member_id = self.client.vc_controller.vc_sessions.get(str(ctx.guild.voice_client.channel.id), [0])[0]
            if member_id:
                mbd.description = f"Current Host: {ctx.guild.get_member(member_id).name}"

            await self.playback_message.edit(embed=mbd, view=controller, content="")
            # Recursively play next. If you play 1024 songs or more, this *might* raise a recursion error.
            ctx.guild.voice_client.play(
                nextcord.PCMVolumeTransformer(nextcord.FFmpegPCMAudio(next_source, **FFMPEG_OPTIONS), volume = self.volume),
                after=lambda error: asyncio.run_coroutine_threadsafe(
                    self.play_next(ctx), self.client.loop
                ),
            )
        else:
            # Queue empty
            pass


    @nextcord.slash_command(description="Play Music")
    async def music(self, interaction : nextcord.Interaction):
        pass
    @music.subcommand()
    async def join(self, interaction : nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        if interaction.guild.voice_client:
            return await interaction.response.send_message(":warning: I'm already in a Voice channel", ephemeral=True)
        else:
            await interaction.response.send_message("👋 Hello!", ephemeral=True)
            await interaction.user.voice.channel.connect(
                reconnect=True
            )

    @music.subcommand(description="Make me leave the voice channel")
    async def leave(self, interaction : nextcord.Interaction):
        
        if not interaction.user.voice or interaction.user.voice.channel != interaction.guild.voice_client.channel:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        if vc := interaction.guild.voice_client:
            await vc.disconnect()
        if self.playback_message:
            await self.playback_message.delete()
            self.playback_message = None
        await interaction.response.send_message("👋 Left Voice Channel", ephemeral=True)

    
    @music.subcommand()
    async def stop(self, interaction: nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        if not interaction.guild.voice_client:
            return await interaction.response.send_message(":x: I am not in a voice channel", ephemeral=True)
        self.manual_stop = True
        await interaction.guild.voice_client.stop()
        await interaction.response.send_message(
            "⏹️ Playback stopped"
        )

    @music.subcommand()
    async def skip(self, interaction: nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        if not interaction.guild.voice_client:
            return await interaction.response.send_message(":x: I am not in a voice channel", ephemeral=True)
        print(self.queue)
        interaction.guild.voice_client.stop()
        return await interaction.response.send_message(":fast_forward: Skipped!", ephemeral=True)


    @music.subcommand()
    async def pause(self, interaction: nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        if not interaction.guild.voice_client:
            return await interaction.response.send_message(":x: I am not in a voice channel", ephemeral=True)
        interaction.guild.voice_client.pause()
        return await interaction.response.send_message(":pause_button: Paused!", ephemeral=True)

    @music.subcommand()
    async def resume(self, interaction: nextcord.Interaction):
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        if not interaction.guild.voice_client:
            return await interaction.response.send_message(":x: I am not in a voice channel", ephemeral=True)
        interaction.guild.voice_client.resume()
        return await interaction.response.send_message(":play_button: Resumed!", ephemeral=True)



    @nextcord.slash_command()
    async def play(self, interaction: nextcord.Interaction, query: str = nextcord.SlashOption(name="query", description="A Song query", required=True)):
        """
        Play a song
        """
        if not interaction.user.voice:
            return await interaction.response.send_message(":x: You must be in a VC in order to use this action!", ephemeral=True)
        if not interaction.guild.voice_client:
            await interaction.user.voice.channel.connect(
                timeout=60,
                reconnect=True
            )
        await interaction.response.defer()
        vc = interaction.guild.voice_client
        try:
            with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
                info = ydl.extract_info(query, download=False)
                if "entries" in info:
                    info = info["entries"][0]

            url = info["url"]
            title = info["title"]
        except IndexError:
            return await interaction.followup.send(f":x: No Results for `{query}`")
        try:
            source = nextcord.PCMVolumeTransformer(nextcord.FFmpegPCMAudio(url, **FFMPEG_OPTIONS), volume=1.0)
            print("Connected:", vc.is_connected())
            print("Channel:", vc.channel)
            print("WebSocket:", vc.ws)
            print("Latency:", vc.latency)
            print("OPUS:", nextcord.opus.is_loaded())
            if not vc.is_connected():
                await interaction.followup.send(
                    "Failed to connect to voice channel.",
                    ephemeral=True
                )
                return
            if not vc.is_playing():
                controller = MusicController(interaction.guild.voice_client, self)
                self.current_song = (url, title)

                vc.play(
                    source,
                    after=lambda error: asyncio.run_coroutine_threadsafe(
                        self.play_next(interaction), self.client.loop
                    ),
                )

                mbd = nextcord.Embed(color=nextcord.Color.blurple())
                mbd.set_author(name=f"🎶 Now playing: **{title}**")
                member_id = self.client.vc_controller.vc_sessions.get(str(interaction.guild.voice_client.channel.id), [0])[0]
                if member_id:
                    mbd.description = f"Current Host: {interaction.guild.get_member(member_id).name}"
                await interaction.followup.send(embed=mbd, ephemeral=True)
                self.playback_message: nextcord.WebhookMessage = await (self.client.get_channel(config.VC_CHAT)).send(embed=mbd, view = controller)
                await self.playback_message.pin(reason="Now Playing...")
            else:
                self.queue.append((url, title))
                await interaction.followup.send(f"🎶 Queued: **{title}**", )
        except Exception as e:
            await interaction.followup.send("Something went wrong", ephemeral=True)
            raise e
def setup(client):
    client.add_cog(Music_cog(client))