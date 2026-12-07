# ADR 0005: the neutral model is the source; outputs are generated from it
**Decision.** The model is JSON with stable identifiers and fixed precision. SolidCraft scripts, IFC files and 2D views
are generated from it. A format is never converted into another.
**Consequence.** No output loses information because of another. Each backend is an adapter returning bytes or a
script; running an external tool is an injectable service. The IFC identifiers derive from the stable identifiers, so
the same model always gives the same file.
