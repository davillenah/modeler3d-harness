"""2D views drawn from the neutral model: plan and elevation, returned as PNG bytes. Nothing touches a file."""
import io

from modeler3d.shared import palette
from modeler3d.shared.measures import extent, outline_points

EDGE = "#26323c"


def _hull(points):
    """Convex hull of 2D points (monotone chain): the silhouette of one element."""
    points = sorted(set(points))
    if len(points) < 3:
        return points

    def half(sequence):
        chain = []
        for p in sequence:
            while len(chain) >= 2 and (chain[-1][0] - chain[-2][0]) * (p[1] - chain[-2][1]) \
                    - (chain[-1][1] - chain[-2][1]) * (p[0] - chain[-2][0]) <= 0:
                chain.pop()
            chain.append(p)
        return chain[:-1]
    return half(points) + half(reversed(points))


def _draw(model, pick, labels, title, ground=False, alpha=0.85):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot
    from matplotlib.patches import Polygon

    colours = palette.by_system(model)
    box = extent(model)
    figure, axis = pyplot.subplots(figsize=(7, _height_in(pick, box)), dpi=130)
    for element in sorted(model["elements"], key=lambda e: e["placement"]["z_m"]):
        shape = _hull([pick(point) for point in outline_points(model, element)])
        axis.add_patch(Polygon(shape, closed=True, facecolor=colours[element["system"]], edgecolor=EDGE,
                               linewidth=0.6, alpha=alpha))
    if ground:
        axis.axhline(0, color=EDGE, linewidth=1.0, linestyle="--")
    axis.set_xlim(*_limits(pick, box, 0))
    axis.set_ylim(*_limits(pick, box, 1))
    axis.set_aspect("equal")
    axis.grid(True, linewidth=0.3, alpha=0.5)
    axis.set_xlabel(labels[0])
    axis.set_ylabel(labels[1])
    axis.set_title(title)
    axis.legend(handles=[Polygon([(0, 0)], facecolor=c, edgecolor=EDGE, label=n) for n, c in colours.items()],
                loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=len(colours), fontsize=7, frameon=False)
    buffer = io.BytesIO()
    figure.tight_layout()
    figure.savefig(buffer, format="png", bbox_inches="tight")
    pyplot.close(figure)
    return buffer.getvalue()


def _height_in(pick, box):
    """Height of the figure in inches: the drawing keeps its proportions without a wide empty frame."""
    (x0, y0), (x1, y1) = pick(tuple(box["min_m"])), pick(tuple(box["max_m"]))
    ratio = abs(y1 - y0) / max(abs(x1 - x0), 1e-9)
    return min(7.0, max(2.8, 5.6 * ratio + 1.4))


def _limits(pick, box, index):
    corners = [pick(point) for point in (tuple(box["min_m"]), tuple(box["max_m"]))]
    low, high = min(c[index] for c in corners), max(c[index] for c in corners)
    margin = max((high - low) * 0.06, 0.3)
    return low - margin, high + margin


def plan_png(model, labels, title):
    """View from above: x east, y north."""
    return _draw(model, lambda p: (p[0], p[1]), labels, title, alpha=0.5)


def elevation_png(model, labels, title):
    """View from the south: x east, z up."""
    return _draw(model, lambda p: (p[0], p[2]), labels, title, ground=True)
