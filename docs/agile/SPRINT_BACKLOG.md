# Sprint backlog

States: `[ ]` pending, `[~]` in progress, `[x]` done.

## Sprint 3: layers and assembly (ADR 0007)
- [x] US-008 ADR 0007, `Element.layer` (base, design), rule 28 in `CLAUDE.md`, architecture section
- [x] US-008 base layer: `base` block of the intake, kit `base_structure` (portal racks), anchors on the posts
- [x] US-008 design members: `Placement.pitch_deg`, kit `members` (beams and cables between anchors or down to the ground), `design` block
- [x] US-008 panels resting on a member: kit `mounts`, `sections.depth`
- [ ] US-010 sub-assemblies with instances (`parts.insert`)
- [ ] CHG-010 panels from the photovoltaic envelope resting on the members
- [ ] CHG-012 second example with the layers and its golden
- [ ] US-011 checks between layers
- [ ] US-012 simulation 001 revised with the layers, council, delivery gate
- [ ] US-009 survey intake from photos (story, skill, rule)

## Sprint 2: G1
- [x] US-002 neutral model (`shared/model.py`): parts, elements, placements, ports, fixed precision, stable identifiers
- [x] US-002 kit registry and photovoltaic kit (`shared/kits/`)
- [x] US-002 modules `model-basis` and `intake`, templates in both languages (approved by the user)
- [x] US-002 invented example `examples/photovoltaic` with golden model and unit and integration tests
- [x] US-003 contract 1.1: questions with `options`, `Module.requests`, answers as outputs of the owner (ADR 0006)
- [x] US-003 sections (circle, rectangle, extrusion) and consistency check with questions back
- [x] US-003 posts under the tables (`shared/kits/posts.py`), asked from the discipline when not declared
- [x] US-003 SolidCraft backend (`backends/solidcraft.py`, `shared/transform.py`), module `solidcraft-script`, tool service, `export` command

## Sprint 1: G0
- [x] US-001 repository and engine copied and renamed
- [x] US-001 installation dimensions, system types and council words adapted to modelling
- [x] US-001 agents, skills, rules, docs and tests adapted
- [x] US-001 stub plugin test of the pipeline
