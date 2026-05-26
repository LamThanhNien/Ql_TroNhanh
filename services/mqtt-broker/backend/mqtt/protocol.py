import struct

CONNACK = b"\x20\x02\x00\x00"
PINGRESP = b"\xD0\x00"


def encode_remaining_length(value: int) -> bytes:
    if value < 0:
        raise ValueError("remaining length must be non-negative")
    out = bytearray()
    while True:
        encoded = value % 128
        value //= 128
        if value > 0:
            encoded |= 0x80
        out.append(encoded)
        if value == 0:
            break
    return bytes(out)


def decode_remaining_length(data, start=1):
    """Decode MQTT variable-length encoding. Returns (value, next_index)."""
    multiplier = 1
    value = 0
    idx = start
    while idx < len(data):
        byte = data[idx]
        idx += 1
        value += (byte & 0x7F) * multiplier
        multiplier *= 128
        if not (byte & 0x80):
            break
    return value, idx


def parse_client_id(packet):
    """Extract client ID from an MQTT CONNECT packet. Returns '' on failure."""
    try:
        if not packet or packet[0] != 0x10:
            return ""

        _, idx = decode_remaining_length(packet)

        if idx + 2 > len(packet):
            return ""
        proto_len = struct.unpack(">H", packet[idx:idx + 2])[0]
        idx += 2 + proto_len

        idx += 4  # protocol version + flags + keepalive

        if idx + 2 > len(packet):
            return ""
        client_id_len = struct.unpack(">H", packet[idx:idx + 2])[0]
        idx += 2

        if idx + client_id_len > len(packet):
            return ""
        return packet[idx:idx + client_id_len].decode("utf-8", errors="ignore").strip()
    except Exception:
        return ""


def parse_publish(packet):
    """
    Parse MQTT PUBLISH packet.
    Returns dict with: topic (str), payload (bytes), qos (int), packet_id (int|None), dup (bool), retain (bool)
    """
    try:
        if len(packet) < 4:
            return None

        ptype = (packet[0] >> 4) & 0x0F
        if ptype != 3:
            return None

        flags = packet[0] & 0x0F
        qos = (flags >> 1) & 0x03
        dup = bool(flags & 0x08)
        retain = bool(flags & 0x01)

        _, idx = decode_remaining_length(packet)

        if idx + 2 > len(packet):
            return None
        topic_len = struct.unpack(">H", packet[idx:idx + 2])[0]
        idx += 2

        if idx + topic_len > len(packet):
            return None
        topic = packet[idx:idx + topic_len].decode("utf-8", errors="ignore")
        idx += topic_len

        packet_id = None
        if qos > 0:
            if idx + 2 > len(packet):
                return None
            packet_id = struct.unpack(">H", packet[idx:idx + 2])[0]
            idx += 2

        payload = bytes(packet[idx:])
        return {
            "topic": topic,
            "payload": payload,
            "qos": qos,
            "packet_id": packet_id,
            "dup": dup,
            "retain": retain,
        }
    except Exception:
        return None


def parse_subscribe(packet):
    """Parse MQTT SUBSCRIBE packet. Returns (packet_id, topics) or None."""
    try:
        if len(packet) < 8:
            return None
        ptype = (packet[0] >> 4) & 0x0F
        if ptype != 8:
            return None

        _, idx = decode_remaining_length(packet)
        if idx + 2 > len(packet):
            return None

        packet_id = struct.unpack(">H", packet[idx:idx + 2])[0]
        idx += 2

        topics = []
        while idx + 3 <= len(packet):
            topic_len = struct.unpack(">H", packet[idx:idx + 2])[0]
            idx += 2
            if idx + topic_len + 1 > len(packet):
                break
            topic = packet[idx:idx + topic_len].decode("utf-8", errors="ignore")
            idx += topic_len
            qos = packet[idx]
            idx += 1
            topics.append((topic, qos))

        return packet_id, topics
    except Exception:
        return None


def build_puback(packet_id: int) -> bytes:
    return b"\x40\x02" + struct.pack(">H", int(packet_id) & 0xFFFF)


def build_suback(packet_id: int, return_codes=None) -> bytes:
    if return_codes is None:
        return_codes = [0x00]
    payload = bytes(int(c) & 0xFF for c in return_codes)
    remaining = 2 + len(payload)
    return b"\x90" + encode_remaining_length(remaining) + struct.pack(">H", int(packet_id) & 0xFFFF) + payload


def build_publish(topic: str, payload: bytes, qos: int = 0, packet_id: int = None, retain: bool = False, dup: bool = False) -> bytes:
    topic_bytes = topic.encode("utf-8")
    payload_bytes = payload if isinstance(payload, (bytes, bytearray)) else str(payload).encode("utf-8")

    fixed = 0x30
    if retain:
        fixed |= 0x01
    if qos == 1:
        fixed |= 0x02
    if qos == 2:
        fixed |= 0x04
    if dup:
        fixed |= 0x08

    variable = struct.pack(">H", len(topic_bytes)) + topic_bytes
    if qos > 0:
        if packet_id is None:
            packet_id = 1
        variable += struct.pack(">H", int(packet_id) & 0xFFFF)

    remaining = len(variable) + len(payload_bytes)
    return bytes([fixed]) + encode_remaining_length(remaining) + variable + payload_bytes


def parse_connect(packet):
    """
    Parse an MQTT CONNECT packet.
    Returns dict: {client_id: str, username: str|None, password: str|None}.
    Returns None on malformed input.
    """
    try:
        if not packet or packet[0] != 0x10:
            return None
        _, idx = decode_remaining_length(packet)

        if idx + 2 > len(packet):
            return None
        proto_len = struct.unpack(">H", packet[idx:idx + 2])[0]
        idx += 2 + proto_len

        if idx + 4 > len(packet):
            return None
        idx += 1  # level
        flags = packet[idx]
        idx += 1
        idx += 2  # keepalive

        has_user = bool(flags & 0x80)
        has_pass = bool(flags & 0x40)

        if idx + 2 > len(packet):
            return None
        cid_len = struct.unpack(">H", packet[idx:idx + 2])[0]
        idx += 2
        if idx + cid_len > len(packet):
            return None
        client_id = packet[idx:idx + cid_len].decode("utf-8", errors="ignore")
        idx += cid_len

        username = None
        password = None

        if has_user:
            if idx + 2 > len(packet):
                return None
            ulen = struct.unpack(">H", packet[idx:idx + 2])[0]
            idx += 2
            if idx + ulen > len(packet):
                return None
            username = packet[idx:idx + ulen].decode("utf-8", errors="ignore")
            idx += ulen

        if has_pass:
            if idx + 2 > len(packet):
                return None
            plen = struct.unpack(">H", packet[idx:idx + 2])[0]
            idx += 2
            if idx + plen > len(packet):
                return None
            password = packet[idx:idx + plen].decode("utf-8", errors="ignore")
            idx += plen

        return {"client_id": client_id, "username": username, "password": password}
    except Exception:
        return None


def extract_packets(buffer):
    """Split a byte buffer into individual complete MQTT packets. Returns (packets, remainder)."""
    packets = []
    idx = 0

    while idx < len(buffer):
        if idx + 2 > len(buffer):
            break

        remaining, data_start = decode_remaining_length(buffer, idx + 1)
        total = (data_start - idx) + remaining

        if idx + total > len(buffer):
            break

        packets.append(bytes(buffer[idx:idx + total]))
        idx += total

    return packets, bytes(buffer[idx:])
