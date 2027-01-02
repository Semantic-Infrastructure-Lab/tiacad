# The picture tests

Six basic shapes (box, cylinder, sphere, union, fillet, chamfer) are drawn and compared with stored pictures, in
`test_visual_regression.py`. They catch a large change in how shapes are drawn. They do not show that a model is right: that is what its
`expect()` and the second geometry kernel are for ([TESTING_GUIDE.md](../../docs/developer/TESTING_GUIDE.md)).

```bash
env -u PYTHONPATH .venv/bin/python -m pytest -m visual -n 4
```

`-m visual` also runs the tests in `test_visualization/` that draw.

| Folder, under `tiacad_core/` | Holds |
|---|---|
| `visual_references/` | The stored pictures, in git |
| `visual_output/` | What the last run drew (not in git) |
| `visual_diffs/` | The differences, made brighter (not in git) |

A test fails when more than 1% of the pixels differ, or when a stored picture is missing. CI never makes one: it would be recording whatever it
drew. A failed CI run uploads its pictures as `visual-regression-outputs`.

## When the picture is meant to change

1. Look at the picture in `visual_diffs/`, and be sure the change is the one you meant.
2. `UPDATE_VISUAL_REFERENCES=1 env -u PYTHONPATH .venv/bin/python -m pytest -m visual -k NAME`
3. Look at the new picture before committing it.

`scripts/update_visual_references.py --list` lists the stored pictures and `--clean` empties the other two folders.
