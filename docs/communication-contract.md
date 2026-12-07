# Communication contract 1.1

The only agreement between harnesses. Each discipline keeps its own engine.

## Envelope
```json
{
  "contract_version": "1.0",
  "discipline": "3d-modeling",
  "project": "example",
  "module": {"id": "module-selection", "version": "1.0.0"},
  "revision": "<sha256 of outputs>",
  "outputs": [{"name": "array.dc_power", "value": 67.28, "unit": "kWp", "origin": "calculated", "status": "preliminary"}],
  "requests": [{"name": "fire.access_width", "from_discipline": "fire-protection", "reason": "walkway design"}]
}
```

| Field | Rule |
|---|---|
| `name` | dotted lower_snake_case, unique in the envelope |
| `unit` | mandatory; `-` if dimensionless |
| `origin` | `input`, `calculated`, `declared` |
| `status` | `preliminary` (default), `verified` |
| `revision` | content hash; a mismatch rejects the file |

## Exchange file
`.modeler3d/build/exchange.json` holds `discipline`, `project` and `modules` (a list of envelopes). It also holds
`synthetic_data: true` when the inputs are invented; such a file is never handed over.

## Questions and answers (1.1)
A request may carry `options`, the closed list of answers the asker can use:
```json
{"name": "structure.post_section", "from_discipline": "photovoltaic", "reason": "which kind of section is it?",
 "options": ["circular", "square", "rectangular"]}
```
The owner answers by publishing an output with the name of the request (origin `declared`) in its next envelope; the
asker runs again with it. A module returns its questions with `Module.requests`; they travel in its envelope and in
`exchange.json`. A 1.0 file is still read, and a request without options is written exactly as in 1.0.

## What the photovoltaic kit reads
Tables: `layout.placements`, `layout.frame`, `pv_module.datasheet`, `array.tilt`, `array.azimuth`, `site.mount_height`.
Posts: `structure.posts`, which the photovoltaic harness does not publish yet, so the modeller asks for it:
`along_offsets_m` (positions along the table, from its centre), `embedment_m` (buried depth, zero or more) and the
section (`section` circular, square or rectangular, with `diameter_m`, `side_m` or `width_m` and `height_m`, and an
optional `wall_m`). Posts stand under the centre line of the table; the modeller works out their height from the table.
Contradictions (a circular section with a width) are asked back through `structure.posts_section`.

## Consuming another discipline
Save one envelope as JSON, list it in `project.json` under `imports`, and require its output names.

## Validation and change
- `schemas/envelope.schema.json` describes the structure for consumers in any language.
- `python -m modeler3d validate <file>` rejects non-compliant files.
- Each run lists the outputs that changed since the previous one.
- A different major `contract_version` is rejected.

## Current limits
- `imports` reads single envelopes, not a whole exchange file.
- `requests` are transported and validated, but nothing answers them automatically yet: the answer is an output of the owner, imported by the asker.
- A harness that still validates strictly against 1.0 rejects a request with `options` until it adopts 1.1.
- The revision detects accidental edits; it is not a signature.
