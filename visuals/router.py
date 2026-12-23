
import json
import math
import re
import logging

from visuals.beam_bending import (
    generate_beam_bending_diagram
)

from visuals.dynamic import (
    generate_dynamic_diagram
)


logger = logging.getLogger(__name__)

VISUAL_START = "[[VISUAL:"
VISUAL_END = "]]"

MAX_INSTRUCTION_LENGTH = 30000
MAX_VISUALS = 2

DECODER = json.JSONDecoder()


# ==========================================
# AI VISUAL INSTRUCTIONS
# ==========================================

VISUAL_INSTRUCTIONS = """
NEXUS VISUAL INTELLIGENCE:

You can generate original schematic diagrams
and scientific illustrations directly inside
your conversation.

Automatically include a diagram when it would
meaningfully improve the user's understanding.

You have two visual tools.

==========================================
TOOL 1: BEAM BENDING
==========================================

For a simply supported beam with a central
downward point load, use:

[[VISUAL:{"type":"beam_bending","load_kN":10,"length_m":2,"E_GPa":200,"I_m4":8.33e-7}]]

Parameters:
- load_kN: central load in kN
- length_m: span in metres
- E_GPa: Young's modulus in GPa
- I_m4: second moment of area in m^4

Use reasonable illustrative assumptions
when values are not specified.

Clearly state those assumptions.

Do not use this tool for unsupported beam
conditions or different loading arrangements.

==========================================
TOOL 2: DYNAMIC DIAGRAM
==========================================

For general visual explanations, use:

[[VISUAL:{"type":"dynamic","title":"Example diagram","caption":"Conceptual illustration","elements":[{"kind":"circle","x":500,"y":300,"r":80,"stroke":"cyan","fill":"dark"},{"kind":"text","x":500,"y":300,"text":"Example","size":16}]}]]

CANVAS:

Width: 1000
Height: 600

Origin: top-left.
X increases rightwards.
Y increases downwards.

Keep important content inside:

x = 40 to 960
y = 40 to 560

==========================================
SUPPORTED DRAWING ELEMENTS
==========================================

LINE:
{"kind":"line","x1":100,"y1":100,"x2":400,"y2":100,"stroke":"cyan","width":2}

ARROW:
{"kind":"arrow","x1":100,"y1":100,"x2":400,"y2":100,"stroke":"yellow","width":2}

Use "double":true for double-headed arrows.

RECTANGLE:
{"kind":"rect","x":100,"y":100,"w":200,"h":120,"stroke":"cyan","fill":"dark","rounded":true}

Rectangles MUST use x, y, w and h.
Never use x1, y1, x2, y2 for rectangles.

CIRCLE:
{"kind":"circle","x":500,"y":300,"r":60,"stroke":"cyan","fill":"dark"}

ELLIPSE:
{"kind":"ellipse","x":500,"y":300,"w":300,"h":150,"stroke":"muted","fill":"none","rotation":0}

POLYGON:
{"kind":"polygon","points":[[100,100],[200,100],[150,200]],"stroke":"cyan","fill":"dark"}

POLYLINE:
{"kind":"polyline","points":[[100,200],[150,100],[200,200]],"stroke":"cyan","width":2}

CURVE:
{"kind":"curve","points":[[100,300],[250,80],[750,80],[900,300]],"stroke":"cyan","width":2}

A curve requires exactly four points:
start, control point 1, control point 2, end.

TEXT:
{"kind":"text","x":500,"y":300,"text":"Label","size":14,"color":"white","align":"center","bold":true}

==========================================
STYLE ATTRIBUTES
==========================================

stroke: outline colour
fill: interior colour
width: line thickness from 0.1 to 12
alpha: opacity from 0 to 1
dashed: true or false

Available colours:

cyan, blue, red, green, yellow,
orange, purple, white, muted,
dark, grey, none.

Hexadecimal colours are supported.

==========================================
DESIGN RULES
==========================================

- Use clean and meaningful illustrations.
- Use readable labels.
- Avoid overlapping text and shapes.
- Prefer simple diagrams over excessive detail.
- Use arrows to show direction and relationships.
- Prefer 5 to 40 elements per diagram.
- Never exceed 120 elements per diagram.
- Maximum two diagrams per response.
- Use scientifically accurate relationships.
- Label conceptual diagrams as not to scale.
- Prefer the scientific beam engine when applicable.
- Never claim conceptual drawings are verified
  engineering simulations.

For multi-stage processes such as a four-stroke
engine, use a clean two-by-two panel layout or
two separate diagrams.

==========================================
RESPONSE FORMAT
==========================================

Explain the concept naturally.

Insert the visual instruction where the diagram
belongs in the explanation.

Each complete visual instruction MUST appear
on its own line.

Use compact valid JSON on a single line.

All property names and text strings must use
double quotes.

Do not include trailing commas.

Close all arrays and objects correctly.

The final JSON object must be followed by
the two closing visual brackets.

Never place visual instructions inside
Markdown code blocks.

Continue the explanation below the diagram.

Never expose internal drawing instructions.

Do not claim successful rendering before
the application renders the diagram.

You can create schematic illustrations,
not photorealistic images or verified
simulations of arbitrary physical systems.
"""


