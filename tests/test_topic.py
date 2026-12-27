import struct
import unittest
import warnings
from unittest.mock import patch

from byond import topic


class TopicResponseTests(unittest.TestCase):
    def receive(self, *chunks):
        with patch('byond.topic.socket.create_connection') as connect:
            sock = connect.return_value
            sock.__enter__.return_value = sock
            sock.recv.side_effect = chunks
            return topic.send('localhost', 1234, '?status')

    def test_split_string(self):
        payload = b'items=' + b'a' * 31429
        header = struct.pack('>xcHc', b'\x83', len(payload) + 2, b'\x06')
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            result = self.receive(header, payload[:14475], payload[14475:])
        self.assertEqual(result, (b'\x06', {'items': ['a' * 31429]}))

    def test_split_header_and_float(self):
        header = struct.pack('>xcHc', b'\x83', 5, b'\x2a')
        payload = struct.pack('<f', 42.5)
        result = self.receive(header[:2], header[2:], payload[:1], payload[1:])
        self.assertEqual(result, (b'\x2a', 42.5))

    def test_early_eof_warns_and_keeps_partial_string(self):
        header = struct.pack('>xcHc', b'\x83', 12, b'\x06')
        with self.assertWarnsRegex(UserWarning, 'Possible truncated response'):
            result = self.receive(header, b'key=one', b'')
        self.assertEqual(result, (b'\x06', {'key': ['one']}))
