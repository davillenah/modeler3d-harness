# Architecture

```
envelopes of any discipline ──► kit ──► neutral model (JSON) ──► checks ──► backends ──► script / IFC / 2D views
                                   │            │
                                Registry    outputs() ──► Envelope ──► exchange.json ──► other harnesses
                                   ▲
                             manifest.json
```

## Layers (dependencies point inwards)
| Layer | May depend on |
|---|---|
| `domain` (pure model) | standard library |
| `parameters`, `presenter`, `record` | domain, core helpers |
| `module` (facade) | the layers above, contracts |
| `shared` (knowledge used by several modules) | standard library |
| `core`, `contracts`, `knowledge`, `shared` | never on a concrete module |

Modules never import each other: they exchange data only through published outputs.

## Origin of the engine
`core/`, `contracts/` and `knowledge/` were copied from the sibling photovoltaic harness and renamed (ADR 0002: shared
contract, not shared engine). The two copies evolve apart; a correction is carried over by hand. The installation
dimensions of the engine describe a model here: `detail` (schematic, design, fabrication) and `frame` (local,
georeferenced).

## Neutral model and backends
The model is the single source of truth (rule 22, ADR 0005): a list of elements with a stable identifier, discipline,
system, IFC class, placement, shape (a parametric primitive or a reference to a part), material, properties and ports.
Parts are defined once and used by instances. Kits translate what each discipline publishes into elements. Backends
(SolidCraft, IFC, 2D views) return bytes or scripts from the model, and a service runs the external tool.

## SolidCraft backend
`backends/solidcraft.py` writes a command script from `model.neutral`: each part is built once, as a component of its own
(not grounded), and each element is one more occurrence of it, put in place with its matrix (`occurrence.move`, matrix
from `shared/transform.py`, the same turn for every backend). The geometry is shared, so the file does not grow with the
number of uses. Every copy is made before any move, because a copy takes the place of what it copies and a matrix is
applied on top of the place an occurrence has. SolidCraft names the occurrences `<component>:<n>`, n counting the elements
of that part in the order of the model. The module `solidcraft-script` publishes the script, what the model should measure
and what the tool measured (`Services.measure`, through `SolidCraftTool`, cached by the hash of the script). Without the
tool the script is published as not verified. The check covers the number of bodies, the volume and the extent (the box
that holds every body), which proves the placement and the orientation. `harness.py export` writes the script and, with
the tool, the STEP file; `simulate` runs the tool too.

## BIMCraft backend
`backends/bimcraft.py` writes a BIMCraft script from `model.neutral` (`bimcraft-cli run --script`, IFC4 and `.bimc`).
Footings become footings, vertical members structural columns, other linear members beams, one type for each section.
Any other box (a panel, a stop) is a family: its shape is drawn once in the plane y-z and pushed along x, in the frame of
its instances, so a tilt lives in the profile; every element is a component with a position, a turn about the vertical
and a height. The family carries the IFC class of the element (`IfcSolarDevice` for a panel). A box whose x axis is not
horizontal cannot be drawn that way and goes on as a beam. With `xref` another project is linked first and never changed.

### Library of components
Every export also saves each family it draws as a `.bimf` file of its own in `components/` (`--library-folder`, or
`--no-library`), named after the family and the size of its box, with `components/index.json` listing name, file, IFC
class, type, size and the part it comes from. A family is saved again under the same name when the same shape is
exported again (BIMCraft gives it new GUIDs), and a family of another size is another file, so the library only grows.
`components/` is outside git: the sizes come from the private inputs of a project.

## Layers of the model and assembly (ADR 0007)
The model is built in order: the base layer first (what exists: a structure, a building, the site; read only context,
surveyed in the intake `base` block, built by `shared/kits/base_structure.py`), then the design layers that each
discipline adds (`Element.layer`), placed on the anchor ports of the base. It ends as an assembly: each distinct part is
defined once and what repeats is instanced. The base kit is generic: it takes any survey, and a value not surveyed is an
open matter. Done: base layer, and design members (beams, cables) joining anchors of the base or dropping to the ground below one
(`shared/kits/members.py`, `design` block of the intake). and flat panels resting on a member (`shared/kits/mounts.py`). Open: sub-assemblies, truss shapes, unifying panels
with the photovoltaic kit (US-008, CHG-008, CHG-010).