# ==========================================
# NUMERICAL VALIDATION
# ==========================================

def validate_number(
    data, key, default, low, high
):

    value = data.get(key, default)

    if type(value) not in (int, float):

        raise ValueError(
            f"Invalid parameter: {key}"
        )

    if not math.isfinite(value):

        raise ValueError(
            f"Non-finite parameter: {key}"
        )

    if not low <= value <= high:

        raise ValueError(
            f"Parameter out of range: {key}"
        )

    return float(value)


# ==========================================
# NORMALISE DRAWING ELEMENTS
# ==========================================

def normalise_elements(data):

    elements = data.get("elements", [])

    if not isinstance(elements, list):

        raise ValueError(
            "Drawing elements must be a list."
        )

    if not 1 <= len(elements) <= 120:

        raise ValueError(
            "Invalid number of drawing elements."
        )

    cleaned = []

    for index, element in enumerate(elements):

        if not isinstance(element, dict):

            raise ValueError(
                f"Invalid element at index {index}"
            )

        item = element.copy()

        # Some models describe rectangles using
        # two opposite corners instead of x/y/w/h.

        if item.get("kind") == "rect":

            corner_keys = (
                "x1", "y1", "x2", "y2"
            )

            standard_keys = (
                "x", "y", "w", "h"
            )

            if (
                not all(
                    key in item
                    for key in standard_keys
                )
                and all(
                    key in item
                    for key in corner_keys
                )
            ):

                coordinates = [
                    item[key]
                    for key in corner_keys
                ]

                if not all(
                    type(value) in (int, float)
                    and math.isfinite(value)
                    for value in coordinates
                ):

                    raise ValueError(
                        "Invalid rectangle coordinates."
                    )

                x1, y1, x2, y2 = coordinates

                # A zero-area rectangle is a line.
                if x1 == x2 or y1 == y2:

                    item["kind"] = "line"

                else:

                    item["x"] = min(x1, x2)
                    item["y"] = min(y1, y2)

                    item["w"] = abs(x2 - x1)
                    item["h"] = abs(y2 - y1)

        cleaned.append(item)

    result = data.copy()
    result["elements"] = cleaned

    return result


# ==========================================
# VISUAL GENERATION
# ==========================================

def generate_visual(instruction):

    try:

        return _generate_visual(instruction)

    except Exception as error:

        # Display actual rendering errors in
        # the VS Code terminal for debugging.

        logger.exception(
            "NEXUS visual generation failed: %s",
            error
        )

        raise


