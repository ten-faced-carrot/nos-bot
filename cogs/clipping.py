
import os
import nextcord
from typing import cast
from nextcord.ext import commands
from nextcord_dave_receive import DaveVoiceClient # I have had to commit unforgivable sins
from nextcord_dave_receive.recorder import SpeakerRecorder
from utils import db
from models.gdpr_consent import Consent
import av
import av.filter

def mix_audio_tracks(input_paths: list[str], output_path: str, codec: str = "aac", sample_rate: int = 44100):
    if not input_paths:
        raise ValueError("Provide at least one input audio file.")

    containers = [av.open(path) for path in input_paths]
    streams = [c.streams.audio[0] for c in containers]
    
    out = av.open(output_path, mode="w")
    out_stream = out.add_stream(codec, rate=sample_rate)

    # 1. Set up the filter graph for N inputs
    graph = av.filter.Graph()
    sources = [graph.add_abuffer(template=s) for s in streams]
    
    # 'normalize=0' prevents FFmpeg from dividing volume by the number of tracks
    amix = graph.add(
        "amix",
        args=f"inputs={len(sources)}:duration=longest:dropout_transition=0:normalize=0"
    )
    sink = graph.add("abuffersink")

    for idx, src in enumerate(sources):
        src.link_to(amix, input_idx=idx)
    amix.link_to(sink)
    graph.configure()

    # 2. Stream and mix frames from all inputs
    iterators = [c.decode(s) for c, s in zip(containers, streams)]
    active = [True] * len(iterators)

    while any(active):
        for i, it in enumerate(iterators):
            if not active[i]:
                continue
            try:
                sources[i].push(next(it))
            except StopIteration:
                sources[i].push(None)  # Signal end-of-stream for this track
                active[i] = False

        # Pull mixed audio frames as soon as they are ready
        while True:
            try:
                frame = sink.pull()
                for packet in out_stream.encode(frame):
                    out.mux(packet)
            except (av.BlockingIOError, av.EOFError):
                break

    # 3. Flush remaining packets and close files
    for packet in out_stream.encode(None):
        out.mux(packet)

    out.close()
    for c in containers:
        c.close()

recorder = SpeakerRecorder()

class Clipping(commands.Cog):
    def __init__(self, client: commands.AutoShardedBot):
        self.client = client
        super().__init__()


    @nextcord.slash_command()
    async def stoprecord(self, ctx):
        recorder.finish()
        nPaths = []
        try:
            for file in os.listdir("recordings"):
                nPaths.append(os.path.join("recordings", file))
            mix_audio_tracks(nPaths, "out.m4a")
            for file in nPaths:
                os.remove(file)

            await ctx.response.send_message("Recording saved", file=nextcord.File("out.m4a", filename="clip.m4a"))
        finally:
            if os.path.isfile("out.m4a"):os.remove("out.m4a")
    @nextcord.slash_command()
    async def record(self, ctx: nextcord.Interaction):
        if not ctx.user.voice:
            return await ctx.response.send_message(":x: You must be in a voice channel to use this command", ephemeral=True)
        vc = ctx.guild.voice_client

        if vc and vc.channel != ctx.user.voice.channel:
            return await ctx.response.send_message(":x: I can only be in one channel at a time.", ephemeral=True)
        await ctx.user.voice.channel.connect(cls=DaveVoiceClient)
        vc = ctx.guild.voice_client
        timestamps = {}
        recorder.start()
        
        async def receive_audio(member, opus_data, timestamp):
            interm = await db.raw_execute("SELECT record_consent FROM users WHERE id=?", (member.id, ))
            if not interm:
                return
            rcons = (interm)[0][0]
            print(
                f"{member.display_name}: "
                f"{len(opus_data)} bytes at {timestamp / 48000:.3f}s. Recording?: {not not rcons}"

            )
            if rcons:
                recorder.write(member, opus_data)

        await vc.listen(receive_audio)
        await ctx.response.send_message(":red_circle: Started recording.", view=Consent())


def setup(client):
    client.add_cog(Clipping(client))