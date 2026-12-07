# modeler3d-harness

3D modelling harness. It receives the design of any discipline (photovoltaic, fire protection, electrical, HVAC,
piping, structures...) through the versioned communication contract, builds one neutral 3D model, checks it and writes
it with the available backends. Each discipline keeps its own harness and engine; this one only models.

## Quick start
No installation needed:
```
python harness.py modules
python -m unittest discover -s tests -t .
```
Requires Python 3.11+. Backends are optional and are called through services, never needed to run the tests.

## Layout
| Path | Content |
|---|---|
| `src/modeler3d/core` | Engine: registry, pipeline, parameters, templating, simulations, council |
| `src/modeler3d/contracts` | Communication contract |
| `src/modeler3d/modules` | One self-contained plugin per memo (`model-basis`, `intake`) |
| `src/modeler3d/shared` | Neutral model and the kits of each discipline |
| `examples/` | Invented projects that run the whole pipeline |
| `src/modeler3d/knowledge` | Research repository |
| `projects/` | Data of each job (private, not versioned) |
| `knowledge/` | Research, standards data and what the experts know |
| `.claude/` | Agents, skills, rules and hooks |
| `tests/` | Unit, integration and agent tests |
| `docs/` | Documentation |

## Documentation
[Architecture](docs/architecture.md) · [Coding standards](docs/coding-standards.md) · [Testing](docs/testing.md) ·
[Communication contract](docs/communication-contract.md) · [Agents](docs/agents.md) ·
[Adding a module](docs/adding-a-module.md) · [Project setup](docs/project-setup.md) · [Decisions](docs/adr) ·
[Backlog](docs/agile/PRODUCT_BACKLOG.md)

## Status
Stage G1: the neutral model, the photovoltaic kit and the modules `model-basis` and `intake` exist; the example
`examples/photovoltaic` runs the pipeline. No backend yet. The plan and
the phases are in `docs/agile/PRODUCT_BACKLOG.md`.

Results are preliminary until a licensed professional reviews and signs them.

## What is not in this repository
Project inputs, models, images, reports and the private library are not versioned.
