# RDAccess: Remote Desktop Accessibility for NVDA
# Copyright 2026 Leonard de Ruijter <alderuijter@gmail.com>
# License: GNU General Public License version 2.0 or later

"""Tests for the protocol version handshake and the legacy frames a 2.x peer opens with.

Two in-process handlers are wired write-to-receive to simulate a connection.
Dispatch is synchronous, so a "pump" that forwards captured writes drains the
conversation deterministically.
"""

from __future__ import annotations

import unittest

from lib import protocol
from lib.protocol.messages import CHANNEL_NAMES, PROTOCOL_VERSION, RdMessageType

from tests._fakes import (
	LEGACY_LANGUAGE_PUSH,
	LEGACY_LANGUAGE_REQUEST,
	LEGACY_PROTOCOL_VERSION_PUSH,
	LEGACY_SPEAK_FRAME,
	LEGACY_SPEAK_FRAME_NEWLINE_BRACE,
	FakeHandlerBase,
	speakLine,
)


class ConversingHandler(FakeHandlerBase):
	"""Speaks both directions: records SPEAK dispatches and serves LANGUAGE."""

	language = "nl"

	def __init__(self):
		self.speak_sequences: list[list] = []
		super().__init__()

	@protocol.commandHandler(RdMessageType.SPEAK)
	def _command_speak(self, sequence: list):
		self.speak_sequences.append(sequence)

	@protocol.attributeSender(protocol.SpeechAttribute.LANGUAGE)
	def _outgoing_language(self) -> str:
		return self.language

	@protocol.attributeReceiver(protocol.SpeechAttribute.LANGUAGE, defaultValue="en")
	def _incoming_language(self, value: str) -> str:
		return value


def _pump(a: ConversingHandler, b: ConversingHandler, maxRounds: int = 10):
	"""Forward captured writes between both handlers until the conversation settles."""
	for _ in range(maxRounds):
		aOut = a._dev.writes[:]
		bOut = b._dev.writes[:]
		a._dev.writes.clear()
		b._dev.writes.clear()
		if not aOut and not bOut:
			return
		for data in aOut:
			b._onReceive(data)
		for data in bOut:
			a._onReceive(data)
	raise AssertionError("Conversation did not settle")


class TestHandshake(unittest.TestCase):
	def setUp(self):
		self.handler = ConversingHandler()
		self.addCleanup(self.handler.terminate)

	def test_push_protocol_version_writes_json_handshake(self):
		self.handler.pushProtocolVersion()
		self.assertEqual(len(self.handler._dev.writes), 1)
		self.assertEqual(
			self.handler._serializer.deserialize(self.handler._dev.writes[0]),
			{
				"type": RdMessageType.PROTOCOL_VERSION.value,
				"version": PROTOCOL_VERSION,
				"channel": CHANNEL_NAMES[protocol.DriverType.SPEECH],
			},
		)


class TestPeerInterop(unittest.TestCase):
	def _connect(self, a: ConversingHandler, b: ConversingHandler):
		a.pushProtocolVersion()
		b.pushProtocolVersion()
		_pump(a, b)

	def test_two_peers_exchange_speech_in_json(self):
		a = ConversingHandler()
		self.addCleanup(a.terminate)
		b = ConversingHandler()
		self.addCleanup(b.terminate)
		self._connect(a, b)

		a.sendMessage(RdMessageType.SPEAK, sequence=["json speech"])
		self.assertEqual(a._dev.writes[0][0:1], b"{")
		_pump(a, b)
		self.assertEqual(b.speak_sequences, [["json speech"]])

	def test_two_peers_attribute_roundtrip_in_json(self):
		a = ConversingHandler()
		self.addCleanup(a.terminate)
		b = ConversingHandler()
		self.addCleanup(b.terminate)
		b.language = "de"
		self._connect(a, b)

		a.requestRemoteAttribute(protocol.SpeechAttribute.LANGUAGE)
		_pump(a, b)
		value = a._attributeValueProcessor.getValue(
			protocol.SpeechAttribute.LANGUAGE,
			fallBackToDefault=False,
		)
		self.assertEqual(value, "de")


class TestLegacyCommandFrames(unittest.TestCase):
	"""A 2.x peer's legacy command frames are skipped; JSON after them still dispatches."""

	def setUp(self):
		self.handler = ConversingHandler()
		self.addCleanup(self.handler.terminate)

	def test_legacy_speak_frame_then_json_dispatches_only_json(self):
		self.handler._onReceive(LEGACY_SPEAK_FRAME + speakLine(["json"]))
		self.assertEqual(self.handler.speak_sequences, [["json"]])

	def test_split_legacy_speak_frame_then_json_dispatches_only_json(self):
		split = len(LEGACY_SPEAK_FRAME) // 2
		self.handler._onReceive(LEGACY_SPEAK_FRAME[:split])
		self.handler._onReceive(LEGACY_SPEAK_FRAME[split:] + speakLine(["json"]))
		self.assertEqual(self.handler.speak_sequences, [["json"]])

	def test_legacy_frame_containing_newline_brace_is_skipped_by_length(self):
		self.handler._onReceive(LEGACY_SPEAK_FRAME_NEWLINE_BRACE + speakLine(["json"]))
		self.assertEqual(self.handler.speak_sequences, [["json"]])


