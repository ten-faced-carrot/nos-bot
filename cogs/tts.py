
import subprocess
import nextcord
from nextcord.ext import commands
from samtts import SamTTS
from espeakng import ESpeakNG
import uuid
import os

class TTS(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()

    @nextcord.slash_command()
    async def tts(self, ctx):
        pass

    @tts.subcommand()
    async def sam(self, interaction: nextcord.Interaction, text: str, speed: int = 72, pitch: int = 64, throat: int = 128, mouth: int = 128, sing_mode: bool = False):
        """Use Microsoft SAM to talk"""
        sam = SamTTS(speed=speed, pitch=pitch,mouth=mouth,throat=throat,sing_mode=sing_mode)
        filename = f'_audio_{interaction.user.id}_{uuid.uuid4().hex}.wav'
        sam.save(text, filename)
        await interaction.response.send_message(file=nextcord.File(filename, 'TTS.wav'))
        os.remove(filename)

    @tts.subcommand()
    async def espeak(self, interaction: nextcord.Interaction, text: str, language: str = nextcord.SlashOption(choices=["English", "German", "French", "Dutch", "Spanish", "Italian", "Hindi", "Russian", "Croatian"], default="English")):
        """Use eSpeak-NG to talk"""

        voices = {
            "English": "en",
            "German": "de",
            "French": "fr",
            "Dutch": "nl",
            "Spanish": "es",
            "Italian": "it",
            "Hindi": "hi",
            "Russian": "ru",
            "Croatian": "hr"
        }

        result = subprocess.run(
            ["espeak-ng", "-v", voices.get(language, 'en'), "--stdout", text],
            capture_output=True,
            check=True
        )

        wavsynth = result.stdout
        filename = f'_audio_{interaction.user.id}_{uuid.uuid4().hex}.wav'
        with open(filename, 'wb') as f:
            f.write(wavsynth)
        await interaction.response.send_message(file=nextcord.File(filename, 'TTS.wav'))
        os.remove(filename)

def setup(client):
    client.add_cog(TTS(client))