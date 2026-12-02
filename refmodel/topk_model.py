"""Bit-oriented golden model for TopK HL v0.2 and LL v0.5 semantics."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from enum import IntEnum
from typing import Iterable, Sequence


class OutMode(IntEnum):
    INDEX_ONLY = 0
    VALUE_ONLY = 1
    INDEX_THEN_VALUE = 2
    VALUE_THEN_INDEX = 3


class EqualOrder(IntEnum):
    """DEC-005 polarity: 0 is original index ascending, 1 descending."""

    OLDER_FIRST = 0
    NEWER_FIRST = 1


@dataclass(frozen=True)
class RankedValue:
    value_bits: int
    index: int
    compare_bits: int


def bits_to_float(bits: int) -> float:
    return struct.unpack("!f", struct.pack("!I", bits & 0xFFFF_FFFF))[0]


def float_to_bits(value: float) -> int:
    return struct.unpack("!I", struct.pack("!f", value))[0]


def normalize_compare_bits(bits: int) -> int:
    """Normalize NaN to same-sign infinity and denormal to same-sign zero."""
    bits &= 0xFFFF_FFFF
    sign = bits & 0x8000_0000
    exponent = (bits >> 23) & 0xFF
    fraction = bits & 0x7F_FFFF
    if exponent == 0xFF and fraction != 0:
        return sign | 0x7F80_0000
    if exponent == 0 and fraction != 0:
        return sign
    return bits


def rank_values(
    values: Sequence[int],
    k: int,
    *,
    descending: bool,
    equal_order: EqualOrder = EqualOrder.OLDER_FIRST,
) -> list[RankedValue]:
    if not values:
        raise ValueError("N must be greater than zero")
    if k <= 0 or k > len(values) or k > 32768:
        raise ValueError("K must satisfy 1 <= K <= min(N, 32768)")

    ranked = [RankedValue(v & 0xFFFF_FFFF, i, normalize_compare_bits(v))
              for i, v in enumerate(values)]

    def key(item: RankedValue) -> tuple[float, int]:
        numeric = bits_to_float(item.compare_bits)
        primary = -numeric if descending else numeric
        tie = item.index if equal_order == EqualOrder.OLDER_FIRST else -item.index
        return primary, tie

    return sorted(ranked, key=key)[:k]


def round_slices(results: Sequence[RankedValue], width: int = 512) -> list[list[RankedValue]]:
    if width <= 0:
        raise ValueError("round width must be positive")
    return [list(results[i:i + width]) for i in range(0, len(results), width)]


def format_output(results: Sequence[RankedValue], mode: OutMode) -> list[int]:
    words: list[int] = []

    def append_segment(segment: Sequence[int]) -> None:
        words.extend(segment)
        words.extend([0] * ((-len(segment)) % 8))

    # LL v0.5 emits and beat-aligns segment(s) independently for every
    # native top-512 round, rather than buffering an entire batch.
    for current_round in round_slices(results):
        indices = [item.index & 0xFFFF_FFFF for item in current_round]
        values = [item.value_bits for item in current_round]
        if mode == OutMode.INDEX_ONLY:
            append_segment(indices)
        elif mode == OutMode.VALUE_ONLY:
            append_segment(values)
        elif mode == OutMode.INDEX_THEN_VALUE:
            append_segment(indices)
            append_segment(values)
        elif mode == OutMode.VALUE_THEN_INDEX:
            append_segment(values)
            append_segment(indices)
        else:
            raise ValueError(f"unsupported out_mode {mode}")
    return words


def pack_beats(words: Iterable[int], lanes: int = 8) -> list[int]:
    """Pack lane 0 into bits [31:0]; zero-fill only the observable output tail."""
    if lanes <= 0:
        raise ValueError("lanes must be positive")
    source = [word & 0xFFFF_FFFF for word in words]
    beats = []
    for base in range(0, len(source), lanes):
        beat = 0
        for lane, word in enumerate(source[base:base + lanes]):
            beat |= word << (32 * lane)
        beats.append(beat)
    return beats


def expected_job(
    batches: Sequence[Sequence[int]],
    k: int,
    *,
    descending: bool,
    equal_order: EqualOrder,
    out_mode: OutMode,
) -> list[list[int]]:
    return [format_output(rank_values(batch, k, descending=descending,
                                      equal_order=equal_order), out_mode)
            for batch in batches]
