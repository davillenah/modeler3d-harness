# Setting up a project

## Start
`python harness.py new <directory> --from <existing project>` keeps the modules and the wording and empties every
design value. `pending-data.md` lists what is missing.

## Project file
`project.json` holds `id`, `discipline`, `modules`, optional `imports` (envelopes of other disciplines),
`plugin_directories`, `publish`, `system_type` (`federated` by default, or `single-discipline`) and `installation`:

```json
"installation": {"detail": "design", "frame": "local", "country": "XX"}
```

`detail` is `schematic`, `design` or `fabrication`; `frame` is `local` or `georeferenced`. A module without a method for
them is not calculated and is listed as an open matter.

## Simulations
`python harness.py simulate <project> [--offline]` runs the whole pipeline in the language the user chose (`language` in `project.json`, Spanish by default; `--lang` overrides it, and `--lang es en` makes both) and writes the next
`sim-NNN/` folder of `simulations/`. See rules 16 to 21 of `CLAUDE.md`.

## Issue state
`python harness.py status <project>` shows `draft` while any module reports an open matter, with the list.
