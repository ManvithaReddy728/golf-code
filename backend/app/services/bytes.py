from __future__ import annotations


def utf8_len(s: str) -> int:
    return len(s.encode("utf-8"))

