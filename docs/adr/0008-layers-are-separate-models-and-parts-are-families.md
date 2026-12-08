# ADR 0008: a layer already made is never rebuilt, and a part that repeats is one definition

**Context.** The structure of the project was modelled and delivered. When the panels, the support and the bolts were
added, the structure was rebuilt and its files were overwritten; the user asked that it stay untouched and be used as an
external reference. The user also asked that a panel be drawn once and placed as many times as the parameters say, and
that in BIM it be a family; and that every family be kept in a library of the harness.
**Decision.**
1. A layer that was delivered is never rebuilt or overwritten by the work on another layer. A layer on top is its own
   model, with its own file names (`model-base`, `model-con-panel`), in the same folder, and the layer below enters it as
   an external reference by name: `export --layer design` links `model-base`. The scripts, pictures and parts are in the
   hidden folder, so that the user sees only the models. SolidCraft links the design of the base (`component.insert_design`), BIMCraft
   links its project (`link`). The files of the base stay identical, which git shows as no change.
2. A part that repeats is one definition and many placements. SolidCraft: one component for each part (not grounded) and
   one occurrence for each element. BIMCraft: one family for each box that is not a footing, with the tilt in its
   profile, and one component for each element; the family carries the IFC class of the element.
3. Every family an export draws is saved as a `.bimf` file in `components/` of the harness, with an index. The folder is
   outside git while its sizes come from private project inputs; the owner decides what of it is generic.
4. What the support fixes for another discipline is published as a handoff: the tilt of the panels follows from the
   geometry and goes to photovoltaic (`support.panel_tilt`); the energy study does not impose its own.
**Consequence.** Rules 29 and 30 of `CLAUDE.md`. The count of panels, rails and bolts follows from the parameters of the
base (posts, spacing) and the layout rules, and a change of a parameter changes instances, never definitions.
