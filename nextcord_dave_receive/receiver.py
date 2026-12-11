"""
nextcord_dave_receiver - A nextcord extension library to implement listening for Discord Bots in Voice Channels with Discord's new DAVE (Discord Audio & Video E2E-Encryption)

Don't be a creep with this.
"""
from __future__ import annotations
import dave
import asyncio
import inspect
import logging
import struct

from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

import nacl.secret

if TYPE_CHECKING:
    from nextcord import Member
    from nextcord.voice_client import VoiceClient

logging.basicConfig(level=logging.ERROR)
_log = logging.getLogger(__name__)
AudioCallback = Callable[
    ["Member", bytes, int],
    Awaitable[None] | None,
]

def parse_rtp_header(packet: bytes):
    """
    Parses the RTP Header
    """
    if len(packet) < 12:
        return None

    first = packet[0]

    if first >> 6 != 2:
        return None

    csrc_count = first & 0x0F
    has_extension = bool(first & 0x10)

    header_length = 12 + csrc_count * 4
    extension_data_length = 0

    if len(packet) < header_length:
        return None

    if has_extension:
        if len(packet) < header_length + 4:
            return None

        # Only the four-byte extension preamble is authenticated.
        _, extension_words = struct.unpack_from(
            ">HH", packet, header_length
        )

        extension_data_length = extension_words * 4
        header_length += 4

    if len(packet) < header_length + extension_data_length + 20:
        return None

    sequence, timestamp, ssrc = struct.unpack_from(
        ">HII", packet, 2
    )

    return (
        header_length,
        extension_data_length,
        sequence,
        timestamp,
        ssrc,
    )

class DaveReceiver:
    """Receive and decrypt incoming Discord voice audio."""

    def __init__(self, voice_client: VoiceClient, callback=None):
        
        self.voice_client = voice_client
        self.loop = voice_client.loop

        self._task: asyncio.Task | None = None
        self._running = False

        self._ssrc_users: dict[int, int] = {}
        self._callback: AudioCallback | None = callback

        self._transport_cipher = None

    @property
    def running(self) -> bool:
        return self._running

    def register_ssrc(self, ssrc: int, user_id: int) -> None:
        """Associate an incoming RTP SSRC with a Discord user."""
        self._ssrc_users[ssrc] = user_id

        e2ee = self.voice_client.e2ee_state
        if e2ee is not None:
            e2ee.add_recognised_user(user_id)

    def unregister_ssrc(self, ssrc: int) -> None:
        user_id = self._ssrc_users.get(ssrc, None)

        if user_id is not None:
            e2ee = self.voice_client.e2ee_state

            if e2ee is not None and user_id not in self._ssrc_users.values():
                e2ee.remove_recognised_user(user_id)
        _log.debug("Matched SSRC %d to user %d", ssrc, user_id)
    async def start(self, callback: AudioCallback) -> None:
        if self._running:
            raise RuntimeError("Receiver is already running.")

        if not self.voice_client.is_connected():
            raise RuntimeError("Voice client is not connected.")

        if self.voice_client.mode != "aead_xchacha20_poly1305_rtpsize":
            raise RuntimeError(
                f"Unsupported voice encryption mode: "
                f"{self.voice_client.mode}"
            )

        self._callback = callback
        self._transport_cipher = nacl.secret.Aead(
            bytes(self.voice_client.secret_key)
        )

        self._running = True
        self._task = asyncio.create_task(self._receive_loop())

        _log.info("Started DAVE voice receiver.")

    async def stop(self) -> None:
        self._running = False

        if self._task is not None:
            self._task.cancel()

            try:
                await self._task
            except asyncio.CancelledError:
                pass

            self._task = None

        self._callback = None
        self._transport_cipher = None

        _log.info("Stopped DAVE voice receiver.")

    def _decrypt_transport(self, packet: bytes, header_length: int):
        header = packet[:header_length]
        encrypted = packet[header_length:-4]

        nonce = bytearray(24)
        nonce[:4] = packet[-4:]

        key = bytes(self.voice_client.secret_key)

        if len(key) != 32:
            _log.error("Invalid voice secret key length: %d", len(key))
            return None

        try:
            cipher = nacl.secret.Aead(key)

            return cipher.decrypt(
                encrypted,
                header,
                bytes(nonce),
            )

        except Exception as exc:
            _log.debug("AEAD failure: %s", type(exc).__name__)
            return None

    async def _receive_loop(self):
        vc = self.voice_client

        received = 0

        while self._running:
            try:
                packet, address = await self.loop.sock_recvfrom(
                    vc.socket, 4096
                )

                received += 1
                if received % 100 == 0:
                    _log.info(
                        "Received %d UDP packets; latest size=%d",
                        received,
                        len(packet),
                    )

                await self._process_packet(packet)

            except asyncio.CancelledError:
                raise

            except Exception:
                _log.exception("Voice receive error")
    async def _process_packet(self, packet: bytes) -> None:
        parsed = parse_rtp_header(packet)

        if parsed is None:
            return

        (
            header_length,
            extension_data_length,
            sequence,
            timestamp,
            ssrc,
        ) = parsed

        if packet[1] & 0x7F != 120:
            return

        plaintext = self._decrypt_transport(packet, header_length)


        _log.debug(
            "Transport decrypted: ssrc=%d sequence=%d payload=%d bytes",
            ssrc,
            sequence,
            len(plaintext),
        )
        if plaintext is None:
            return

        # Remove RTP padding.
        if packet[0] & 0x20:
            if not plaintext:
                return

            padding_length = plaintext[-1]

            if padding_length == 0 or padding_length > len(plaintext):
                return

            plaintext = plaintext[:-padding_length]

        # Extension data is encrypted but is not part of the Opus frame.
        if extension_data_length:
            if len(plaintext) < extension_data_length:
                return

            plaintext = plaintext[extension_data_length:]
            _log.debug(
                "Transport decrypted: ssrc=%d sequence=%d payload=%d bytes",
                ssrc,
                sequence,
                len(plaintext),
            )
            if plaintext is None:
                return
        user_id = self._ssrc_users.get(ssrc)

        if user_id is None:
            _log.debug("Unknown SSRC: %d", ssrc)
            return

        guild = self.voice_client.guild
        member = guild.get_member(user_id) if guild else None

        if member is None:
            _log.debug("Member not found: %d", user_id)
            return

        e2ee = self.voice_client.e2ee_state

        if e2ee is None:
            _log.error("DAVE state unavailable")
            return

        # DAVE protocol version 0 means transport-only encryption.
        if e2ee._session.get_protocol_version() == 0:
            opus_data = plaintext
        else:
            decryptor = e2ee.get_decryptor(user_id)

            if decryptor is None:
                _log.debug(
                    "No DAVE decryptor available for user %d",
                    user_id,
                )
                return

            try:
                opus_data = decryptor.decrypt(
                    dave.MediaType.audio,
                    plaintext,
                )
            except Exception:
                _log.exception(
                    "DAVE decryption failed for user %d",
                    user_id,
                )
                return

        if opus_data is None:
            _log.debug("No audio produced for user %d", user_id)
            return

        if not opus_data:
            return

        _log.debug(
            "Received Opus audio: user=%s ssrc=%d bytes=%d",
            member.display_name,
            ssrc,
            len(opus_data),
        )

        callback = self._callback

        if callback is not None:
            try:
                result = callback(member, opus_data, timestamp)

                if inspect.isawaitable(result):
                    await result

            except Exception:
                _log.exception("Audio callback failed")