# TiaCAD Architecture Documentation

System design, technical decisions, and architectural principles for TiaCAD.

---

## 🏗️ Architecture Documents

### Core Architecture

**[BACKLOG.md](../../BACKLOG.md) — "Architecture debt" section**

The current open-issues / architecture-debt register. Re-verified against
current code on 2026-07-11 — supersedes the two 2026-04-18 review docs
(`OPEN_ISSUES_AND_ARCHITECTURE_DEBT_2026-04-18.md`,
`ARCHITECTURE_REVIEW_2026-04-18.md`), which covered the same ground and are
now archived under [`docs/archive/`](../archive/ARCHIVE_SUMMARY.md):
- current structural hotspots and coupling hubs
- priority order for remaining cleanup work

**[ARCHITECTURE_NEXT_STEPS.md](ARCHITECTURE_NEXT_STEPS.md)**

Canonical near-term architecture plan:
- What the current architecture is
- What architectural debt matters now
- Which improvements should happen next
- What is out of scope for now

**[TIACAD_LANGUAGE_GOALS.md](TIACAD_LANGUAGE_GOALS.md)**

What the TiaCAD language is for: agents write models and humans review them, the ranked goals,
non-goals, and the test a proposed feature must pass. Read before changing the language.

**[TIACAD_LANGUAGE_SPEC.md](TIACAD_LANGUAGE_SPEC.md)** (draft, partly implemented)

Specification of the planned replacement for the YAML format: a small text language of named
pieces joined with `+ - &`, placed by bounds (`place(p, z0=base.z1)`) or by marks that travel with
a component (`place(bolt, bolt.base, to=bracket.hole_top)`), with contracts, relation checks and
assembly checks in the file. Section 20 is the phased implementation plan. Read before any work on
the language or the converter.

**[LANGUAGE_MIGRATION.md](LANGUAGE_MIGRATION.md)** (phase 5, paused until the build123d evaluation)

Moving the 149 YAML models to the language: which can be converted mechanically and which are
retired or rewritten by hand, the converter's mapping (`tiacad convert`), acceptance by zero
symmetric-difference volume (`scripts/compare_models.py`), coverage (`scripts/convert_corpus.py`)
and the decisions still open.

**[LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md](LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md)** (steps A-C done; the evaluation step was dropped 2026-12-12)

What would make the language strongest: outside evidence on agent-written CAD, a stress test of
eight printable parts, `where(a, b)` and feature checks (both built), the adopted order of work, and what the evaluation needed before it could run fairly.

**[TIACAD_LANGUAGE_V2.md](TIACAD_LANGUAGE_V2.md)** (accepted, implemented)

Why the language's vocabulary is the way it is: six side words (front is -Y), labelled sizes
(`box(width=, depth=, height=)`), placement by sides and marks (`place(pcb, on=standoffs)`,
`place(divider, foot=bin.slot1)`), rotation by what moves (`tilt(p, toward=back, by=10)`), `drill`,
and errors that name the fix. Its 21 models in `language_prototype/v2/` are the front end's goldens. The spec is the reference;
read this for the reasoning, the measurements and the decisions (section 10, all accepted).

**[LANGUAGE_SIMPLIFICATION_2026-12-07.md](LANGUAGE_SIMPLIFICATION_2026-12-07.md)**

Language review with usage counts from the examples: why models are long and error-prone
(single-use operation names, placement arithmetic, quoted templates, duplicate forms), and
ranked proposals (ordered build list, boxes by corners, bare expressions). Read before
changing the YAML language.

**[ARCHITECTURE_DECISION_V3.md](ARCHITECTURE_DECISION_V3.md)**

Major architectural decisions for TiaCAD v3.0:
- Reference-based spatial system
- Unified coordinate frame model
- Separation of concerns (parser, geometry, export)
- Design rationale and trade-offs

### Future: CGA Integration

**[CGA_V5_FUTURE_VISION.md](CGA_V5_FUTURE_VISION.md)**

Proposed v5.0 architecture with Conformal Geometric Algebra:
- CGA kernel design
- Unified geometric representation
- Constraint solving with CGA
- CAM integration (slicing, toolpaths)
- Implementation roadmap (40-80 weeks)

**Status:** Planning phase, comprehensive spec for future development

### Code Organization

**[CLEAN_ARCHITECTURE_PROPOSAL.md](CLEAN_ARCHITECTURE_PROPOSAL.md)**

