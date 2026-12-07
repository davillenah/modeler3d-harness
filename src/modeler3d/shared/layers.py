"""One layer of a neutral model on its own: its elements and only the parts they use (ADR 0007, rule 22)."""


def only_layer(model, layer):
    """The model (``Model.to_dict``) reduced to the elements of ``layer``; None keeps everything."""
    if layer is None:
        return model
    elements = [e for e in model["elements"] if e["layer"] == layer]
    used = {e["part"] for e in elements}
    return {**model, "elements": elements, "parts": [p for p in model["parts"] if p["id"] in used]}
