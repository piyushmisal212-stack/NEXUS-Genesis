
import math
import re

from pathlib import Path
from uuid import uuid4

from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

from matplotlib.patches import (
    Rectangle,
    Circle,
    Ellipse,
    Polygon,
    FancyArrowPatch,
    FancyBboxPatch,
    PathPatch
)

from matplotlib.path import Path as MplPath


OUTPUT_DIR = (
    Path(__file__).resolve().parent.parent
    / "generated"
)

BACKGROUND = "#0d1521"

COLORS = {
    "cyan": "#22d3ee",
    "blue": "#60a5fa",
    "red": "#f87171",
    "green": "#4ade80",
    "yellow": "#fbbf24",
    "orange": "#fb923c",
    "purple": "#c084fc",
    "white": "#e2e8f0",
    "muted": "#94a3b8",
    "dark": "#142131",
    "grey": "#475569",
    "gray": "#475569",
    "none": "none"
}


# ==========================================
# VALIDATION
# ==========================================

def number(value, low=-1000, high=2000):

    if type(value) not in (int, float):

        raise ValueError(
            "Expected a numerical value."
        )

    if not math.isfinite(value):

        raise ValueError(
            "Non-finite numerical value."
        )

    if not low <= value <= high:

        raise ValueError(
            "Numerical value out of range."
        )

    return float(value)


def color(value, default="cyan"):

    if not isinstance(value, str):
        value = default

    value = value.lower()

    if value in COLORS:

        return COLORS[value]

    if re.fullmatch(
        r"#[0-9a-f]{6}", value
    ):

        return value

    return COLORS.get(default, "#22d3ee")


def safe_text(value, limit=250):

    if not isinstance(value, str):

        raise ValueError(
            "Text must be a string."
        )

    return value[:limit]


def get_points(element, minimum=2):

    points = element.get("points", [])

    if not isinstance(points, list):

        raise ValueError(
            "Invalid point collection."
        )

    if not minimum <= len(points) <= 150:

        raise ValueError(
            "Invalid number of points."
        )

    validated = []

    for point in points:

        if (
            not isinstance(point, list)
            or len(point) != 2
        ):

            raise ValueError(
                "Invalid coordinate pair."
            )

        validated.append((
            number(point[0]),
            number(point[1])
        ))

    return validated


# ==========================================
# DRAWING ENGINE
# ==========================================

