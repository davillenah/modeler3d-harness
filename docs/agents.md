# Agents

Definitions in `.claude/agents/`, usable by Claude Code when it is opened in `modeler3d-harness`.

| Team | Agent | Role | Can write |
|---|---|---|---|
| engineering | `discipline-expert` | modelling judgement, guides research, records knowledge | knowledge base (CLI) |
| engineering | `researcher` | one question, Haiku, low effort, at most 2 | no |
| solutions | `m3d-geometry-expert` | council: parametric solids, parts, instances, measures; Haiku, low effort | no |
| solutions | `m3d-bim-expert` | council: IFC, spatial structure, systems, federation; Haiku, low effort | no |
| solutions | `m3d-works-expert` | council: coordination, fabrication, quantities, cost; challenger; Haiku, low effort | no |
| study | `document-reader` | reads half of a document; Haiku, low effort; two at a time | no |
| study | `document-verifier` | checks against the page images and corrects; Sonnet, medium effort; two at a time | extracted data only |
| platform | `developer` | code, tests, documentation | yes |
| platform | `auditor` | independent review | no |
| platform | `verifier` | runs tests, pipelines and privacy check | no |
| platform | `delivery-auditor` | quality gate of every delivery, real project or simulation; Opus, medium effort | no |

Rules for all of them: `CLAUDE.md`. They are started only on demand; running a module starts none.

`Edit`, `Write`, `Bash` and `Agent` permissions cannot be narrowed by the definition itself: which files the expert
or a verifier changes is limited by instruction, not enforced.

## Solution council
The `brainstorm` skill makes the three experts propose, challenge each other and return one proposal that the user
accepts or rejects. Their knowledge is in `knowledge/experts/`. A small model at low effort gives questions and
options, not authority: every claim needs verification. Inside a project, the debate is a stage of every simulation
(`simulate` skill).

## Modelling tools and MCP
Tool servers (SolidCraft, IFC, BIM) are enabled per agent profile and never all together: a modelling profile with the
solid modeller, and a coordination profile with the IFC reader. They are read only by default and limited to the
project folder (rule 24). None is configured in this repository yet.

## Private library
`library/` is where the user leaves standards and documents. The `study-library` skill studies each one once: two
`document-reader` agents read it, the main session stores the results, two `document-verifier` agents check them
against the page images and correct them. Private memory is `library/memory/`. Nothing there is versioned.

There is no coordinator agent: the main session coordinates through the `sprint-loop` skill.
