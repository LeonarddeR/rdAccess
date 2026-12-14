# RDAccess: Remote Desktop Accessibility for NVDA
# Copyright 2026 Leonard de Ruijter <alderuijter@gmail.com>
# License: GNU General Public License version 2.0 or later

"""Unit tests for building a braille gesture from a ``braille_input`` message."""

from __future__ import annotations

import unittest

from lib import protocol
from lib.protocol.braille import BrailleInputGesture


def _gestureFromWire(**fields) -> BrailleInputGesture:
	"""Round-trip ``fields`` through a JSON ``braille_input`` line, as the server driver receives it."""
	serializer = protocol.RemoteProtocolHandler._serializer
	obj = serializer.deserialize(serializer.serialize(type=protocol.RdMessageType.BRAILLE_INPUT, **fields))
	del obj["type"]
	return BrailleInputGesture(**obj)


class TestCellIndexes(unittest.TestCase):
	def test_routing_index_only_addresses_one_cell(self):
		"""A 2.x peer sends only ``routingIndex``."""
		gesture = _gestureFromWire(source="fake", id="routing", routingIndex=5, model=None)
		self.assertEqual(gesture.cellIndexes, [5])

	def test_cell_indexes_win_over_routing_index(self):
		gesture = _gestureFromWire(
			source="fake",
			id="routing",
			routingIndex=5,
			cellIndexes=[2, 5],
			model=None,
		)
		self.assertEqual(gesture.cellIndexes, [2, 5])

	def test_no_cells(self):
		gesture = _gestureFromWire(source="fake", id="space", routingIndex=None, cellIndexes=None, model=None)
		self.assertIsNone(gesture.cellIndexes)


if __name__ == "__main__":
	unittest.main()