def draw_element(ax, element):

    if not isinstance(element, dict):

        raise ValueError(
            "Invalid drawing element."
        )

    kind = element.get("kind")

    stroke = color(
        element.get("stroke", "cyan")
    )

    fill = color(
        element.get("fill", "none"),
        default="none"
    )

    width = number(
        element.get("width", 2),
        0.1, 12
    )

    alpha = number(
        element.get("alpha", 1),
        0, 1
    )

    dashed = (
        "--"
        if element.get("dashed") is True
        else "-"
    )

    # ======================================
    # LINE
    # ======================================

    if kind == "line":

        ax.plot(
            [
                number(element["x1"]),
                number(element["x2"])
            ],
            [
                number(element["y1"]),
                number(element["y2"])
            ],
            color=stroke,
            linewidth=width,
            linestyle=dashed,
            alpha=alpha
        )

    # ======================================
    # ARROW
    # ======================================

    elif kind == "arrow":

        start = (
            number(element["x1"]),
            number(element["y1"])
        )

        end = (
            number(element["x2"]),
            number(element["y2"])
        )

        arrow_style = (
            "<->"
            if element.get("double") is True
            else "-|>"
        )

        arrow = FancyArrowPatch(
            start,
            end,
            arrowstyle=arrow_style,
            mutation_scale=15,
            color=stroke,
            linewidth=width,
            linestyle=dashed,
            alpha=alpha,
            shrinkA=0,
            shrinkB=0
        )

        ax.add_patch(arrow)

    # ======================================
    # RECTANGLE
    # ======================================

    elif kind == "rect":

        x = number(element["x"])
        y = number(element["y"])

        w = number(element["w"], 1, 1200)
        h = number(element["h"], 1, 800)

        rounded = element.get(
            "rounded", False
        )

        if rounded is True:

            shape = FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle=(
                    "round,pad=0,"
                    "rounding_size=12"
                ),
                facecolor=fill,
                edgecolor=stroke,
                linewidth=width,
                linestyle=dashed,
                alpha=alpha
            )

        else:

            shape = Rectangle(
                (x, y),
                w,
                h,
                facecolor=fill,
                edgecolor=stroke,
                linewidth=width,
                linestyle=dashed,
                alpha=alpha
            )

        ax.add_patch(shape)

    # ======================================
    # CIRCLE
    # ======================================

    elif kind == "circle":

        shape = Circle(
            (
                number(element["x"]),
                number(element["y"])
            ),
            radius=number(
                element["r"], 1, 600
            ),
            facecolor=fill,
            edgecolor=stroke,
            linewidth=width,
            linestyle=dashed,
            alpha=alpha
        )

        ax.add_patch(shape)

    # ======================================
    # ELLIPSE
    # ======================================

    elif kind == "ellipse":

        shape = Ellipse(
            (
                number(element["x"]),
                number(element["y"])
            ),
            width=number(
                element["w"], 1, 1200
            ),
            height=number(
                element["h"], 1, 800
            ),
            angle=number(
                element.get("rotation", 0),
                -360, 360
            ),
            facecolor=fill,
            edgecolor=stroke,
            linewidth=width,
            linestyle=dashed,
            alpha=alpha
        )

        ax.add_patch(shape)

    # ======================================
    # POLYGON
    # ======================================

    elif kind == "polygon":

        points = get_points(
            element, minimum=3
        )

        shape = Polygon(
            points,
            closed=True,
            facecolor=fill,
            edgecolor=stroke,
            linewidth=width,
            linestyle=dashed,
            alpha=alpha
        )

        ax.add_patch(shape)

    # ======================================
    # POLYLINE
    # ======================================

    elif kind == "polyline":

        points = get_points(element)

        xs = [point[0] for point in points]
        ys = [point[1] for point in points]

        ax.plot(
            xs,
            ys,
            color=stroke,
            linewidth=width,
            linestyle=dashed,
            alpha=alpha
        )

    # ======================================
    # CURVE
    # ======================================

    elif kind == "curve":

        points = get_points(
            element, minimum=4
        )

        # Cubic Bezier curve:
        # start, control 1, control 2, end

        if len(points) != 4:

            raise ValueError(
                "Curve requires four points."
            )

        path = MplPath(
            points,
            [
                MplPath.MOVETO,
                MplPath.CURVE4,
                MplPath.CURVE4,
                MplPath.CURVE4
            ]
        )

        shape = PathPatch(
            path,
            facecolor="none",
            edgecolor=stroke,
            linewidth=width,
            linestyle=dashed,
            alpha=alpha
        )

        ax.add_patch(shape)

    # ======================================
    # TEXT LABEL
    # ======================================

    elif kind == "text":

        alignment = element.get(
            "align", "center"
        )

        if alignment not in (
            "left", "center", "right"
        ):

            alignment = "center"

        ax.text(
            number(element["x"]),
            number(element["y"]),
            safe_text(element["text"]),
            fontsize=number(
                element.get("size", 12),
                7, 30
            ),
            color=color(
                element.get("color", "white"),
                default="white"
            ),
            ha=alignment,
            va="center",
            fontweight=(
                "bold"
                if element.get("bold") is True
                else "normal"
            ),
            rotation=number(
                element.get("rotation", 0),
                -360, 360
            ),
            alpha=alpha,
            clip_on=True,
            parse_math=False,
            zorder=10
        )

    else:

        raise ValueError(
            f"Unsupported drawing element: {kind}"
        )


# ==========================================
# MAIN VISUAL GENERATOR
# ==========================================

def generate_dynamic_diagram(spec):

    if not isinstance(spec, dict):

        raise ValueError(
            "Invalid visual specification."
        )

    elements = spec.get("elements", [])

    if not isinstance(elements, list):

        raise ValueError(
            "Elements must be a list."
        )

    if not 1 <= len(elements) <= 120:

        raise ValueError(
            "A diagram must contain "
            "between 1 and 120 elements."
        )

    title = safe_text(
        spec.get("title", "Technical diagram"),
        100
    )

    caption = safe_text(
        spec.get(
            "caption",
            "AI-generated conceptual illustration."
        ),
        350
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = (
        OUTPUT_DIR
        / f"dynamic_{uuid4().hex}.png"
    )

    fig = Figure(
        figsize=(10, 6.8),
        dpi=130,
        facecolor=BACKGROUND
    )

    FigureCanvasAgg(fig)

    try:

        ax = fig.add_axes(
            [0.03, 0.04, 0.94, 0.84]
        )

        ax.set_facecolor(BACKGROUND)

        # Coordinate system:
        # x: 0 to 1000
        # y: 0 to 600
        # origin: top-left

        ax.set_xlim(0, 1000)
        ax.set_ylim(600, 0)

        ax.set_aspect(
            "equal",
            adjustable="box"
        )

        ax.axis("off")

        fig.suptitle(
            title,
            color="#22d3ee",
            fontsize=17,
            fontweight="bold",
            y=0.95,
            parse_math=False
        )

        for element in elements:

            draw_element(
                ax, element
            )

        fig.savefig(
            output_path,
            facecolor=BACKGROUND
        )

    finally:

        fig.clear()

    return {
        "title": title,
        "path": output_path,
        "caption": (
            caption
            + "\nAI-generated schematic. "
            "Not necessarily to scale."
        )
    }
