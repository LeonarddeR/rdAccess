# RDAccess: Remote Desktop Accessibility for NVDA
# Copyright 2026 Leonard de Ruijter <alderuijter@gmail.com>
# License: GNU General Public License version 2.0 or later

"""Test doubles for exercising ``lib.protocol`` without NVDA or a real pipe."""

from __future__ import annotations

import sys
from typing import Any

from hwIo.base import IoBase
from lib import protocol


class FakeIo(IoBase):
	"""Captures written messages and serves scripted waitForRead results."""

	def __init__(self):
		self.writes: list[bytes] = []
		self.waitForReadResults: list[bool] = []
		self.closed = False

	def write(self, data: bytes):
		self.writes.append(data)

	def waitForRead(self, timeout: float) -> bool:
		if self.waitForReadResults:
			return self.waitForReadResults.pop(0)
		return False

	def close(self):
		self.closed = True


class FakeHandlerBase(protocol.RemoteProtocolHandler):
	"""Concrete RemoteProtocolHandler attached to a FakeIo device."""

	driverType = protocol.DriverType.SPEECH

	def __init__(self):
		super().__init__()
		self._dev = FakeIo()

	def _onReadError(self, error: int) -> bool:
		return False

	def _incoming_setting(self, attribute: protocol.AttributeT, value: Any):
		raise NotImplementedError


def buildMessage(driverType: int, command: int, payload: bytes = b"") -> bytes:
	"""Construct a wire message as the remote end would send it."""
	return bytes((
		driverType,
		command,
		*len(payload).to_bytes(length=2, byteorder=sys.byteorder, signed=False),
		*payload,
	))


def speakLine(sequence: list) -> bytes:
	"""JSON speak line as a peer sends it."""
	return protocol.RemoteProtocolHandler._serializer.serialize(
		type=protocol.RdMessageType.SPEAK,
		sequence=sequence,
	)


def attributeValueLine(attribute: str, value: Any) -> bytes:
	"""JSON attribute_value line as a peer sends it."""
	return protocol.RemoteProtocolHandler._serializer.serialize(
		type=protocol.RdMessageType.ATTRIBUTE_VALUE,
		attribute=attribute,
		value=value,
	)


# Legacy speech frames as RDAccess 2.1.1 sends them, byte for byte.
LEGACY_SPEAK_FRAME = b"SS\x18\x00\x80\x04\x95\r\x00\x00\x00\x00\x00\x00\x00]\x94\x8c\x06legacy\x94a."
"""Speak frame with the sequence ``["legacy"]``."""
LEGACY_SPEAK_FRAME_NEWLINE_BRACE = (
	b"SS\x16\x00\x80\x04\x95\x0b\x00\x00\x00\x00\x00\x00\x00]\x94\x8c\x04a\n{b\x94a."
)
"""Speak frame whose payload contains ``\\n{``."""
LEGACY_LANGUAGE_PUSH = b"S@\x1b\x00`language`\x80\x04\x95\x06\x00\x00\x00\x00\x00\x00\x00\x8c\x02nl\x94."
"""Push of the ``language`` attribute with the value ``"nl"``."""
LEGACY_LANGUAGE_REQUEST = b"S@\n\x00`language`"
"""Request for the ``language`` attribute."""
LEGACY_PROTOCOL_VERSION_PUSH = b"S@\x12\x00`protocolVersion`\x02"
"""Push of the ``protocolVersion`` attribute with the value 2."""
