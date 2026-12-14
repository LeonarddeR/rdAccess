# RDAccess: Remote Desktop Accessibility for NVDA
# Copyright 2026 Leonard de Ruijter <alderuijter@gmail.com>
# License: GNU General Public License version 2.0 or later

"""Unit tests for outgoing message construction in RemoteProtocolHandler."""

from __future__ import annotations

import unittest

from lib import protocol

import tests  # noqa: F401 — bootstrap sys.path + stubs
from tests._fakes import FakeHandlerBase


class _HandlerWithLanguageReceiver(FakeHandlerBase):
	"""Adds a LANGUAGE attributeReceiver so attribute receipt can be tested."""

	@protocol.attributeReceiver(protocol.SpeechAttribute.LANGUAGE, defaultValue="en")
	def _incoming_language(self, value: str) -> str:
		return value


class _HandlerWithRecordingCommandHandler(FakeHandlerBase):
	"""Adds a SPEAK commandHandler that records the sequence it receives."""

	def __init__(self):
		super().__init__()
		self.receivedSequences: list[list] = []

	@protocol.commandHandler(protocol.RdMessageType.SPEAK)
	def _handle_speak(self, sequence: list):
		self.receivedSequences.append(sequence)


class TestSendWireFormat(unittest.TestCase):
	"""sendMessage writes one JSON line per message."""

	def setUp(self):
		self.handler = FakeHandlerBase()
		self.addCleanup(self.handler.terminate)

	def test_send_message_writes_json_line(self):
		self.handler.sendMessage(protocol.RdMessageType.SPEAK, sequence=["abc"])

		self.assertEqual(len(self.handler._dev.writes), 1)
		written = self.handler._dev.writes[0]
		self.assertTrue(written.endswith(b"\n"))
		self.assertEqual(
			self.handler._serializer.deserialize(written),
			{"type": "speak", "sequence": ["abc"]},
		)

	def test_send_message_without_fields(self):
		"""CANCEL writes a line with only its type."""
		self.handler.sendMessage(protocol.RdMessageType.CANCEL)

		written = self.handler._dev.writes[0]
		self.assertEqual(self.handler._serializer.deserialize(written), {"type": "cancel"})


class TestLargePayloadRoundtrip(unittest.TestCase):
	"""Large payloads encode/decode correctly through _onReceive."""

	def setUp(self):
		self.sender = FakeHandlerBase()
		self.receiver = _HandlerWithRecordingCommandHandler()
		self.addCleanup(self.sender.terminate)
		self.addCleanup(self.receiver.terminate)

	def test_large_payload_roundtrip_via_on_receive(self):
		"""Feeding large written bytes into _onReceive dispatches the sequence intact."""
		sequence = ["x" * 300]
		self.sender.sendMessage(protocol.RdMessageType.SPEAK, sequence=sequence)

		wire_bytes = self.sender._dev.writes[0]
		self.receiver._onReceive(wire_bytes)

		self.assertEqual(self.receiver.receivedSequences, [sequence])


class TestSetRemoteAttribute(unittest.TestCase):
	"""setRemoteAttribute wire format."""

	def setUp(self):
		self.handler = FakeHandlerBase()
		self.addCleanup(self.handler.terminate)

	def test_set_remote_attribute_writes_attribute_value_line(self):
		self.handler.setRemoteAttribute("language", "nl")

		self.assertEqual(len(self.handler._dev.writes), 1)
		self.assertEqual(
			self.handler._serializer.deserialize(self.handler._dev.writes[0]),
			{"type": "attribute_value", "attribute": "language", "value": "nl"},
		)


class TestRequestRemoteAttribute(unittest.TestCase):
	"""requestRemoteAttribute wire format and duplicate suppression."""

	def setUp(self):
		self.handler = FakeHandlerBase()
		self.addCleanup(self.handler.terminate)

	def test_request_remote_attribute_writes_attribute_request_line(self):
		self.handler.requestRemoteAttribute("language")

		self.assertEqual(len(self.handler._dev.writes), 1)
		self.assertEqual(
			self.handler._serializer.deserialize(self.handler._dev.writes[0]),
			{"type": "attribute_request", "attribute": "language"},
		)

	def test_request_remote_attribute_sets_pending(self):
		"""requestRemoteAttribute marks the attribute request as pending."""
		self.handler.requestRemoteAttribute("language")

		self.assertTrue(
			self.handler._attributeValueProcessor.isAttributeRequestPending("language"),
		)

	def test_duplicate_request_suppressed(self):
		"""Second requestRemoteAttribute for the same pending attribute does not write again."""
		self.handler.requestRemoteAttribute("language")
		writes_after_first = len(self.handler._dev.writes)

		self.handler.requestRemoteAttribute("language")
		writes_after_second = len(self.handler._dev.writes)

		self.assertEqual(writes_after_first, writes_after_second)


class TestPendingClearedOnReceipt(unittest.TestCase):
	"""Pending flag clears and value is stored when the attribute value arrives."""

	def setUp(self):
		self.handler = _HandlerWithLanguageReceiver()
		self.addCleanup(self.handler.terminate)

	def test_pending_cleared_after_value_received(self):
		"""isAttributeRequestPending returns False after the attribute value is processed."""
		attr = protocol.SpeechAttribute.LANGUAGE
		self.handler.requestRemoteAttribute(attr)
		self.assertTrue(self.handler._attributeValueProcessor.isAttributeRequestPending(attr))

		self.handler._attributeValueProcessor(attr, "nl")

		self.assertFalse(self.handler._attributeValueProcessor.isAttributeRequestPending(attr))

	def test_value_stored_after_receipt(self):
		"""getValue returns the parsed value after the attribute has been pushed."""
		attr = protocol.SpeechAttribute.LANGUAGE
		self.handler.requestRemoteAttribute(attr)

		self.handler._attributeValueProcessor(attr, "nl")

		value = self.handler._attributeValueProcessor.getValue(attr, fallBackToDefault=False)
		self.assertEqual(value, "nl")

	def test_pending_cleared_and_value_stored_without_prior_request(self):
		"""Attribute receipt without a prior request still stores the value and leaves pending=False."""
		attr = protocol.SpeechAttribute.LANGUAGE
		# No requestRemoteAttribute call — just a push from the remote side
		self.handler._attributeValueProcessor(attr, "en-GB")

		self.assertFalse(self.handler._attributeValueProcessor.isAttributeRequestPending(attr))
		value = self.handler._attributeValueProcessor.getValue(attr, fallBackToDefault=False)
		self.assertEqual(value, "en-GB")


if __name__ == "__main__":
	unittest.main()
