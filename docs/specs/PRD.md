# Product requirements

## Purpose
Build one neutral, traceable 3D model from the data that any discipline publishes, check it, and write it with the
available backends.

## Users
A designer who owns the project data, the engineers of each discipline, and the professional who reviews and signs.

## In scope
- Intake of envelopes of the communication contract from any discipline, with open matters for what is missing.
- A neutral model with parts, instances, systems, ports and materials.
- Backends: SolidCraft script and STEP, IFC, 2D views (later phases).
- Checks (counts, volume, bounding box, mass), coordination (clashes, clearances) and quantities.
- Reports in Spanish or English, rebuilt from templates on every run, and numbered simulations.

## Out of scope
- The engineering calculation of each discipline: it belongs to its own harness.
- Approval of engineering.

## Requirements
1. A change in an earlier module propagates through the whole pipeline.
2. Templates hold no project data and are never written by code.
3. Nothing is invented: what is missing is an open matter requested from its discipline.
4. Nothing private is published to the repository.