Principles for clean, maintainable code organization:
- Separation of concerns
- Dependency management
- Testing boundaries
- Module responsibilities

### Component Design

**[SKETCH_ABSTRACTION_DESIGN.md](../archive/SKETCH_ABSTRACTION_DESIGN.md)**

Deep dive into sketch system design:
- 2D geometry in 3D space
- Sketch-to-solid operations
- Constraint handling
- Coordinate transformations

**[MENTAL_MODELS_AND_LANGUAGE.md](MENTAL_MODELS_AND_LANGUAGE.md)**

Conceptual framework and terminology:
- Core mental models (parts, sketches, operations)
- Language design principles
- User-facing vs. internal concepts
- Consistency guidelines

### Visual Documentation

**[diagrams/](diagrams/)**

Architecture diagrams and visualizations:
- Reference system diagrams
- Operation flow charts
- Coordinate frame illustrations
- Dependency graphs

---

## 🎯 Reading Guide

### For New Contributors

1. **Start:** [ARCHITECTURE_NEXT_STEPS.md](ARCHITECTURE_NEXT_STEPS.md)
   - Understand the current near-term architecture plan
   - See what work is actually worth doing now

2. **Foundation:** [ARCHITECTURE_DECISION_V3.md](ARCHITECTURE_DECISION_V3.md)
   - Understand current v3 design
   - Learn key architectural patterns

3. **Deep Dive:** [SKETCH_ABSTRACTION_DESIGN.md](../archive/SKETCH_ABSTRACTION_DESIGN.md)
   - Core abstraction (sketches)
   - How 2D/3D geometry integrates

4. **Principles:** [CLEAN_ARCHITECTURE_PROPOSAL.md](CLEAN_ARCHITECTURE_PROPOSAL.md)
   - Code organization guidelines
   - Where to put new features

5. **Visuals:** [diagrams/](diagrams/)
   - See architectural concepts visually

### For System Designers

1. **Current State:** [ARCHITECTURE_NEXT_STEPS.md](ARCHITECTURE_NEXT_STEPS.md)
2. **Foundation:** Architecture Decision + Sketch Design
3. **Future Vision:** [CGA_V5_FUTURE_VISION.md](CGA_V5_FUTURE_VISION.md)
4. **Conceptual:** [MENTAL_MODELS_AND_LANGUAGE.md](MENTAL_MODELS_AND_LANGUAGE.md)

### For Researchers

- **CGA Integration:** [CGA_V5_FUTURE_VISION.md](CGA_V5_FUTURE_VISION.md)
  - Full mathematical foundation
  - Constraint solving with geometric algebra
  - CAM applications
  - Implementation phases

---

## 🔑 Key Architectural Concepts

### Spatial Reference System

TiaCAD uses a **reference-based coordinate system**:
- Parts define local frames
- Operations reference geometry (faces, edges, vertices)
- Automatic anchor generation for easy composition
- Motor-based transformations (SE(3))

See: [ARCHITECTURE_DECISION_V3.md](ARCHITECTURE_DECISION_V3.md)

### Three-Layer Model

```
User Layer (YAML)
    ↓
IR Layer (Geometry objects, operations)
    ↓
Backend Layer (CadQuery/OCCT → BREP solids)
```

### Backend Abstraction

TiaCAD separates **analytic geometry** from **solid modeling**:
- Geometry layer: abstract geometric operations
- Backend layer: CadQuery/OCCT implementation
- Future: CGA analytic kernel (v5.0)

---

## 📊 Architecture Diagrams

Available in [diagrams/](diagrams/):
- Auto-reference visualization
- Local frame offsets
- Operation categories
- Reference-based vs. hierarchical approaches
- Reference chain dependencies

---

## 🚀 Evolution Timeline

| Version | Focus | Architecture |
|---------|-------|--------------|
| v1-v2 | Basic parametric CAD | Hierarchical transforms |
| **v3** (current) | Spatial references | Reference-based, unified frames |
| v4 | Constraints, assemblies | Extended reference system |
| v5 (planned) | CGA integration | Analytic kernel, advanced CAM |

---

## 🔗 Related Documentation

- **[Developer Docs](../developer/)** - Implementation details
- **[User Docs](../user/)** - User-facing features
- **[Code Structure](../developer/README.md)** - Module organization
