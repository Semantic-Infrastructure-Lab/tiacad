---
title: "Why TiaCAD's checks can be believed: the confidence ladder"
type: reference
beth_topics:
  - tiacad
  - testing
  - correctness
  - validation
  - confidence
---

# Why TiaCAD's checks can be believed

The reasons behind the correctness tests: what each can prove, and what it cannot. To run or write tests, read
[TESTING_GUIDE.md](TESTING_GUIDE.md). To check one model, read [MODEL_VALIDATION.md](MODEL_VALIDATION.md).

Code and models cite this page by section number ("section 4.4"), so **the numbers stay as they are**. The plan this came from, with the
bugs found while building it, is [archived](../archive/VALIDATION_STRENGTHENING_2026-07.md) under the same numbers.

## 1. The problem

A test that compares with an earlier result proves that nothing changed. If the earlier result was wrong, the test defends the
mistake. "It built, and the volume is above zero" proves less. Neither says that this is the part the model asked for.

## 2. Ways to know the right answer

From strongest to weakest:

- **A formula.** A box is `w·d·h` whatever the kernel returns.
- **A rule that holds for any part.** Moving keeps the volume. `V(A∪B) = V(A) + V(B) − V(A∩B)`.
- **A second kernel.** manifold3d shares no code with OpenCascade. build123d and pythonocc would prove nothing here: they wrap the same library.
- **A recorded result** (golden mesh hash, STEP file, picture). It shows a change, never a mistake that was there from the start.

## 3. The ladder

Each step trusts only what the one below has shown, so a failure is found where it is easiest to explain. The models are in
`examples/validation/`, named by tier.

| Tier | Shows | How | Where |
|---|---|---|---|
| 0 | Each basic shape is exactly right | Formulas ([appendix](#appendix-the-formulas)) | `T0_*`, `test_property_based.py` |
| 1 | Each single operation changes a part by the amount it should | Formulas and rules | `T1_*`, `test_metamorphic.py` |
| 2 | The same model builds the same part every time | Builds compared with each other, then with a recorded hash | `test_determinism.py` |
| 3 | A part with several features has the right volume and is one solid | Sums of formulas, `solids=1` | `T3_*` |
| 4 | Parts are in the right place relative to each other | `touching`, `clearance`, `coaxial`, `no_overlap` | `T4_*`, `test_assembly_contracts.py` |
| 5 | A wrong model is refused with a message that says what to write | Wrong models that must fail, and the words of the message | `docs/architecture/language_prototype/v2/negative/` (read by `test_front_end.py`), `test_nothing_is_misread.py` |

Beside the ladder, `test_differential_language.py` rebuilds every piece of every model with the second kernel.

## 4. The checks

### 4.1 Checks in the model itself

A model states what must be true of it with `expect(...)`, and `tiacad verify` measures the finished solid. One test finds every model in
`examples/` and does the same, so a new model needs no test code. Write the numbers out: an `expect()` computed from the model's own names
passes whatever they are, and `verify` warns about it.

### 4.2 Generated sizes

`test_property_based.py` builds shapes at sizes Hypothesis picks and compares them with the formulas. The sizes are the same on
every run, so a failure can be repeated. Its first run found that the torus had always had zero volume; the only torus test
asked whether the part was `None`.

### 4.3 Rules that hold for any part

`test_metamorphic.py`: moving, turning and mirroring keep the volume, scaling by `k` multiplies it by `k³`, and the three joins agree with each
other. The shapes are lopsided on purpose, so that an operation that does nothing cannot pass by symmetry.

### 4.4 The same part every time

Two checks with different strictness. Builds on one machine must match in every byte. The recorded hash in `golden_hashes.json` covers
only the mesh's points, because OpenCascade may join the same points into different triangles on another machine. Only
`scripts/update_determinism_goldens.py` writes it, never a test.

### 4.5 A skipped check is not a passed one

A missing package, a model that does not build and a file that is not there are all failures. CI first imports every required
package, and stops if one is missing.

CI never records what it is supposed to compare with (4.5b): a missing reference picture fails.

### 4.6 One solid, counted by the kernel

`solids=1` counts solids in the exact shape. Watertight is not enough, since two separate closed boxes are watertight. Counting islands in the mesh is
wrong the other way: one box with a hollow inside has two.

### 4.7 Someone looks

`examples/trust/` has the simplest possible models, and [SIGNOFF.md](../../examples/trust/SIGNOFF.md) records who looked at each picture. It
caught a circuit board standing on edge, which no volume check could: the volume was right.

### 4.8 What is declared is tested

This was about the YAML schema, which is gone. The rule is now applied to the language: a word with no help entry, or with no second version and no place
on the list of words without one, fails a test.

### 4.9 A few exact shapes

Five models have a STEP file in `examples/validation/golden_step/`, compared by their number of solids, faces, edges and corners. Keep the set small: these
are recorded results, the weakest kind.

## 5. Packages and test counts

- `requirements.txt` has the oldest versions supported and `requirements-lock.txt` the exact ones for Python 3.12. CI uses the second on 3.12
  and the first on 3.11 and 3.13, so both a known set and the newest are tried. How to renew the lock is at its top.
- Test counts are not written into docs. Each CI run uploads `TEST_STATUS.json`, from `scripts/generate_test_status.py`.

## 6. What not to do

- Do not record a result without a formula or a person's review behind it.
- Do not chase identical pixels. Pictures are for large changes and for people.
- Do not aim at a coverage percentage. It counts what ran, not what was checked.
- Do not add a check without showing that it fails on a part that is wrong.

## Appendix: the formulas

| Shape or operation | Volume | Surface area |
|---|---|---|
| Box `w×d×h` | `w·d·h` | `2(wd + wh + dh)` |
| Cylinder `r, h` | `π·r²·h` | `2πr·h + 2πr²` |
| Sphere `r` | `4/3·π·r³` | `4π·r²` |
| Cone `r, h` | `1/3·π·r²·h` | `πr(r + √(r²+h²))` |
| Torus `R, r` | `2π²·R·r²` | `4π²·R·r` |
| Prism on a regular polygon, `N` sides of length `s` | `¼·N·s²·cot(π/N)·h` | `N·s·h` + both ends |
| Revolve (Pappus) | `2π · distance of the centroid · area` | |
| `a + b` | `V(a) + V(b) − V(a & b)` | |
| `a - b` | `V(a) − V(a & b)` | |
| Scaled by `k` | `×k³` | `×k²` |
| Moved or turned | the same | the same |
