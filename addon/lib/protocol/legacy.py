# RDAccess: Remote Desktop Accessibility for NVDA
# Copyright 2026 Leonard de Ruijter <alderuijter@gmail.com>
# License: GNU General Public License version 2.0 or later

"""Legacy (protocol v1) frame parsing.

Protocol v1 frames messages as ``[driverType:1][command:1][payloadLen:2 LE][payload]``.
This module parses frame headers and attribute names. It never decodes payload values.
"""

from __future__ import annotations

import sys
from enum import IntEnum

ATTRIBUTE_SEPARATOR = b"`"


class GenericCommand(IntEnum):
	ATTRIBUTE = ord(b"@")


def parseFrame(message: bytes) -> tuple[int, bytes, bytes] | None:
	"""Parse one frame; returns ``(command, payload, rest)``, or ``None`` when incomplete."""
	if len(message) < 4:
		return None
	expectedLength = int.from_bytes(message[2:4], sys.byteorder)
	endOfPayload = 4 + expectedLength
	if len(message) < endOfPayload:
		return None
	return (message[1], message[4:endOfPayload], message[endOfPayload:])


def parseAttributePayload(payload: bytes) -> tuple[str, bool]:
	"""Parse an attribute frame's payload; returns the attribute name and whether a value follows it."""
	name, _sep, rawValue = payload[1:].partition(ATTRIBUTE_SEPARATOR)
	return (name.decode("ASCII"), bool(rawValue))
