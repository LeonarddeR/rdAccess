# RDAccess: Remote Desktop Accessibility for NVDA
# Copyright 2026 Leonard de Ruijter <alderuijter@gmail.com>
# License: GNU General Public License version 2.0 or later

"""Unit tests for RemoteProtocolHandler wire-framing (_onReceive)."""

from __future__ import annotations

import contextlib
import unittest

from lib import protocol
from lib.protocol.messages import RdMessageType

from tests._fakes import FakeHandlerBase, buildMessage, speakLine


class SpeakCapture(FakeHandlerBase):
	"""Records sequences delivered to the SPEAK command handler."""

	def __init__(self):
		# Initialise the capture list before super().__init__ so it is available
		# immediately after construction (super().__init__ is safe here — __new__
		# has already done all decorator registration).
		self.speak_sequences: list[list] = []
		self.cancel_calls: int = 0
		super().__init__()

	@protocol.commandHandler(RdMessageType.SPEAK)
	def _on_speak(self, sequence: list) -> None:
		self.speak_sequences.append(sequence)

	@protocol.commandHandler(RdMessageType.CANCEL)
	def _on_cancel(self) -> None:
		self.cancel_calls += 1


class TestCompleteMessage(unittest.TestCase):
	def setUp(self):
		self.handler = SpeakCapture()
		self.addCleanup(self.handler.terminate)

	def test_single_complete_message_exact_payload_content(self):
		sequence = ["\x00\x01\x02\x03", "second item"]
		self.handler._onReceive(speakLine(sequence))
		self.assertEqual(len(self.handler.speak_sequences), 1)
		self.assertEqual(self.handler.speak_sequences[0], sequence)


class TestPartialDelivery(unittest.TestCase):
	"""A line delivered in chunks dispatches once, after its last chunk."""

	def setUp(self):
		self.handler = SpeakCapture()
		self.addCleanup(self.handler.terminate)

	def test_three_way_split(self):
		"""Three chunks spanning the line → exactly one dispatch with the full payload."""
		sequence = ["0123456789abcdef"]
		msg = speakLine(sequence)
		split1 = 8
		split2 = 20
		self.handler._onReceive(msg[:split1])
		self.assertEqual(self.handler.speak_sequences, [])
		self.handler._onReceive(msg[split1:split2])
		self.assertEqual(self.handler.speak_sequences, [])
		self.handler._onReceive(msg[split2:])
		self.assertEqual(self.handler.speak_sequences, [sequence])

	def test_split_one_byte_before_end(self):
		"""All but the line separator in the first chunk."""
		sequence = ["xyz"]
		msg = speakLine(sequence)
		split = len(msg) - 1
		self.handler._onReceive(msg[:split])
		self.assertEqual(self.handler.speak_sequences, [])
		self.handler._onReceive(msg[split:])
		self.assertEqual(self.handler.speak_sequences, [sequence])


class TestCoalescedMessages(unittest.TestCase):
	"""Multiple complete lines arriving in a single _onReceive call."""

	def setUp(self):
		self.handler = SpeakCapture()
		self.addCleanup(self.handler.terminate)

	def test_two_complete_messages_both_dispatched(self):
		sequence1 = ["first"]
		sequence2 = ["second"]
		self.handler._onReceive(speakLine(sequence1) + speakLine(sequence2))
		self.assertEqual(self.handler.speak_sequences, [sequence1, sequence2])

	def test_three_complete_messages_all_dispatched_in_order(self):
		sequences = [["alpha"], ["beta"], ["gamma"]]
		msg = b"".join(speakLine(s) for s in sequences)
		self.handler._onReceive(msg)
		self.assertEqual(self.handler.speak_sequences, sequences)

	def test_coalesced_preserves_payload_content(self):
		sequence1 = ["\xff\xfe"]
		sequence2 = ["\x00"]
		self.handler._onReceive(speakLine(sequence1) + speakLine(sequence2))
		self.assertEqual(self.handler.speak_sequences[0], sequence1)
		self.assertEqual(self.handler.speak_sequences[1], sequence2)


