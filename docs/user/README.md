# TiaCAD User Documentation

## The TiaCAD language (use this for new models)

1. **[LANGUAGE_QUICKSTART.md](LANGUAGE_QUICKSTART.md)**: a complete model, the core ideas, and the
   commands to check and build it.
2. **[TUTORIAL.md](TUTORIAL.md)**: a shelf bracket, step by step, including what failures look like.
3. **[LANGUAGE_REFERENCE.md](LANGUAGE_REFERENCE.md)**: every word, with an example of each. The same text
   is on the command line: `./tiacad help fillet`.
4. **[examples/language/](../../examples/language/README.md)**: complete models, listed by what they show.
5. **[MODEL_VALIDATION.md](../developer/MODEL_VALIDATION.md)**: how to show a model is right, not
   only that it builds.

Terms: [GLOSSARY.md](GLOSSARY.md). The exact rules and the reasons for them:
[TIACAD_LANGUAGE_SPEC.md](../architecture/TIACAD_LANGUAGE_SPEC.md).

## The older YAML format

Existing YAML models still build; no new features are added, and they are being converted to the
language ([LANGUAGE_MIGRATION.md](../architecture/LANGUAGE_MIGRATION.md)).

| Document | Holds |
|---|---|
| [YAML_REFERENCE.md](YAML_REFERENCE.md) | The YAML syntax |
| [AUTO_REFERENCES_GUIDE.md](AUTO_REFERENCES_GUIDE.md) | YAML anchors and auto-references |

Every document, by task: [DOCUMENTATION_MAP.md](../DOCUMENTATION_MAP.md).
