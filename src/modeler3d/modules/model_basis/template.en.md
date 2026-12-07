# Introduction

Common basis of the 3D model of the project @@PROJECT_NAME@@: units, precision and materials used by every part.

# Design data

Lengths in @@LENGTH_UNIT@@. Model values are rounded to @@DECIMALS@@ decimals.

Defined materials (@@MATERIAL_COUNT@@):

@@MATERIAL_TABLE@@

# General calculation methodology

The neutral model is the single source: SolidCraft scripts, IFC files and 2D views are generated from it. Each distinct
part is defined once and every use is an instance. Nothing is invented: what is missing stays an open matter and is
requested from the discipline that owns it.

# Calculation

This memo does not calculate: it fixes the conventions the others share.

# Results

The conventions are published as `basis.settings` for the modules that build the model.

# Conclusions

Every part of the model uses a material of this list and the stated precision.

# References

Communication contract 1.0 of the harness.

# Annexes
