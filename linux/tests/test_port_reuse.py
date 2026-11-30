"""Tests for reusing an already listening whisper-server port."""

import socket

from fluidvoice_linux.stt.local_whisper import _port_is_open


def test_port_is_open_detects_listener():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]
    try:
        assert _port_is_open(port) is True
    finally:
        srv.close()


def test_port_is_open_false_for_closed_port():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    port = srv.getsockname()[1]
    srv.close()
    assert _port_is_open(port) is False
