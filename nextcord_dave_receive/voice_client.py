
from nextcord.voice_client import VoiceClient

from .receiver import DaveReceiver


class DaveVoiceClient(VoiceClient):
    def __init__(self, client, channel):
        """
        Usage:

        ```py
        from nextcord_dave_receiver import DaveVoiceClient

        @bot.command()
        async def record(ctx):
            if not ctx.author.voice:
                return await ctx.reply(":x: You must be in a voice channel to use this command")
            vc = ctx.guild.voice_client

            if vc and vc.channel != ctx.user.voice.channel:
                return await ctx.response.send_message(":x: I can only be in one channel at a time.")
            await ctx.author.voice.channel.connect(cls=DaveVoiceClient)
            vc = ctx.guild.voice_client
            
            async def receive_audio(member, opus_data, timestamp):
                print(
                    f"{member.display_name}: "
                    f"{len(opus_data)} bytes at {timestamp / 48000:.3f}s."

                )

            await vc.listen(receive_audio)
            await ctx.reply(":red_circle: Started recording.")

        ```
                """
        super().__init__(client, channel)
        self.receiver = DaveReceiver(self)

    async def listen(self, callback):
        await self.receiver.start(callback)

    async def stop_listening(self):
        await self.receiver.stop()

    async def disconnect(self, *, force=False):
        await self.receiver.stop()
        await super().disconnect(force=force)
