"""Pure-Python solar baseline and calibration for Zusi lighting samples."""

import math
from typing import NamedTuple


class Lighting(NamedTuple):
    direction: tuple
    diffuse_color: tuple
    ambient_color: tuple


# Captured D3D directions are in Z-up coordinates; no axis swap is applied.
_LATITUDE = math.radians(50.0)
_AXIS_TILT = math.radians(23.44)
_NIGHT_COLOR = (0.0784314, 0.0784314, 0.0784314)
_DAY_COLOR = (0.45098, 0.45098, 0.45098)
_WORKBENCH_FAST_RCP_ONE = 0.93443363904953
# Per-channel smoothstep bands fitted to the four hour traces.
_COLOR_ALTITUDE_BANDS = ((-9.8, 1.8), (-10.5, 4.3), (-10.5, 12.7))


def _clamp(value, lower, upper):
    return max(lower, min(upper, value))


def _smoothstep(value):
    value = _clamp(value, 0.0, 1.0)
    return value * value * (3.0 - 2.0 * value)


def _normalise(vector):
    length = math.sqrt(sum(component * component for component in vector))
    if length <= 1e-12:
        return (0.0, 0.0, -1.0)
    return tuple(component / length for component in vector)


def workbench_direction(d3d_ray_direction, rotate_z=False):
    """Map a captured D3D ray vector to Blender 3.6's Workbench light frame."""
    x, y, z = d3d_ray_direction
    if rotate_z:
        return (y, -z, x)
    # Workbench maps its API direction (x, y, z) to shader direction (-x, -z, y).
    return (-x, -z, y)


def workbench_diffuse_color(d3d_diffuse_color):
    """Compensate for this Workbench GLSL at zero light wrap::

        vec4 fast_rcp(vec4 v)
        {
          return intBitsToFloat(0x7eef370b - floatBitsToInt(v));
        }

        vec4 wrapped_lighting(vec4 NL, vec4 w)
        {
          vec4 w_1 = w + 1.0;
          vec4 denom = fast_rcp(w_1 * w_1);
          return clamp((NL + w) * denom, 0.0, 1.0);
        }

    With ``w = 0`` (w is the ``smooth'' value), this scales Lambert diffuse by ``fast_rcp(1)``.
    """
    return tuple(channel / _WORKBENCH_FAST_RCP_ONE for channel in d3d_diffuse_color)


def _solar_altitude(hour, season):
    """Estimate solar elevation for a central-European latitude."""
    phase = season % 1.0
    day_angle = 2.0 * math.pi * (phase - 80.0 / 365.0)
    declination = _AXIS_TILT * math.sin(day_angle)
    hour_angle = 2.0 * math.pi * (hour % 1.0 - 0.5)

    sin_altitude = math.sin(_LATITUDE) * math.sin(declination) + math.cos(
        _LATITUDE
    ) * math.cos(declination) * math.cos(hour_angle)
    return math.asin(_clamp(sin_altitude, -1.0, 1.0))


def _solar_direction(hour, altitude):
    """Match the trace's hour-driven azimuth and clamp the sun below horizon."""
    altitude = max(0.0, altitude)
    hour_angle = 2.0 * math.pi * (hour % 1.0 - 0.5)
    horizontal = math.cos(altitude)
    return _normalise(
        (
            horizontal * math.sin(hour_angle),
            -horizontal * math.cos(hour_angle),
            -math.sin(altitude),
        )
    )


def _diffuse_color(altitude):
    altitude_degrees = math.degrees(altitude)
    return tuple(
        night
        + (day - night) * _smoothstep((altitude_degrees - lower) / (upper - lower))
        for night, day, (lower, upper) in zip(
            _NIGHT_COLOR, _DAY_COLOR, _COLOR_ALTITUDE_BANDS
        )
    )


def calculate_lighting(hour, season):
    """Calculate direction and lighting colors for normalized inputs."""
    if not math.isfinite(hour) or not 0.0 <= hour <= 1.0:
        raise ValueError("hour must be a finite value between 0 and 1")
    if not math.isfinite(season) or not 0.0 <= season <= 1.0:
        raise ValueError("season must be a finite value between 0 and 1")

    altitude = _solar_altitude(hour, season)
    direction = _solar_direction(hour, altitude)
    diffuse_color = _diffuse_color(altitude)
    return Lighting(direction, diffuse_color, diffuse_color)
