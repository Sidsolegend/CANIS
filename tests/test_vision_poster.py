"""
test_vision_poster.py - the vision nodes' background POST workers must outlive a bad dashboard reply.

A real local socket server answers the first POST badly (slowly, or by hanging up) and the second one normally.
The second detection has to arrive: a worker that died on the first error would leave the robot blind until restart.
"""

import os
import socket
import sys
import threading
import time
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "vision")))

OK = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok"


def _make_poster(kind, url, monkeypatch):
    if kind == "yolo":
        import detect_yolo
        return detect_yolo.JsonPoster(url, ""), {"zone": "kitchen"}
    monkeypatch.setitem(sys.modules, "cv2", MagicMock())   # the POST worker does not use OpenCV
    import detect
    return detect.Poster(url, ""), "kitchen"


@pytest.mark.parametrize("kind", ["yolo", "aruco"])
@pytest.mark.parametrize("failure", ["slow", "hangs_up"])
def test_worker_survives_a_bad_reply_and_stops_cleanly(kind, failure, monkeypatch):
    first_seen, delivered = threading.Event(), threading.Event()
    held = []
    srv = socket.create_server(("127.0.0.1", 0))

    def serve():
        first, _ = srv.accept()
        first.recv(65536)
        if failure == "hangs_up":
            first.close()
        else:
            held.append(first)          # never answered: the worker's 1 s timeout fires
        first_seen.set()
        second, _ = srv.accept()
        second.recv(65536)
        second.sendall(OK)
        second.close()
        delivered.set()

    threading.Thread(target=serve, daemon=True).start()
    poster, item = _make_poster(kind, "http://127.0.0.1:%d/detect" % srv.getsockname()[1], monkeypatch)
    poster.start()
    poster.send(item)
    assert first_seen.wait(5)
    time.sleep(0.05)
    poster.send(item)
    assert delivered.wait(5), "the worker died on the first bad reply"
    poster.stop()
    poster.join(5)
    assert not poster.is_alive()
    srv.close()
