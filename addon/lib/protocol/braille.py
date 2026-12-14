# RDAccess: Remote Desktop Accessibility for NVDA
# Copyright 2023 Leonard de Ruijter <alderuijter@gmail.com>
# License: GNU General Public License version 2.0 or later

from enum import StrEnum

from ..nvdaCompat import (
	BrailleDisplayGesture as _BrailleDisplayGesture,
	BrailleInputGesture as _BrailleInputGesture,
)


class BrailleAttribute(StrEnum):
	NUM_CELLS = "numCells"
	NUM_COLS = "numCols"
	NUM_ROWS = "numRows"
	GESTURE_MAP = "gestureMap"
	OBJECT_GESTURE_MAP = "_gestureMap"


class BrailleInputGesture(_BrailleDisplayGesture, _BrailleInputGesture):
	def __init__(
		self,
		source: str,
		id: str,
		routingIndex: int | None = None,
		cellIndexes: list[int] | None = None,
		model: str | None = None,
		dots: int = 0,
		space: bool = False,
		**kwargs,
	):
		"""``cellIndexes`` takes precedence; without it, ``routingIndex`` addresses a single cell."""
		super().__init__()
		self.source = source
		self.id = id
		if cellIndexes is None and routingIndex is not None:
			cellIndexes = [routingIndex]
		self.cellIndexes = cellIndexes
		self.model = model
		self.dots = dots
		self.space = space
		for attr, val in kwargs.items():
			setattr(self, attr, val)
