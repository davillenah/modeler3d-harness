# Testing

Run everything: `python -m unittest discover -s tests -t .` (standard library only).

| Kind | Folder | Proves |
|---|---|---|
| Unit | `tests/unit` | engine, contract, knowledge, council |
| Architecture | `tests/unit/test_architecture.py` | dependency direction, purity, documentation, template hygiene |
| Integration | `tests/integration` | pipeline with a stub plugin, command line |
| Agents | `tests/agents` | roster, permissions, mandatory rules |

## Private project data
`projects/` is not versioned. Tests never need it: they build their own small projects in temporary folders.

## Golden files
`tests/golden/files/agents.json` holds the roster of agents. Golden files of reports and models are added with the first
modules. A golden file changes only on purpose, with the diff explained.

## Not covered
- External tools (SolidCraft, IFC readers) are never run in the tests: scripts and files are checked as data.
- Agent tests are structural. Model judgement is not deterministic and is not unit tested.
