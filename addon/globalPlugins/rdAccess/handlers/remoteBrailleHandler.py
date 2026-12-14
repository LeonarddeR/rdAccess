# RDAccess: Remote Desktop Accessibility for NVDA
# Copyright 2023 Leonard de Ruijter <alderuijter@gmail.com>
# License: GNU General Public License version 2.0 or later

import threading
import typing

import braille
import inputCore
from brailleViewer import postBrailleViewerToolToggledAction
from hwIo import IoThread
from logHandler import log

from ._remoteHandler import RemoteHandler

if typing.TYPE_CHECKING:
	from ....lib import nvdaCompat, protocol
else:
	import addonHandler

	addon: addonHandler.Addon = addonHandler.getCodeAddon()
	nvdaCompat = addon.loadModule("lib.nvdaCompat")
	protocol = addon.loadModule("lib.protocol")


class RemoteBrailleHandler(RemoteHandler[nvdaCompat.BrailleDisplayDriver]):
	driverType = protocol.DriverType.BRAILLE
	_queuedWrite: list[int] | None = None
	_queuedWriteLock: threading.Lock

	def __init__(self, ioThread: IoThread, pipeName: str):
		self._queuedWriteLock = threading.Lock()
		super().__init__(ioThread, pipeName)
		nvdaCompat.braille_decide_enabled.register(self._handleBrailleHandlerEnabled)
		nvdaCompat.braille_displayChanged.register(self._handleDriverChanged)
		postBrailleViewerToolToggledAction.register(self._handleDisplayDimensionChanges)
		inputCore.decide_executeGesture.register(self._handleExecuteGesture)

	def terminate(self):
		inputCore.decide_executeGesture.unregister(self._handleExecuteGesture)
		postBrailleViewerToolToggledAction.unregister(self._handleDisplayDimensionChanges)
		nvdaCompat.braille_displayChanged.unregister(self._handleDriverChanged)
		nvdaCompat.braille_decide_enabled.unregister(self._handleBrailleHandlerEnabled)
		super().terminate()

	def _get__driver(self):
		assert braille.handler is not None
		return braille.handler.display

	@protocol.attributeSender(protocol.BrailleAttribute.NUM_CELLS)
	def _outgoing_numCells(self, numCells=None) -> int:
		if numCells is None:
			# Use the display size of the local braille handler
			assert braille.handler is not None
			numCells = braille.handler.displaySize
		return numCells

	@protocol.attributeSender(protocol.BrailleAttribute.NUM_COLS)
	def _outgoing_numCols(self, numCols=None) -> int:
		if numCols is None:
			# Use the display dimensions of the local braille handler
			assert braille.handler is not None
			numCols = braille.handler.displayDimensions.numCols
		return numCols

	@protocol.attributeSender(protocol.BrailleAttribute.NUM_ROWS)
	def _outgoing_numRows(self, numRows=None) -> int:
		if numRows is None:
			# Use the display dimensions of the local braille handler
			assert braille.handler is not None
			numRows = braille.handler.displayDimensions.numRows
		return numRows

	@protocol.attributeSender(protocol.BrailleAttribute.GESTURE_MAP)
	def _outgoing_gestureMap(
		self,
		gestureMap: inputCore.GlobalGestureMap | None = None,
	) -> inputCore.GlobalGestureMap | None:
		if gestureMap is None:
			gestureMap = self._driver.gestureMap
		if gestureMap:
			export = gestureMap.export()
			gestureMap = inputCore.GlobalGestureMap(export)
			assert inputCore.manager is not None
			gestureMap.update(inputCore.manager.userGestureMap.export())
		return gestureMap

	@protocol.commandHandler(protocol.RdMessageType.DISPLAY)
	def _command_display(self, cells: list[int]):
		assert braille.handler is not None
		if braille.handler.displaySize > 0:
			with self._queuedWriteLock:
				self._queuedWrite = cells
			if not braille.handler.enabled and self.hasFocus:
				self._queueFunctionOnMainThread(self._performLocalWriteCells, _immediate=True)
			elif self._remoteSessionhasFocus is False:
				self.requestRemoteAttribute(protocol.GenericAttribute.TIME_SINCE_INPUT)

	def _performLocalWriteCells(self):
		with self._queuedWriteLock:
			data = self._queuedWrite
			self._queuedWrite = None
		if data:
			assert braille.handler is not None
			braille.handler._writeCells(data)

	def _handleRemoteSessionGainFocus(self):
		super()._handleRemoteSessionGainFocus()
		self._queueFunctionOnMainThread(self._performLocalWriteCells, _immediate=True)

	def _handleExecuteGesture(self, gesture):
		assert braille.handler is not None
		if (
			isinstance(gesture, nvdaCompat.BrailleDisplayGesture)
			and not braille.handler.enabled
			and self.hasFocus
		):
			cellIndexes = gesture.cellIndexes
			kwargs: dict[str, typing.Any] = {
				"source": gesture.source,
				"id": gesture.id,
				"routingIndex": max(cellIndexes) if cellIndexes else None,
				"cellIndexes": cellIndexes,
				"model": gesture.model,
			}
			if isinstance(gesture, nvdaCompat.BrailleInputGesture):
				kwargs["dots"] = gesture.dots
				kwargs["space"] = gesture.space
			try:
				self.sendMessage(protocol.RdMessageType.BRAILLE_INPUT, **kwargs)
				return False
			except OSError:
				log.warning("Error calling _handleExecuteGesture", exc_info=True)
		return True

	def _handleBrailleHandlerEnabled(self):
		return not self.hasFocus

	def _handleDriverChanged(self, display: nvdaCompat.BrailleDisplayDriver):
		self._handleDisplayDimensionChanges()
		super()._handleDriverChanged(display)
		self._attributeSenderStore(protocol.BrailleAttribute.GESTURE_MAP, gestureMap=display.gestureMap)

	def _handleDisplayDimensionChanges(self):
		self._attributeSenderStore(protocol.BrailleAttribute.NUM_CELLS)
		self._attributeSenderStore(protocol.BrailleAttribute.NUM_COLS)
		self._attributeSenderStore(protocol.BrailleAttribute.NUM_ROWS)

	def _handleNotifications(self, connected: bool):
		assert braille.handler is not None
		if not braille.handler.enabled:
			# There's no point in notifying of braille connections if the braille handler is disabled
			return
		super()._handleNotifications(connected)
