"""One colour for each system of the model, the same in every backend and view."""

PALETTE = ("#3b6ea5", "#c0792b", "#4f8f6a", "#8a5a9e", "#a8514e")


def by_system(model):
    """``{system: colour}`` in a stable order, so a system keeps its colour in every output."""
    return {name: PALETTE[index % len(PALETTE)]
            for index, name in enumerate(sorted({e["system"] for e in model["elements"]}))}
