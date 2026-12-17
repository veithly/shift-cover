"""First-hit coverage by translated point sets, with sparse arbitrary-precision coordinates."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from operator import index


@dataclass(frozen=True, slots=True)
class Layer:
    """Targets first covered by one shift, encoded as little-endian bit blocks."""

    shift: int
    size: int
    blocks: tuple[tuple[int, int], ...]

    def indices(self) -> Iterator[int]:
        """Zero-based indices of this layer's hits, in ascending order."""
        for offset, bits in self.blocks:
            while bits:
                low = bits & -bits
                yield offset + low.bit_length() - 1
                bits ^= low


@dataclass(frozen=True, slots=True)
class Cover:
    """A compressed disjoint union. No materialized array of matching pairs is needed."""

    targets: range
    layers: tuple[Layer, ...]

    @property
    def missing(self) -> int:
        return len(self.targets) - sum(layer.size for layer in self.layers)

    def histogram(self) -> Counter[int]:
        return Counter({layer.shift: layer.size for layer in self.layers})

    def witnesses(self) -> dict[int, tuple[int, int]]:
        """Map each covered target t to its first matching (shift, t - shift)."""
        return {
            self.targets[k]: (layer.shift, self.targets[k] - layer.shift)
            for layer in self.layers
            for k in layer.indices()
        }


def first_cover(
    targets: range, points: Iterable[int], shifts: Iterable[int], *, tile: int = 1024
) -> Cover:
    """Cover a positive-stride range by a set of points translated in given priority order.

    Supports negative offsets and enormous gaps between point coordinates.
    A shift is fetched only while uncovered targets remain. Duplicate points
    and duplicate shifts are harmless. Use ascending shifts for least shifts.
    """
    if not isinstance(targets, range) or targets.step <= 0:
        raise ValueError("targets must be a range with positive stride")
    tile = index(tile)
    if tile < 1:
        raise ValueError("tile must be positive")
    if not targets:
        return Cover(targets, ())

    n = len(targets)
    by_residue: dict[int, dict[int, int]] = {}
    for x in points:
        quotient, residue = divmod(index(x), targets.step)
        block, bit = divmod(quotient, tile)
        buckets = by_residue.setdefault(residue, {})
        buckets[block] = buckets.get(block, 0) | (1 << bit)
    if not by_residue:
        return Cover(targets, ())

    full = (1 << tile) - 1
    holes = {k: full for k in range((n + tile - 1) // tile)}
    if n % tile:
        holes[n // tile] = (1 << (n % tile)) - 1

    layers = []
    for raw in shifts:
        shift = index(raw)
        base, residue = divmod(targets.start - shift, targets.step)
        buckets = by_residue.get(residue)
        if not buckets:
            continue
        origin, bit = divmod(base, tile)
        # A point block touches at most two adjacent target blocks. Choose
        # the sparser side of the intersection for each priority level.
        if len(holes) <= 2 * len(buckets):
            candidates = list(holes)
        else:
            candidates = sorted(
                k for k in {b - origin - d for b in buckets for d in (0, 1)}
                if k in holes
            )
        layer = []
        count = 0
        for k in candidates:
            b = origin + k
            bits = buckets.get(b, 0) >> bit
            if bit:
                bits |= buckets.get(b + 1, 0) << (tile - bit)
            hit = holes[k] & bits
            if hit:
                layer.append((k * tile, hit))
                count += hit.bit_count()
                holes[k] ^= hit
                if not holes[k]:
                    del holes[k]
        if count:
            layers.append(Layer(shift, count, tuple(layer)))
        if not holes:
            break
    return Cover(targets, tuple(layers))
