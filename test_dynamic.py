
import json

from visuals.router import generate_visual


def main():

    specification = {

        "type": "dynamic",

        "title": "Three-joint robotic arm",

        "caption": (
            "Conceptual robotic manipulator "
            "showing joints, links and end effector."
        ),

        "elements": [

            # Base
            {
                "kind": "rect",
                "x": 100,
                "y": 490,
                "w": 280,
                "h": 55,
                "fill": "dark",
                "stroke": "muted",
                "rounded": True
            },

            # First link
            {
                "kind": "line",
                "x1": 240,
                "y1": 490,
                "x2": 380,
                "y2": 170,
                "stroke": "cyan",
                "width": 12
            },

            # Second link
            {
                "kind": "line",
                "x1": 380,
                "y1": 170,
                "x2": 670,
                "y2": 280,
                "stroke": "cyan",
                "width": 12
            },

            # Third link
            {
                "kind": "line",
                "x1": 670,
                "y1": 280,
                "x2": 830,
                "y2": 160,
                "stroke": "cyan",
                "width": 8
            },

            # Joint 1
            {
                "kind": "circle",
                "x": 240,
                "y": 490,
                "r": 26,
                "fill": "dark",
                "stroke": "yellow",
                "width": 3
            },

            # Joint 2
            {
                "kind": "circle",
                "x": 380,
                "y": 170,
                "r": 25,
                "fill": "dark",
                "stroke": "yellow",
                "width": 3
            },

            # Joint 3
            {
                "kind": "circle",
                "x": 670,
                "y": 280,
                "r": 22,
                "fill": "dark",
                "stroke": "yellow",
                "width": 3
            },

            # Gripper
            {
                "kind": "polyline",
                "points": [
                    [830, 160],
                    [870, 115],
                    [910, 115]
                ],
                "stroke": "white",
                "width": 4
            },

            {
                "kind": "polyline",
                "points": [
                    [830, 160],
                    [880, 185],
                    [915, 160]
                ],
                "stroke": "white",
                "width": 4
            },

            # Labels
            {
                "kind": "text",
                "x": 240,
                "y": 490,
                "text": "J1",
                "size": 11,
                "color": "yellow",
                "bold": True
            },

            {
                "kind": "text",
                "x": 380,
                "y": 170,
                "text": "J2",
                "size": 11,
                "color": "yellow",
                "bold": True
            },

            {
                "kind": "text",
                "x": 670,
                "y": 280,
                "text": "J3",
                "size": 11,
                "color": "yellow",
                "bold": True
            },

            {
                "kind": "text",
                "x": 210,
                "y": 300,
                "text": "Link 1",
                "size": 14,
                "color": "white"
            },

            {
                "kind": "text",
                "x": 540,
                "y": 175,
                "text": "Link 2",
                "size": 14,
                "color": "white"
            },

            {
                "kind": "text",
                "x": 790,
                "y": 300,
                "text": "Link 3",
                "size": 14,
                "color": "white"
            },

            {
                "kind": "text",
                "x": 830,
                "y": 70,
                "text": "End effector",
                "size": 14,
                "color": "green"
            },

            {
                "kind": "arrow",
                "x1": 830,
                "y1": 90,
                "x2": 858,
                "y2": 143,
                "stroke": "green"
            },

            {
                "kind": "text",
                "x": 240,
                "y": 520,
                "text": "Fixed base",
                "size": 12,
                "color": "muted"
            }
        ]
    }

    visual = generate_visual(
        json.dumps(specification)
    )

    print("[OK] Dynamic engine operational")

    print("[TITLE]", visual["title"])

    print("[PATH]", visual["path"])


if __name__ == "__main__":

    main()
