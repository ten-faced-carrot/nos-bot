
import av
import logging

from pathlib import Path

_log = logging.getLogger(__name__)


class SpeakerRecorder:
    def __init__(self, directory="recordings"):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

        self.tracks = {}
        self.recording = False

    def start(self):
        self.recording = True
        _log.info("Recording started")

    def stop(self):
        self.recording = False

        for track in self.tracks.values():
            track["container"].close()

        self.tracks.clear()
        _log.info("Recording stopped")

    def get_track(self, member):
        if member.id in self.tracks:
            return self.tracks[member.id]

        filename = self.directory / f"{member.id}.ogg"

        container = av.open(str(filename), mode="w", format="ogg")
        stream = container.add_stream("libopus", rate=48000)
        stream.layout = "stereo"

        track = {
            "container": container,
            "stream": stream,
            "decoder": av.CodecContext.create("opus", "r"),
        }

        self.tracks[member.id] = track

        _log.info("Recording speaker: %s", filename)

        return track

    def write(self, member, opus_data):
        if not self.recording or not opus_data:
            return

        track = self.get_track(member)

        try:
            packet = av.Packet(opus_data)

            for frame in track["decoder"].decode(packet):
                for encoded in track["stream"].encode(frame):
                    track["container"].mux(encoded)

        except Exception:
            _log.exception("Failed to record audio from %s", member)

    def finish(self):
        for track in self.tracks.values():
            try:
                for frame in track["decoder"].decode(None):
                    for encoded in track["stream"].encode(frame):
                        track["container"].mux(encoded)

                for encoded in track["stream"].encode(None):
                    track["container"].mux(encoded)

            except Exception:
                _log.exception("Failed to finalize recording")

            finally:
                track["container"].close()

        self.tracks.clear()
        self.recording = False
