
import json

from visuals.router import (
    split_response,
    plain_response,
    normalise_elements
)


def test_nested_arrays():

    spec = {
        "type": "dynamic",
        "title": "Parser test",
        "elements": [
            {
                "kind": "polyline",
                "points": [
                    [100, 200],
                    [150, 300]
                ]
            },
            {
                "kind": "text",
                "x": 500,
                "y": 300,
                "text": "Test label"
            }
        ]
    }

    response = (
        "Explanation before.\n"
        + "[[VISUAL:"
        + json.dumps(spec)
        + "]]\n"
        + "Explanation after."
    )

    sections = split_response(response)

    assert len(sections) == 3

    assert sections[0][0] == "text"
    assert sections[1][0] == "visual"
    assert sections[2][0] == "text"

    assert json.loads(
        sections[1][1]
    ) == spec


def test_plain_response():

    response = (
        'Before.\n'
        '[[VISUAL:{"type":"beam_bending"}]]'
        '\nAfter.'
    )

    assert plain_response(response) == (
        "Before.\n\nAfter."
    )


def test_normal_conversation():

    response = "Hello, Piyush!"

    assert split_response(response) == [
        ("text", response)
    ]


def test_multiple_diagrams():

    response = (
        'First diagram.\n'
        '[[VISUAL:{"type":"beam_bending"}]]\n'
        'Second diagram.\n'
        '[[VISUAL:{"type":"beam_bending"}]]\n'
        'Final explanation.'
    )

    sections = split_response(response)

    visuals = [
        content
        for kind, content in sections
        if kind == "visual"
    ]

    assert len(visuals) == 2


def test_malformed_instruction():

    response = (
        'Before.\n'
        '[[VISUAL:{"type":invalid}]]\n'
        'After.'
    )

    sections = split_response(response)

    assert sections[0] == (
        "text", "Before."
    )

    assert sections[-1] == (
        "text", "After."
    )


def test_rectangle_normalisation():

    data = {
        "elements": [
            {
                "kind": "rect",
                "x1": 100,
                "y1": 100,
                "x2": 300,
                "y2": 200
            }
        ]
    }

    element = normalise_elements(
        data
    )["elements"][0]

    assert element["x"] == 100
    assert element["y"] == 100
    assert element["w"] == 200
    assert element["h"] == 100


def test_zero_area_rectangle():

    data = {
        "elements": [
            {
                "kind": "rect",
                "x1": 100,
                "y1": 200,
                "x2": 300,
                "y2": 200
            }
        ]
    }

    element = normalise_elements(
        data
    )["elements"][0]

    assert element["kind"] == "line"
