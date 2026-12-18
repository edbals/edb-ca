"""Measurements of the desk and the two camera moves. Metres, Z up, desk top at z=0.

These were solved numerically against the frames of the first desk video, so the
composition, camera move and timing carry over.
"""
from math import radians

FPS = 30
FRAMES = 75
# The camera rests until MOVE_START, arrives at MOVE_END, then holds on the screen.
MOVE_START = 9
MOVE_END = 70

SCREEN_W = 0.60
SCREEN_H = SCREEN_W * 9 / 16
BEZEL = 0.0086
CHIN = 0.017
SCREEN_Z = 0.3863
# Both monitors meet at x=0 and toe in towards the viewer.
LEFT_YAW = 0.2699
RIGHT_YAW = 0.1205

STAND_Y = 0.0214
STAND_RADIUS = 0.149
DESK_BACK = 0.94

KEYBOARD = {'x': -0.059, 'y': -0.385, 'width': 0.49, 'depth': 0.16, 'yaw': radians(2.1)}
MOUSEPAD = {'x': 0.262, 'y': -0.378, 'width': 0.16, 'depth': 0.145}

# f is the focal length in pixels of the output video; look is how far along the
# first view ray the camera's aim point starts; ease bends the shared timing.
CUTS = {
    'desk': {
        'size': (1280, 720),
        'position': (0.6572, -1.3571, 0.6066),
        'yaw': -0.4717, 'pitch': -0.1923, 'roll': 0.0046,
        'f': 1149.0, 'look': 1.5252, 'ease': 1.0,
        'left_screen': 'left-desk.png',
    },
    'desk-portrait': {
        'size': (600, 1298),
        'position': (0.0126, -2.6346, 1.1395),
        'yaw': -0.0464, 'pitch': -0.3171, 'roll': 0.0202,
        'f': 1526.2, 'look': 3.5631, 'ease': 0.68,
        'left_screen': 'left-desk-portrait.png',
    },
}

# Background lights as (x, y, diameter, colour) in the first frame's pixels.
BOKEH = {
    'desk': [
        (207, 88, 30, 'cool'), (574, 69, 27, 'cool'), (579, 143, 32, 'cool'), (684, 28, 25, 'green'),
        (1116, 10, 34, 'cool'), (1164, 63, 40, 'green'), (1221, 87, 33, 'cool'), (96, 215, 14, 'warm'),
    ],
    'desk-portrait': [
        (24, 136, 27, 'cool'), (57, 70, 17, 'cool'), (73, 89, 15, 'green'), (83, 92, 17, 'green'),
        (168, 56, 21, 'cool'), (68, 274, 15, 'green'), (556, 189, 15, 'green'), (430, 234, 16, 'warm'),
        (458, 268, 22, 'cool'), (501, 318, 27, 'green'), (545, 338, 20, 'cool'),
    ],
}

# Soft dots mirrored in the desk top, placed the same way.
DESK_GLINTS = {
    'desk': [
        (237, 495, 'cool'), (407, 557, 'cool'), (573, 476, 'cool'), (571, 516, 'cool'),
        (455, 613, 'warm'), (1095, 578, 'green'), (1149, 576, 'cool'), (1239, 580, 'green'),
        (1243, 610, 'warm'), (1045, 593, 'cool'), (1017, 600, 'warm'), (1141, 650, 'green'),
        (1218, 694, 'cool'), (762, 646, 'cool'),
    ],
    'desk-portrait': [
        (7, 718, 'cool'), (17, 753, 'cool'), (103, 757, 'green'), (84, 825, 'cool'),
        (115, 828, 'cool'), (130, 828, 'green'), (60, 874, 'cool'), (476, 749, 'green'),
        (518, 743, 'cool'), (577, 738, 'green'), (585, 759, 'warm'), (513, 797, 'green'),
        (572, 819, 'cool'), (455, 770, 'cool'),
    ],
}

LIGHT_COLOURS = {'cool': (0.62, 0.8, 1.0), 'green': (0.38, 1.0, 0.6), 'warm': (1.0, 0.68, 0.34)}

# Lens opening in metres: sets how soft the room behind the screens is.
APERTURE = 0.027
