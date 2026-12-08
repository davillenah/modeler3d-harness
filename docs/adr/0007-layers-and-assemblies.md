# ADR 0007: the model is built in layers and ends as an assembly
**Context.** The user wants the harness to model first what already exists (a structure, a building, the site), then
what each discipline adds on top of it, and to finish with one optimised assembly, not a loose list of solids.
**Decision.**
1. Every element belongs to a layer: `base` (what exists; read only context, built from a survey of the project, not
   from a discipline) or `design` (what a discipline adds). `Element.layer` is part of the neutral model.
2. The base layer is built first by a kit that reads the project inputs. A value that is not surveyed is an open matter;
   it is never guessed. The base elements carry ports (`anchor`) where later layers can rest.
3. The design layers are placed relative to base elements through their ports, not by absolute coordinates (next step).
4. The assembly is hierarchical and light: each distinct part is defined once; what repeats (a portal, a bay) becomes
   a sub-assembly defined once and instanced (next step; SolidCraft `parts.insert` is to be tried first).
**Consequence.** Rule 22 and 26 stay: the neutral model is the source and parts are defined once. Checks between layers
(clash with the base, support, fit) become possible. This step delivers points 1 and 2; points 3 and 4 follow (see ADR 0008).
