# TiaCAD User Documentation

## The TiaCAD language (use this for new models)

1. **[LANGUAGE_QUICKSTART.md](LANGUAGE_QUICKSTART.md)**: a complete model, the core ideas, and the
   commands to check and build it.
2. **[TIACAD_LANGUAGE_SPEC.md](../architecture/TIACAD_LANGUAGE_SPEC.md)**, sections 1-15: every
   function, keyword, check and error.
3. **[MODEL_VALIDATION.md](../developer/MODEL_VALIDATION.md)**: how to show a model is right, not
   only that it builds.

Models to read: [examples/language/mounting_plate.tiacad](../../examples/language/mounting_plate.tiacad),
[the sticker tray](../../examples/sticker_drawer/sticker_tray_numbered.tiacad),
[the spool holder](../../examples/spool_holder/spool_holder.tiacad).

## The older YAML format

Existing YAML models still build; no new features are added, and they are being converted to the
language ([LANGUAGE_MIGRATION.md](../architecture/LANGUAGE_MIGRATION.md)).

| Document | Holds |
|---|---|
| [YAML_REFERENCE.md](YAML_REFERENCE.md) | The YAML syntax |
| [TUTORIAL.md](TUTORIAL.md) | A step-by-step introduction in YAML |
| [EXAMPLES_GUIDE.md](EXAMPLES_GUIDE.md) | Walkthroughs of the YAML examples in `examples/` |
| [GLOSSARY.md](GLOSSARY.md) | Terms, mostly the YAML format's |
| [AUTO_REFERENCES_GUIDE.md](AUTO_REFERENCES_GUIDE.md) | YAML anchors and auto-references |

Every document, by task: [DOCUMENTATION_MAP.md](../DOCUMENTATION_MAP.md).
