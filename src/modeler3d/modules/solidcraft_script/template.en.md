# Introduction

SolidCraft command script written from the neutral model: @@COMMAND_COUNT@@ commands.

# Design data

What the script must build, according to the model: @@EXPECTED_BODIES@@ bodies and @@EXPECTED_VOLUME@@ m³.

# General calculation methodology

Each distinct part is built once at the origin and every element is a rigid copy of it, named with the identifier of
the element. The parts are removed at the end. SolidCraft lengths are millimetres. The script is verified by measuring
it with the tool, without touching the model: the source is always the neutral model.

# Calculation

Analytic volume of each part (a box, or a section times its length, hollow when it has a wall) times its uses.
Volume tolerance: @@TOLERANCE@@ %. Extent tolerance: @@EXTENT_TOLERANCE@@ mm, measured on the box that holds every body:
it checks the placement and orientation of each element.

# Results

| | Model | SolidCraft |
|---|---|---|
| Bodies | @@EXPECTED_BODIES@@ | @@MEASURED_BODIES@@ |
| Volume (m³) | @@EXPECTED_VOLUME@@ | @@MEASURED_VOLUME@@ |
| Extent X × Y × Z (m) | @@EXPECTED_EXTENT@@ | @@MEASURED_EXTENT@@ |

# Conclusions

@@VERDICT@@

# References

Tool guides, read as data.

# Annexes
