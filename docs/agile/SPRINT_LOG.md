# Sprint log

## 2026-12-07: G0
Created the repository by copying `core/`, `contracts/` and `knowledge/` from the photovoltaic harness and renaming the
package to `modeler3d`. The engine dimensions now describe a model (`detail`, `frame`), the council experts are
`m3d-geometry-expert`, `m3d-bim-expert` and `m3d-works-expert`, and the tests that needed photovoltaic data were
removed. No module yet. Next: G1 (neutral model and intake).

## 2026-12-07: G1
Added the neutral model (`shared/model.py`), the kit registry with the photovoltaic kit, and the modules `model-basis`
(units, precision, materials; defines `inputs/model-basis.json`, read by the privacy check) and `intake` (runs the kits
over the imported envelopes). The invented example `examples/photovoltaic` (two rows, four tables) runs in both
languages and has a golden model. A missing value is requested as an open matter, never guessed: the kit reads
`site.mount_height` only when the input declares whether it measures the low edge or the centre. Next: G2.

## 2026-12-07: contract 1.1 and sections (start of G2)
Approved by the user: the modeller owns geometry and asks the disciplines what it cannot decide. `Request` gains
`options`; a module returns its questions with `Module.requests` (the intake no longer publishes `model.requests`).
Sections (circle, rectangle, extrusion) and `shared/sections.py` build a solid only from a consistent declaration and
ask back otherwise. The photovoltaic harness still speaks 1.0 (CHG-005).

## 2026-12-07: posts
`shared/kits/posts.py`: posts under every table, with their height worked out from the table (underside straight under
its centre, plus the buried depth). The photovoltaic harness publishes nothing about posts, so the kit asks for
`structure.posts`. The example now declares it: its golden model changed on purpose (from 4 elements and 1 part to 12
elements and 2 parts: 8 posts of one shared part). `Extrusion` gained `axis` (`x` or `z`). Next: SolidCraft backend.

## 2026-12-07: SolidCraft backend (G2)
`backends/solidcraft.py` and `shared/transform.py` (yaw along the rows, tilt about them, face toward the facing; a face
that does not look across the rows is asked back to the discipline). Module `solidcraft-script` with its tolerance as an
input. The installed tool (0.56) builds the example exactly: 12 bodies, 3.6386 m3, bounding box of a table as computed
by hand. `Services.measure` and `SolidCraftTool` are the injectable service; `harness.py export` writes script, STEP and
design. Golden: `photovoltaic-solidcraft.json`. Next: G3 (complete plant) or G4 (IFC), as the user decides.

## 2026-12-07: corrections after the first simulation
Seen in simulation 001: the tool was not run, no figures, a poor brief and generic delivery names. Fixed: `simulate`
and `--revise` run the installed tool (`--no-tool` skips it); plan and elevation drawn by the harness; the intake
publishes part count, volume and size of the model; delivery folders and names for the three memos in both languages;
the SolidCraft check also compares the extent (orientation and placement), which the real tool confirms to the
micrometre. Simulation 001 is revised inside its own folder.

## 2026-12-07: first complete SolidCraft model
The script now colours each system (`shared/palette.py`, shared with the 2D views) and `harness.py export` also writes
`model-iso.png`, rendered by SolidCraft from the saved design. The installed tool builds, verifies (bodies, volume,
extent) and draws the invented example: four tilted tables on eight round posts. Golden script changed on purpose (the
colour commands; `-0.0` no longer appears). Not done: council debate and delivery gate of simulation 001, the complete
plant (G3), IFC (G4).

## 2026-12-07 (layers)
ADR 0007; `Element.layer` (base/design) added to the neutral model, so the golden model gained that key on every element (only change, checked against the pipeline); kit `base_structure` and optional `base` block in the intake; 162 tests pass; script verified by SolidCraft (25 bodies, same volume). Open: US-008 second half, CHG-008, CHG-009.

## 2026-12-07 (members on anchors)
`Placement.pitch_deg` (golden model gained that key in every placement; only change, checked against the pipeline); kit `members` (beams and cables between base anchors, or from an anchor down to the ground; offsets in world axes); optional `design` block in the intake; 169 tests pass; SolidCraft agrees (31 bodies, same volume). A cable cap perpendicular to its axis dips a few millimetres under the ground: it is the real shape. Open: panels on the members, sub-assemblies.

## 2026-12-07 (panels on members)
Kit `mounts`: panels rest on a horizontal member of the design layer (low edge on its top face; face at a right angle to the member; reach checked); `sections.depth` shared; 175 tests pass; SolidCraft agrees (41 bodies, same volume). Open: CHG-010 (unify with the photovoltaic kit), sub-assemblies.

## 2026-12-07 (components and families)
Drawing optimised on the user's order, the base untouched: SolidCraft one component for each part and one occurrence for each element (copies first, then moves, because a matrix is applied on top of the place an occurrence has); BIMCraft one family for each distinct box that is not a footing (panel `IfcSolarDevice`, stop `IfcMember`) and one component for each element. Golden script changed on purpose. Measured by the tool against the model: 3033 bodies, same volume and extent. Support file halved, run about a tenth of the time. 221 tests pass. Open: CHG-027 (template wording, needs the user's order), CHG-024 (fasteners).

## 2026-12-07 (library of components)
Every export saves each family as its own `.bimf` in `components/` and keeps `components/index.json` (name, file, IFC class, type, size, part). File name includes the size of the box: found by a test, two panels of one tilt and another thickness would have taken one file. Panels, support and fasteners got a material of their own colour in BIMCraft (the panel was there but dark against the structure). 229 tests pass. The folder is outside git (sizes of a private project).

## 2026-12-08 (one folder, hidden internals)
The user expected `model-base.*` and `model-con-panel.*` side by side, the internal files hidden and one copy of the model per project. Done in this harness: hidden project layout with `migrate` (CHG-031), export of every layer into one folder with its own names and the internals in `.modeler3d/` (CHG-032), rules 16, 29 and 32 and ADR 0008 reworded. Open: the coordinator still makes one `3d_model` per language (CHG-033), and the Spanish name of the design model (CHG-034).

One language per simulation (CHG-035): it runs once, in the language of the project; `--lang es en` makes both.
