"""Reused IPS codec from the v3 release tool."""

import hashlib


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def encode_ips(records: list[tuple[int, bytes]]) -> bytes:
    output = bytearray(b"PATCH")
    previous_end = -1
    for offset, payload in records:
        if not payload or len(payload) > 0xFFFF:
            raise ValueError("invalid IPS record size")
        if offset <= previous_end:
            raise ValueError("IPS records overlap or are not sorted")
        output += offset.to_bytes(3, "big")
        output += len(payload).to_bytes(2, "big")
        output += payload
        previous_end = offset + len(payload) - 1
    return bytes(output + b"EOF")


def decode_ips(data: bytes) -> list[tuple[int, bytes]]:
    if not data.startswith(b"PATCH") or not data.endswith(b"EOF"):
        raise ValueError("invalid IPS framing")
    cursor = 5
    end = len(data) - 3
    records: list[tuple[int, bytes]] = []
    while cursor < end:
        offset = int.from_bytes(data[cursor : cursor + 3], "big")
        size = int.from_bytes(data[cursor + 3 : cursor + 5], "big")
        cursor += 5
        if size == 0 or cursor + size > end:
            raise ValueError("invalid IPS record")
        records.append((offset, data[cursor : cursor + size]))
        cursor += size
    if cursor != end:
        raise ValueError("unexpected IPS trailing bytes")
    return records
