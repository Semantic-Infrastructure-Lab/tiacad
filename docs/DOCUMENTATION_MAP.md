# TiaCAD Documentation Map

Every TiaCAD document, by what you are trying to do. TiaCAD models are written in the **TiaCAD
language** (`.tiacad`); the older YAML format still loads and its docs are grouped separately below.

---

## Start here

1. **[README](../README.md)**: what TiaCAD is, install, commands.
2. **[LANGUAGE_QUICKSTART](user/LANGUAGE_QUICKSTART.md)**: write, check and build a model in the language.
3. **[TUTORIAL](user/TUTORIAL.md)**: a real part, step by step.
4. **[LANGUAGE_REFERENCE](user/LANGUAGE_REFERENCE.md)**: every word, with an example of each; also `./tiacad help WORD`.
5. **[examples/language/](../examples/language/README.md)**: complete models, listed by what they show.

---

## What is true right now

| Document | Holds |
|---|---|
| [ROADMAP](../ROADMAP.md) | Current focus and the plan forward |
| [TASKS.md](../TASKS.md) | Open work (`tt list`, `tt list --actionable`) |
| [CHANGELOG](../CHANGELOG.md) | Milestones, newest first |
| [KNOWN_LIMITATIONS](../KNOWN_LIMITATIONS.md) | What TiaCAD cannot do, and what to do instead |

---

## Writing models (the language)

| Document | Use it when |
|---|---|
| [LANGUAGE_QUICKSTART](user/LANGUAGE_QUICKSTART.md) | Writing your first model, or a reminder of the core ideas |
| [TUTORIAL](user/TUTORIAL.md) | You want to be walked through a part |
| [LANGUAGE_REFERENCE](user/LANGUAGE_REFERENCE.md) | Looking up a function, keyword or check (generated; the same text as `./tiacad help`) |
| [TIACAD_LANGUAGE_SPEC](architecture/TIACAD_LANGUAGE_SPEC.md) | You need the exact rules behind a word (sections 1-15) |
| [Standard library](../tiacad_core/stdlib/README.md) | You need a screw, nut, washer or standoff to check a fit |
| [GLOSSARY](user/GLOSSARY.md) | A term in these docs is unclear |
| [MODEL_VALIDATION](developer/MODEL_VALIDATION.md) | Proving a model is right, not only that it builds |
| [PRINTERS](developer/PRINTERS.md) | Slicing and printing (Creator 5 Pro, CR-6 SE), print results |
| [CLI](developer/CLI.md) | Command-line details |

Models to read: [examples/README](../examples/README.md) says what is in each folder.

---

## The language's design

| Document | Holds |
|---|---|
| [TIACAD_LANGUAGE_GOALS](architecture/TIACAD_LANGUAGE_GOALS.md) | Who the language is for (agents write, humans review), ranked goals, how a proposed feature is judged |
| [TIACAD_LANGUAGE_SPEC](architecture/TIACAD_LANGUAGE_SPEC.md) | The definition (1-15), decisions (19) and the phased plan (20) |
| [TIACAD_LANGUAGE_V2](architecture/TIACAD_LANGUAGE_V2.md) | Why the vocabulary is as it is (side words, labelled sizes, tilt/turn, drill) |
| [LANGUAGE_MIGRATION](architecture/LANGUAGE_MIGRATION.md) | Moving the YAML models over: census, converter mapping, acceptance (`scripts/compare_models.py`), order |
| [LANGUAGE_STRENGTH_RESEARCH](architecture/LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md) | Outside evidence on agent-written CAD, the stress test, `where()` and feature checks |
| [LANGUAGE_SIMPLIFICATION_2026-12-07](architecture/LANGUAGE_SIMPLIFICATION_2026-12-07.md) | The review that led to version 2: measured problems and prototype results |
| [MENTAL_MODELS_AND_LANGUAGE](architecture/MENTAL_MODELS_AND_LANGUAGE.md) | Earlier language-design thinking |
| [eval/silent_failure_bench](../eval/silent_failure_bench/README.md) | A prepared evaluation against build123d; decided not to run (2026-12-12) |

---

## Developing TiaCAD

| Document | Use it when |
|---|---|
| [developer/README](developer/README.md) | Setting up, and the steps for adding a word to the language |
| [TESTING_GUIDE](developer/TESTING_GUIDE.md) | Running or writing tests |
| [VALIDATION_STRENGTHENING](developer/VALIDATION_STRENGTHENING.md) | Understanding the confidence ladder of correctness tests |
| [VALIDATION_CASE_STUDY_MOUNTING_HOLES](developer/VALIDATION_CASE_STUDY_MOUNTING_HOLES.md) | A worked example: a boolean that did nothing, and why tests missed it |
| [CASE_STUDY_MODELING_AN_EGG](developer/CASE_STUDY_MODELING_AN_EGG.md) | A worked example that surfaced five silent-failure gaps |
| [AI_DEBUG_WORKFLOW](developer/AI_DEBUG_WORKFLOW.md) | Debugging a model with `tiacad debug` bundles |
| [TERMINOLOGY_GUIDE](developer/TERMINOLOGY_GUIDE.md) | Writing docs or code (canonical terms) |
| [THINGIVERSE_IMPORT](developer/THINGIVERSE_IMPORT.md) | Sourcing real models to rebuild |
| [scripts/migrations/README](../scripts/migrations/README.md) | Before running any one-off migration script |
| [tests/VISUAL_REGRESSION_README](../tiacad_core/tests/VISUAL_REGRESSION_README.md) | Working on the image-comparison tests |
| [ARCHITECTURE_DECISION_V3](architecture/ARCHITECTURE_DECISION_V3.md), [CLEAN_ARCHITECTURE_PROPOSAL](architecture/CLEAN_ARCHITECTURE_PROPOSAL.md), [ARCHITECTURE_NEXT_STEPS](architecture/ARCHITECTURE_NEXT_STEPS.md) | The YAML engine's v3 design (spatial references, resolver); still the code under `parser/` |
| [CGA_V5_FUTURE_VISION](architecture/CGA_V5_FUTURE_VISION.md) | Long-term research idea (aspirational) |

---

## The older YAML format

For existing YAML models until they are converted. No new features are added to it.

| Document | Holds |
|---|---|
| [YAML_REFERENCE](user/YAML_REFERENCE.md) | The YAML syntax |
| [AUTO_REFERENCES_GUIDE](user/AUTO_REFERENCES_GUIDE.md) | YAML anchors and auto-references (the language uses sides and marks) |
| [MIGRATION_GUIDE_V3](developer/MIGRATION_GUIDE_V3.md) | Upgrading pre-v3 YAML |
| [SCHEMA_VALIDATION](developer/SCHEMA_VALIDATION.md) | The YAML schema |
| [API_DEPRECATION_STRATEGY](developer/API_DEPRECATION_STRATEGY.md) | Deprecation warnings on old YAML syntax |
| Architecture diagrams | [reference-based vs hierarchical](architecture/diagrams/reference-based-vs-hierarchical.md), [local frame offsets](architecture/diagrams/local-frame-offsets.md), [operation categories](architecture/diagrams/operation-categories.md), [auto-references](architecture/diagrams/auto-reference-visualization.md), [reference chains](architecture/diagrams/reference-chain-dependencies.md) |

---

## Archive

Historical plans, closed reviews and superseded docs live in `docs/archive/`; see
[ARCHIVE_SUMMARY](archive/ARCHIVE_SUMMARY.md). They describe what was true when written. Also
historical: [RELEASE_NOTES_V3.md](../RELEASE_NOTES_V3.md) (v3.1.0).
