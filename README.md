# Sparse shift cover

Find the first translation placing a point on each target of an integer
grid. Useful for overlapping schedule templates, discrete signal alignment
and exact sumsets. Standard library only, Python 3.10+, MIT.

```python
from shift_cover import first_cover

# Template visits offsets 0, 3 and 4 after its start.
answer = first_cover(range(8, 14), [0, 3, 4], [8, 9, 10])
assert answer.histogram() == {8: 3, 9: 2, 10: 1}
assert answer.missing == 0
assert answer.witnesses()[12] == (8, 4)
```

Shifts are considered in **input order**, not numeric order. Sort first to
minimize the selected shift. Only layers that cover at least one new target
are returned. Points are consumed once; shifts stop at complete coverage, so
use finite shifts unless completion is known. Targets are a positive-step
Python range with representable length; negative coordinates are allowed.

For stride s and shift a, the only relevant points are congruent to
targets.start − a modulo s. We store each residue's quotients in sparse
blocks of `tile` bits. Aligned matches for a whole block require at most two
point blocks and one intersection against uncovered bits. Each round scans
the active target blocks or the point blocks in the matching residue,
whichever is sparser, sorting candidates in the latter case. Memory scales
with occupied point blocks, target blocks and nonempty answer blocks, not
the diameter of the input points. Calling `witnesses()` additionally
materializes one dictionary item per covered target.

Run `python -m unittest -v` in this directory. The differential test compares
against scalar first-match search on 2,000 reproducible random cases.