class TestLegacyAttributeFrames(unittest.TestCase):
	"""A 2.x peer's legacy attribute pushes are requested again in JSON, never decoded."""

	def setUp(self):
		self.handler = ConversingHandler()
		self.addCleanup(self.handler.terminate)

	def test_pending_pushed_attribute_is_requested_again_in_json(self):
		self.handler._attributeValueProcessor.setAttributeRequestPending(protocol.SpeechAttribute.LANGUAGE)
		self.handler._onReceive(LEGACY_PROTOCOL_VERSION_PUSH + LEGACY_LANGUAGE_PUSH)
		self.assertEqual(
			[self.handler._serializer.deserialize(w) for w in self.handler._dev.writes],
			[{"type": RdMessageType.ATTRIBUTE_REQUEST.value, "attribute": "language"}],
		)
		with self.assertRaises(KeyError):
			self.handler._attributeValueProcessor.getValue(
				protocol.SpeechAttribute.LANGUAGE,
				fallBackToDefault=False,
			)

	def test_protocol_version_push_writes_nothing(self):
		self.handler._onReceive(LEGACY_PROTOCOL_VERSION_PUSH)
		self.assertEqual(self.handler._dev.writes, [])


class PeerRecorder(ConversingHandler):
	"""Records calls of the peer hooks."""

	def __init__(self):
		self.legacyOnlyPeerCalls = 0
		self.speakSequencesAtIdentification: list[list] = []
		super().__init__()

	def _handlePeerIdentified(self):
		self.speakSequencesAtIdentification.append(self.speak_sequences[:])

	def _handleLegacyOnlyPeer(self):
		self.legacyOnlyPeerCalls += 1


class TestPeerIdentification(unittest.TestCase):
	def setUp(self):
		self.handler = PeerRecorder()
		self.addCleanup(self.handler.terminate)

	def test_legacy_protocol_version_push_identifies_peer(self):
		self.handler._onReceive(LEGACY_PROTOCOL_VERSION_PUSH)
		self.assertTrue(self.handler._peerIdentified)

	def test_json_line_identifies_peer(self):
		self.handler._onReceive(speakLine(["json"]))
		self.assertTrue(self.handler._peerIdentified)

	def test_legacy_attribute_request_does_not_identify_peer(self):
		self.handler._onReceive(LEGACY_LANGUAGE_REQUEST)
		self.assertFalse(self.handler._peerIdentified)

	def test_legacy_speak_frame_does_not_identify_peer(self):
		self.handler._onReceive(LEGACY_SPEAK_FRAME)
		self.assertFalse(self.handler._peerIdentified)

	def test_legacy_protocol_version_push_calls_hook_once(self):
		self.handler._onReceive(LEGACY_PROTOCOL_VERSION_PUSH)
		self.handler._onReceive(LEGACY_PROTOCOL_VERSION_PUSH)
		self.assertEqual(len(self.handler.speakSequencesAtIdentification), 1)

	def test_json_line_calls_hook_once(self):
		self.handler._onReceive(speakLine(["first"]))
		self.handler._onReceive(speakLine(["second"]))
		self.assertEqual(len(self.handler.speakSequencesAtIdentification), 1)

	def test_json_line_after_legacy_protocol_version_push_does_not_call_hook_again(self):
		self.handler._onReceive(LEGACY_PROTOCOL_VERSION_PUSH + speakLine(["json"]))
		self.assertEqual(len(self.handler.speakSequencesAtIdentification), 1)

	def test_hook_runs_before_first_json_line_is_dispatched(self):
		self.handler._onReceive(speakLine(["json"]))
		self.assertEqual(self.handler.speakSequencesAtIdentification, [[]])
		self.assertEqual(self.handler.speak_sequences, [["json"]])

	def test_legacy_attribute_request_does_not_call_hook(self):
		self.handler._onReceive(LEGACY_LANGUAGE_REQUEST)
		self.assertEqual(self.handler.speakSequencesAtIdentification, [])

	def test_legacy_speak_frame_does_not_call_hook(self):
		self.handler._onReceive(LEGACY_SPEAK_FRAME)
		self.assertEqual(self.handler.speakSequencesAtIdentification, [])


class TestLegacyOnlyPeerDetection(unittest.TestCase):
	def setUp(self):
		self.handler = PeerRecorder()
		self.addCleanup(self.handler.terminate)

	def test_legacy_speak_frame_on_fresh_handler_calls_hook_once(self):
		self.handler._onReceive(LEGACY_SPEAK_FRAME)
		self.handler._onReceive(LEGACY_SPEAK_FRAME)
		self.assertEqual(self.handler.legacyOnlyPeerCalls, 1)

	def test_push_after_detection_sends_no_request(self):
		self.handler._onReceive(LEGACY_SPEAK_FRAME)
		self.handler._attributeValueProcessor.setAttributeRequestPending(protocol.SpeechAttribute.LANGUAGE)
		self.handler._onReceive(LEGACY_LANGUAGE_PUSH)
		self.assertEqual(self.handler._dev.writes, [])

	def test_protocol_version_push_then_attribute_push_does_not_call_hook(self):
		self.handler._onReceive(LEGACY_PROTOCOL_VERSION_PUSH + LEGACY_LANGUAGE_PUSH)
		self.assertEqual(self.handler.legacyOnlyPeerCalls, 0)

	def test_attribute_request_on_fresh_handler_does_not_call_hook(self):
		self.handler._onReceive(LEGACY_LANGUAGE_REQUEST)
		self.assertEqual(self.handler.legacyOnlyPeerCalls, 0)

	def test_json_line_then_legacy_speak_frame_does_not_call_hook(self):
		self.handler._onReceive(speakLine(["json"]) + LEGACY_SPEAK_FRAME)
		self.assertEqual(self.handler.legacyOnlyPeerCalls, 0)


if __name__ == "__main__":
	unittest.main()