def _generate_visual(instruction):

    if len(instruction) > MAX_INSTRUCTION_LENGTH:

        raise ValueError(
            "Visual instruction is too large."
        )

    data = json.loads(instruction)

    if not isinstance(data, dict):

        raise ValueError(
            "Expected a JSON object."
        )

    visual_type = data.get("type")

    # --------------------------------------
    # SCIENTIFIC BEAM ENGINE
    # --------------------------------------

    if visual_type == "beam_bending":

        load = validate_number(
            data, "load_kN",
            10.0, 0.001, 10000
        )

        length = validate_number(
            data, "length_m",
            2.0, 0.01, 100
        )

        modulus = validate_number(
            data, "E_GPa",
            200.0, 0.01, 1000
        )

        inertia = validate_number(
            data, "I_m4",
            8.33e-7, 1e-15, 100
        )

        path = generate_beam_bending_diagram(
            load_kN=load,
            length_m=length,
            E_GPa=modulus,
            I_m4=inertia
        )

        return {
            "title": "Beam bending visualisation",
            "path": path,
            "caption": (
                f"Central point load: {load:g} kN"
                f" | Span: {length:g} m\n"
                "Linear-elastic educational model. "
                "Deformation exaggerated."
            )
        }

    # --------------------------------------
    # DYNAMIC DRAWING ENGINE
    # --------------------------------------

    if visual_type == "dynamic":

        cleaned = normalise_elements(data)

        return generate_dynamic_diagram(
            cleaned
        )

    raise ValueError(
        f"Unsupported visual type: {visual_type}"
    )


# ==========================================
# MALFORMED INSTRUCTION RECOVERY
# ==========================================

def recover_instruction_end(response, start):

    # Look for an object followed by the
    # visual closing delimiter.
    #
    # Unlike the previous parser, this does
    # not treat every ]] as the end.

    match = re.search(
        r"\}\s*\]\]",
        response[start:]
    )

    if match:

        return start + match.end()

    # Instructions should occupy one line.

    newline = response.find("\n", start)

    if newline != -1:

        return newline + 1

    return len(response)


# ==========================================
# STRUCTURED RESPONSE PARSER
# ==========================================

def split_response(response):

    sections = []
    position = 0
    diagram_count = 0

    while position < len(response):

        start = response.find(
            VISUAL_START,
            position
        )

        # No more diagrams
        if start == -1:

            remaining = response[
                position:
            ].strip()

            if remaining:

                sections.append(
                    ("text", remaining)
                )

            break

        # Keep text before the diagram
        previous_text = response[
            position:start
        ].strip()

        if previous_text:

            sections.append(
                ("text", previous_text)
            )

        json_start = start + len(
            VISUAL_START
        )

        # Skip whitespace before JSON
        while (
            json_start < len(response)
            and response[json_start].isspace()
        ):

            json_start += 1

        try:

            # Decode the entire JSON object.
            # Nested arrays and objects are
            # handled by Python's JSON decoder.

            data, json_end = DECODER.raw_decode(
                response,
                json_start
            )

            if not isinstance(data, dict):

                raise ValueError(
                    "Visual must contain an object."
                )

            delimiter_start = json_end

            while (
                delimiter_start < len(response)
                and response[
                    delimiter_start
                ].isspace()
            ):

                delimiter_start += 1

            if not response.startswith(
                VISUAL_END,
                delimiter_start
            ):

                raise ValueError(
                    "Missing visual closing delimiter."
                )

            instruction = response[
                json_start:json_end
            ]

            position = (
                delimiter_start
                + len(VISUAL_END)
            )

            if (
                len(instruction)
                > MAX_INSTRUCTION_LENGTH
            ):

                sections.append((
                    "text",
                    "[Diagram omitted: "
                    "instruction too large.]"
                ))

                continue

            if diagram_count < MAX_VISUALS:

                sections.append((
                    "visual",
                    instruction
                ))

                diagram_count += 1

        except (ValueError, RecursionError) as error:

            logger.warning(
                "Invalid visual instruction: %s",
                error
            )

            sections.append((
                "text",
                "[Diagram unavailable: "
                "invalid drawing instructions.]"
            ))

            position = recover_instruction_end(
                response,
                json_start
            )

    return sections


# ==========================================
# CLEAN TEXT FOR CLIPBOARD
# ==========================================

def plain_response(response):

    sections = split_response(response)

    return "\n\n".join(
        content
        for kind, content in sections
        if kind == "text"
    )
