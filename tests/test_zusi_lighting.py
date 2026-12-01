import math
import unittest

from zusi_lighting import (
    calculate_lighting,
    workbench_diffuse_color,
    workbench_direction,
)


class CalculateLightingTests(unittest.TestCase):
    def test_d3d_ray_direction_inverts_workbench_axis_conversion(self):
        samples = (
            ((1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)),
            ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
            ((0.0, 0.0, 1.0), (0.0, -1.0, 0.0)),
        )
        for ray_direction, expected_api_direction in samples:
            with self.subTest(ray_direction=ray_direction):
                direction = workbench_direction(ray_direction)
                self.assertEqual(direction, expected_api_direction)
                shader_direction = (direction[0], -direction[2], direction[1])
                self.assertEqual(
                    shader_direction,
                    tuple(-component for component in ray_direction),
                )

    def test_rotated_coordinate_system_rotates_workbench_light_ccw(self):
        direction = calculate_lighting(0.5, 0.25).direction
        api_direction = workbench_direction(direction, rotate_z=True)
        shader_direction = (
            api_direction[0],
            -api_direction[2],
            api_direction[1],
        )
        original_shader_direction = tuple(-component for component in direction)
        self.assertEqual(
            shader_direction,
            (
                -original_shader_direction[1],
                original_shader_direction[0],
                original_shader_direction[2],
            ),
        )
        self.assertAlmostEqual(shader_direction[1], 0.0, places=12)

    def test_workbench_diffuse_compensates_zero_wrap_reciprocal(self):
        source = (0.45098, 0.423529, 0.341176)
        compensated = workbench_diffuse_color(source)
        for actual, expected in zip(compensated, source):
            self.assertAlmostEqual(actual * 0.93443363904953, expected)

    def test_ambient_tracks_diffuse_and_varies_with_season(self):
        morning_spring = calculate_lighting(0.25, 0.25)
        morning_autumn = calculate_lighting(0.25, 0.75)
        self.assertEqual(morning_spring.ambient_color, morning_spring.diffuse_color)
        self.assertEqual(morning_autumn.ambient_color, morning_autumn.diffuse_color)
        self.assertNotEqual(morning_spring.ambient_color, morning_autumn.ambient_color)
        self.assertEqual(
            calculate_lighting(0.0, 0.25).ambient_color,
            calculate_lighting(1.0, 0.25).ambient_color,
        )

    def test_approximates_high_resolution_trace_points(self):
        samples = (
            (
                0.00,
                0.25,
                (0.0, 1.0, 0.0),
                (0.0784314, 0.0784314, 0.0784314),
            ),
            (
                0.25,
                0.25,
                (-0.997982, 0.0, -0.0635001),
                (0.4509804, 0.4156863, 0.3019608),
            ),
            (
                0.50,
                0.25,
                (0.0, -0.7259651, -0.6877315),
                (0.45098, 0.45098, 0.45098),
            ),
            (
                0.50,
                0.50,
                (0.0, -0.4587537, -0.8885635),
                (0.4509804, 0.4509804, 0.4509804),
            ),
            (
                0.50,
                0.75,
                (0.0, -0.812815, -0.580963),
                (0.4509804, 0.4509804, 0.4509804),
            ),
        )
        for hour, season, direction, color in samples:
            with self.subTest(hour=hour, season=season):
                result = calculate_lighting(hour, season)
                for actual, expected in zip(result.direction, direction):
                    self.assertAlmostEqual(actual, expected, delta=0.02)
                for actual, expected in zip(result.diffuse_color, color):
                    self.assertAlmostEqual(actual, expected, delta=0.05)

    def test_midnight_and_year_boundaries_are_periodic(self):
        start = calculate_lighting(0.0, 0.25)
        next_day = calculate_lighting(1.0, 0.25)
        year_start = calculate_lighting(0.5, 0.0)
        year_end = calculate_lighting(0.5, 1.0)
        self.assertEqual(start, next_day)
        self.assertEqual(year_start, year_end)

    def test_intermediate_values_are_finite_and_direction_is_unit_length(self):
        result = calculate_lighting(0.37, 0.63)
        self.assertAlmostEqual(
            math.sqrt(sum(value * value for value in result.direction)),
            1.0,
            places=12,
        )
        self.assertTrue(all(math.isfinite(value) for value in result.direction))
        self.assertTrue(
            all(math.isfinite(value) and value >= 0.0 for value in result.diffuse_color)
        )

    def test_values_near_samples_remain_finite(self):
        result = calculate_lighting(0.2500000000001, 0.25)
        self.assertTrue(all(math.isfinite(value) for value in result.direction))
        self.assertTrue(all(math.isfinite(value) for value in result.diffuse_color))

    def test_rejects_values_outside_the_slider_range(self):
        for hour, season in ((-0.1, 0.5), (1.1, 0.5), (0.5, float("nan"))):
            with self.subTest(hour=hour, season=season):
                with self.assertRaises(ValueError):
                    calculate_lighting(hour, season)


if __name__ == "__main__":
    unittest.main()
