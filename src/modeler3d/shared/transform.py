"""The rigid transform of a placement, shared by every backend so that all of them turn a part the same way.

World axes: x east, y north, z up. The local x axis of a part lies along the bearing ``yaw_deg`` (clockwise from
north); the part is then tilted ``tilt_deg`` about that axis so that its local z axis (its face) leans toward the
bearing ``facing_deg``. A pitched part (a member, a cable) has its local x axis rising ``pitch_deg`` above the
horizontal instead.
"""
import math

RIGHT_ANGLE_TOLERANCE = 0.01  # cosine of the angle between the rows and the direction the face looks at


def _horizontal(bearing_deg):
    angle = math.radians(bearing_deg)
    return (math.sin(angle), math.cos(angle))


def faces_across_the_rows(yaw_deg, facing_deg):
    """A tilted face looks at a right angle to the axis it is tilted about."""
    return abs(math.cos(math.radians(facing_deg - yaw_deg))) <= RIGHT_ANGLE_TOLERANCE


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def axes(placement):
    """The images of the local x, y and z axes in the world, as unit vectors."""
    east, north = _horizontal(placement["yaw_deg"])
    pitch = math.radians(placement.get("pitch_deg", 0.0))
    x_axis = (east * math.cos(pitch), north * math.cos(pitch), math.sin(pitch))
    if placement["tilt_deg"] == 0:
        z_axis = (-east * math.sin(pitch), -north * math.sin(pitch), math.cos(pitch))
    else:
        lean_east, lean_north = _horizontal(placement["facing_deg"])
        tilt = math.radians(placement["tilt_deg"])
        z_axis = (lean_east * math.sin(tilt), lean_north * math.sin(tilt), math.cos(tilt))
    return x_axis, _cross(z_axis, x_axis), z_axis


def matrix_rows(placement, scale=1.0):
    """Three rows of four numbers, the translation last: ``scale`` converts metres to the unit of the backend."""
    x_axis, y_axis, z_axis = axes(placement)
    centre = (placement["x_m"], placement["y_m"], placement["z_m"])
    return [[x_axis[i], y_axis[i], z_axis[i], centre[i] * scale] for i in range(3)]
