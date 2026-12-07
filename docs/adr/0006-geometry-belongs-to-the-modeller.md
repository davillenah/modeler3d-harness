# ADR 0006: geometry belongs to the modeller; the disciplines are asked, not assumed
**Decision.** A discipline declares what a thing is (a kind of section from a closed vocabulary and its measures); only
this harness turns it into a shape (`shared/sections.py`, `shared/model.py`). When a declaration is incomplete or
contradicts itself (a circular section with a width and a height), the modeller does not choose: it asks back with a
request that carries `options` (contract 1.1), and the part waits as an open matter.
**Consequence.** The disciplines never import geometry. Contract 1.1 adds `Request.options`, compatible with 1.0. The
owner answers by publishing the named output in its next envelope.
