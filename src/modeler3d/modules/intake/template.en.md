# Introduction

Intake into the 3D model of what each discipline publishes. Result: @@ELEMENT_COUNT@@ elements and @@PART_COUNT@@ distinct parts.

# Design data

Elements by discipline of origin:

@@SOURCE_TABLE@@

Views drawn by the harness from the model:

![Plan of the model](./assets/plan.png){ width=90% }

::: {custom-style="Anexo"}
Figure 1. Plan of the model.
:::

![Elevation of the model](./assets/elevation.png){ width=90% }

::: {custom-style="Anexo"}
Figure 2. Elevation of the model, seen from the south.
:::

# General calculation methodology

Each discipline has a kit that translates its published results into parts and elements of the neutral model. A
distinct part is defined once and every use is an instance. A kit never estimates a missing value: it declares it as an
open matter and requests it from its discipline through the contract.

# Calculation

Positions, sizes and orientations come from what the discipline published; the model rounds them to the precision of
the model basis.

# Results

The neutral model is published as `model.neutral`, with its element count and the open matters; the requests travel in the envelope.

# Conclusions

Open matters:

@@OPEN_MATTERS@@

Requests to other disciplines:

@@REQUESTS@@

# References

Communication contract 1.0 of the harness.

# Annexes
