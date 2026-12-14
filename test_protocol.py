import json
import socket
import struct
import unittest

from protocol import send_message, recv_message, MAX_MESSAGE_SIZE


class TestProtocol(unittest.TestCase):
    def setUp(self):
        # socketpair работает на Linux/macOS и в Python 3.5+ на Windows 10+
        self.a, self.b = socket.socketpair()

    def tearDown(self):
        self.a.close()
        self.b.close()

    def test_send_recv_simple(self):
        send_message(self.a, {"cmd": "ping", "x": 1})
        msg = recv_message(self.b)
        self.assertEqual(msg, {"cmd": "ping", "x": 1})

    def test_header_big_endian(self):
        obj = {"a": "б"}
        send_message(self.a, obj)

        header = self.b.recv(4)
        (length,) = struct.unpack("!I", header)
        body = self.b.recv(length)

        self.assertEqual(json.loads(body.decode("utf-8")), obj)

    def test_too_large(self):
        self.a.sendall(struct.pack("!I", MAX_MESSAGE_SIZE + 1))
        with self.assertRaises(ValueError):
            recv_message(self.b)

    def test_bad_json(self):
        bad = b"{not json"
        self.a.sendall(struct.pack("!I", len(bad)) + bad)
        with self.assertRaises(ValueError):
            recv_message(self.b)

    def test_closed_socket_returns_none(self):
        self.a.close()
        self.assertIsNone(recv_message(self.b))


if __name__ == "__main__":
    unittest.main()