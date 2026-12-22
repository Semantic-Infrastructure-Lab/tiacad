---
title: "TiaCAD tutorial: a shelf bracket, step by step"
type: guide
beth_topics:
  - tiacad
  - tiacad-language
  - tutorial
---

# Tutorial: a shelf bracket, step by step

You will build a real part: a printed bracket with a base, an upright, a rib and four screw holes. On the way you
will place pieces against each other, check the result, break it on purpose and read what the tool says.
It assumes TiaCAD runs ([README](../../README.md)). The finished file is
[examples/language/shelf_bracket.tiacad](../../examples/language/shelf_bracket.tiacad).

Every word used here is explained by `./tiacad help WORD`, for example `./tiacad help fillet`.

## 1. Two plates

Make a file `bracket.tiacad`:

```python
"""A shelf bracket: a base, an upright and a rib between them. Units mm."""
W = 40          # left to right
D = 50          # front to back
H = 60          # bottom to top
t = 4           # thickness of the plates

base = box(width=W, depth=D, height=t, left=0, front=0, bottom=0)
upright = box(left=base.left, right=base.right, back=base.back, depth=t, bottom=base.bottom, height=H)
bracket = base + upright
```

Three things to notice:

- **Directions are words.** `front` faces you. Width runs left to right, depth front to back, height bottom to top.
- **A box takes two words for each axis.** `width=W, left=0` is a size and a side. `left=base.left, right=base.right`
  is two sides.
- **The upright is placed by the base's sides**, not by numbers worked out in your head. If `D` changes, it follows.

`+` joins the two into one solid. Look at it:

```bash
./tiacad render bracket.tiacad      # writes bracket_trust.png, eight views
```

## 2. A rib

A rib is a flat triangle pushed into a solid. Draw it on the plane you would see from the side: `YZ`, front to back
and bottom to top.

```python
profile = polygon(YZ, [upright.front - 30, base.top], [upright.front, base.top], [upright.front, base.top + 30])
rib = place(extrude(profile, t), cx=base.cx)
braced = bracket + rib
```

`extrude` gives the triangle a thickness, and `place(..., cx=base.cx)` centres it left to right. Each step gets a new
name. A name is never changed once it is given, so you can build or look at any step: `./tiacad build bracket.tiacad -p rib`.

## 3. Holes

```python
base_holes = drill(base.top, d=5, at=[[10, 15, base.top], [30, 15, base.top]])
wall_holes = drill(upright.front, d=5, at=[[10, upright.front, upright.top - 15], [30, upright.front, upright.top - 15]])
drilled = braced - base_holes - wall_holes
```

`drill` goes into a side and returns the cutters; `-` makes the holes. The wall holes are measured down from the top of
the upright, so they stay on it when `H` changes.

## 4. Round the top corners

```python
finished = fillet(drilled, r=8, edges=top & parallel(Y))
```

`edges=` says which edges: here those at the top that run front to back. Ask for too much and the error says what fits:

```
bracket.tiacad:19: fillet: r=25 is too large for these edges; the largest that works here is about r=19.92. ...
```

## 5. Say what must be true

This is the step that makes the file trustworthy. State what you need from the part, with the numbers written out:

```python
expect(finished, bbox=[40, 50, 60], solids=1, thickness_min=3.5)
expect(holes_in(finished, d=5, through=True, at=[[10, 15, 0], [30, 15, 0]], along=top))
expect(holes_in(finished, d=5, through=True, at=[[10, 0, 45], [30, 0, 45]], along=front))
export(finished, color="gray")
```

```bash
./tiacad verify bracket.tiacad
```

```
✓ contract OK for 'finished'
```

`verify` measures the finished solid, not your formulas. That is why the numbers are written out: `bbox=[W, D, H]`
would agree with any mistake in `W`, and `verify` warns about it.

`export` names what the file makes. Every exported piece is also checked without asking: a valid, single solid with no
sealed hollow and no paper-thin skin.

## 6. Break it

Change the first wall hole in the `expect` line to `[12, 0, 45]` and verify again:

```
✗ contract FAILED for 'finished' (2 issue(s)):
  - [holes_in] line 23 holes_in(finished, d=5, through=True, along=front): no hole of d 5 at [12, 0, 45] (nearest axis 2.000 away)
```

Put it back. Now a spelling mistake, `edges=tp`:

```
bracket.tiacad:19: unknown name 'tp'; did you mean 'top'?
```

Nothing is guessed or skipped. A misspelled word, a missing size or a cut that misses the part is reported with its line.

## 7. Ask instead of looking

`describe` tells you about a finished piece in words, which is quicker than judging a picture:

```bash
./tiacad describe bracket.tiacad -p drilled
```

```
drilled  (line 17: drilled = braced - base_holes - wall_holes)
  size     width 40  depth 50  height 60
  ...
  built from:
    braced  (18,760.000 mm^3)
    - base_holes: removes 157.080 mm^3 at x 7.5 to 32.5, y 12.5 to 17.5, z 0 to 4, reaching the part's bottom
    - wall_holes: removes 157.080 mm^3 at x 7.5 to 32.5, y 46 to 50, z 42.5 to 47.5, reaching the part's back
```

## 8. Try another size

Names bound to a plain number are parameters:

```bash
./tiacad build bracket.tiacad --set H=80 -o tall.stl
```

`verify --set H=80` reports a wrong height, as it should: the checks describe the 60 mm bracket.

## 9. Make it

```bash
./tiacad build bracket.tiacad       # bracket.3mf, with its colour; -o bracket.stl or .step for the others
```

To slice for the printer set up in this repo, see [PRINTERS.md](../developer/PRINTERS.md).

## Where next

- [LANGUAGE_QUICKSTART.md](LANGUAGE_QUICKSTART.md): the ideas on one page, including sharing sizes between files.
- [examples/language/](../../examples/language/README.md): complete parts, listed by what they show. Start with
  `box_with_lid` for two parts that have to fit.
- [LANGUAGE_REFERENCE.md](LANGUAGE_REFERENCE.md): every word, with an example of each.
- [MODEL_VALIDATION.md](../developer/MODEL_VALIDATION.md): how to be sure a model is right, not only that it builds.