## Views and numbers of the model
`backends/views.py` draws the plan and the elevation from the model (PNG bytes; the `intake` module writes them as
figures). `shared/measures.py` gives the volume, the extent and the outline of each element. The intake publishes
`model.part_count`, `model.volume`, `model.length`, `model.width` and `model.height`, so that the brief of the council
and the demands have numbers to be held against.

## Design patterns in use
| Pattern | Where | Why |
|---|---|---|
| Plugin + Registry | `core/registry.py`, `manifest.json` | add modules and kits without touching the engine |
| Template Method | `core/pipeline.py` driving `core/module.py` | one execution sequence for all modules |
| Strategy / Adapter | backends | new output formats without editing the model |
| Repository | `knowledge/repository.py` | one access point to the research file |
| Presenter | `*/presenter.py` | formatting separated from calculation |
| Dependency Injection | `Pipeline(project, registry, build_directory)`, services | testability |

## SOLID
- **S**: parameters, domain, presenter, record and figures are separate files.
- **O**: new modules, kits and backends are added, not edited in.
- **L**: every `Module` is interchangeable for the pipeline.
- **I**: optional behaviour (`figures`, `warnings`) has defaults.
- **D**: the engine depends on the `Module` abstraction.

## Languages
Spanish is the default. `--lang en` overlays `inputs/i18n/en/<module>.json` on the inputs, renders `template.en.md`,
switches the number convention (`core/language.py`) and builds into `.modeler3d/build/en/`. A translation may replace
text only, never a value (`core/localization.py`). Both templates of a module must use the same markers.

## Clauses, optional inputs and issue state
`core/clauses.py` and `core/clause_library.py` fill project wording. A manifest may list `optional` outputs, used when
present. Modules report `blockers`; the pipeline writes `.modeler3d/build/status.json`.

## Design feedback
A module may return `Proposal(module, path, value, reason)`. The pipeline writes the value into the inputs where it is
defined, records it in `projects/<p>/decisions.json`, and runs the whole pipeline again until nothing else is asked
(maximum 5 passes).

## External data and tools
`Module.acquire` is the only step that may reach outside, through a cached, injectable source (`core/services.py`).
Running a modelling tool is done the same way.

## Execution
1. Load `project.json`; discover manifests.
2. Order modules from `requires` / `publishes`; imported envelopes can satisfy requirements.
3. For each: parse, compute, publish, render, write.
4. Compare with the previous envelope and list changed outputs.
5. Write `.modeler3d/build/exchange.json`.

## Incremental pipeline
A module is recalculated only when its fingerprint changes: the code of the harness, its directory, its input schema,
its inputs, the values it requires, its template, the language, the project settings, the installation and its static
assets. Before a recalculation the build folder of the module is cleared.

## Known limitations
- A failing module stops the run; earlier modules keep their new build files and `exchange.json` is not updated.
- Nothing answers a request automatically yet: the owner answers by publishing the output in its next envelope.

## Layout of a project and of its exports
One folder per project, `<project>/3d_model`, whatever the languages. In view: the models the user opens
(`model-base.*` and `model-con-panel.*`, each `.step`, `.sc`, `.ifc` and `.bimc`). Hidden, in `.modeler3d/`: the project
file, `inputs/`, `pending-data.md`, `cache/`, `build/` (the reports of the default language, and `build/<language>/` for
the others), the scripts and pictures of an export and each part built apart (`parts/`). `home()` finds the project file in
the hidden folder, or in view for a project laid out the old way; `modeler3d migrate` moves such a project.
`export --layer base` writes `model-base`; `export --layer design` writes `model-con-panel`, linked to `model-base` by
name, and never touches the files of the base. The tool builds each script from the folder of the models, so the link
keeps its relative path, and the script is moved into the hidden folder afterwards.