class TestCoalescedPartial(unittest.TestCase):
	"""A complete line plus part of the next in one call; the remainder in a later call."""

	def setUp(self):
		self.handler = SpeakCapture()
		self.addCleanup(self.handler.terminate)

	def test_complete_plus_partial_then_remainder(self):
		sequence1 = ["complete"]
		sequence2 = ["partial-message-payload"]
		msg1 = speakLine(sequence1)
		msg2 = speakLine(sequence2)
		split_in_msg2 = len(msg2) // 2
		self.handler._onReceive(msg1 + msg2[:split_in_msg2])
		# message1 must have been dispatched; message2 not yet.
		self.assertEqual(self.handler.speak_sequences, [sequence1])
		self.handler._onReceive(msg2[split_in_msg2:])
		self.assertEqual(self.handler.speak_sequences, [sequence1, sequence2])

	def test_two_complete_then_partial_then_rest(self):
		"""Two complete lines, then a partial, then the rest of the partial."""
		sequences = [["one"], ["two"], ["three-is-the-long-one"]]
		msgs = [speakLine(s) for s in sequences]
		split = len(msgs[2]) // 2
		self.handler._onReceive(msgs[0] + msgs[1] + msgs[2][:split])
		self.assertEqual(self.handler.speak_sequences, [sequences[0], sequences[1]])
		self.handler._onReceive(msgs[2][split:])
		self.assertEqual(self.handler.speak_sequences, sequences)


class TestWrongDriverType(unittest.TestCase):
	"""A frame with the wrong driverType raises RuntimeError synchronously."""

	def setUp(self):
		self.handler = SpeakCapture()
		self.addCleanup(self.handler.terminate)

	def test_braille_drivertype_on_speech_handler_raises(self):
		msg = buildMessage(protocol.DriverType.BRAILLE, ord("S"), b"data")
		with self.assertRaises(RuntimeError):
			self.handler._onReceive(msg)

	def test_wrong_drivertype_no_dispatch(self):
		"""Even though an error is raised, no SPEAK handler should have fired."""
		msg = buildMessage(protocol.DriverType.BRAILLE, ord("S"), b"data")
		with contextlib.suppress(RuntimeError):
			self.handler._onReceive(msg)
		self.assertEqual(self.handler.speak_sequences, [])


class TestMessageWithoutFields(unittest.TestCase):
	"""A line with only a type dispatches; cancel carries no fields."""

	def setUp(self):
		self.handler = SpeakCapture()
		self.addCleanup(self.handler.terminate)

	def test_cancel_dispatches(self):
		self.handler._onReceive(b'{"type": "cancel"}\n')
		self.assertEqual(self.handler.cancel_calls, 1)

	def test_cancel_then_speak(self):
		self.handler._onReceive(b'{"type": "cancel"}\n' + speakLine(["after"]))
		self.assertEqual(self.handler.cancel_calls, 1)
		self.assertEqual(self.handler.speak_sequences, [["after"]])


class TestJsonLines(unittest.TestCase):
	"""JSON lines arriving on a connection."""

	def setUp(self):
		self.handler = SpeakCapture()
		self.addCleanup(self.handler.terminate)

	def test_json_line_dispatches(self):
		sequence = ["json hello"]
		self.handler._onReceive(speakLine(sequence))
		self.assertEqual(self.handler.speak_sequences, [sequence])

	def test_json_line_split_across_receives(self):
		line = speakLine(["split json line"])
		split = len(line) // 2
		self.handler._onReceive(line[:split])
		self.assertEqual(self.handler.speak_sequences, [])
		self.handler._onReceive(line[split:])
		self.assertEqual(self.handler.speak_sequences, [["split json line"]])

	def test_malformed_json_line_logged_not_raised(self):
		self.handler._onReceive(b"{not valid json}\n")
		self.assertEqual(self.handler.speak_sequences, [])

	def test_unknown_json_message_type_dropped(self):
		self.handler._onReceive(b'{"type": "no_such_type"}\n')
		self.assertEqual(self.handler.speak_sequences, [])

	def test_garbage_first_byte_still_raises(self):
		with self.assertRaises(RuntimeError):
			self.handler._onReceive(b"\x99garbage")


class TestProtocolVersionMessage(unittest.TestCase):
	def setUp(self):
		self.handler = SpeakCapture()
		self.addCleanup(self.handler.terminate)

	def test_channel_mismatch_rejected(self):
		"""A braille channel handshake on a speech handler logs an error."""
		from logHandler import log

		log.records.clear()
		self.handler._handleMessage(
			RdMessageType.PROTOCOL_VERSION,
			{"version": 2, "channel": "NVDA-BRAILLE"},
		)
		self.assertTrue(any("unexpected channel" in msg for _level, msg in log.records))

	def test_ping_is_noop(self):
		line = protocol.RemoteProtocolHandler._serializer.serialize(type=RdMessageType.PING)
		self.handler._onReceive(line)
		self.assertEqual(self.handler.speak_sequences, [])
		self.assertEqual(self.handler._dev.writes, [])


if __name__ == "__main__":
	unittest.main()
