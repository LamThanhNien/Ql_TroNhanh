import struct

from mqtt.protocol import parse_connect


def _build_connect(client_id: str, username: str = None, password: str = None) -> bytes:
    proto = b"\x00\x04MQTT"
    level = b"\x04"
    flags = 0x02
    if username:
        flags |= 0x80
    if password:
        flags |= 0x40
    keepalive = b"\x00\x3c"
    var_header = proto + level + bytes([flags]) + keepalive

    def _lp(s: str) -> bytes:
        b = s.encode("utf-8")
        return struct.pack(">H", len(b)) + b

    payload = _lp(client_id)
    if username:
        payload += _lp(username)
    if password:
        payload += _lp(password)

    remaining = var_header + payload
    return bytes([0x10, len(remaining)]) + remaining


def test_parse_connect_no_auth():
    pkt = _build_connect("dev01")
    res = parse_connect(pkt)
    assert res["client_id"] == "dev01"
    assert res["username"] is None
    assert res["password"] is None


def test_parse_connect_with_auth():
    pkt = _build_connect("dev02", username="u1", password="p1")
    res = parse_connect(pkt)
    assert res["client_id"] == "dev02"
    assert res["username"] == "u1"
    assert res["password"] == "p1"
