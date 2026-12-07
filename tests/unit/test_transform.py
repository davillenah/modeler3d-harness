"""One rigid transform for every backend: yaw along the rows, tilt about them, the face toward the facing."""
import math
import unittest

from modeler3d.shared.transform import axes, faces_across_the_rows, matrix_rows


def place(yaw=0.0, tilt=0.0, facing=0.0, x=1.0, y=2.0, z=3.0):
    return {"x_m": x, "y_m": y, "z_m": z, "yaw_deg": yaw, "tilt_deg": tilt, "facing_deg": facing}


class TransformTest(unittest.TestCase):
    def assertVector(self, found, expected):
        for a, b in zip(found, expected):
            self.assertAlmostEqual(a, b, places=9)

    def test_without_turn_the_part_keeps_the_world_axes_when_the_rows_run_north(self):
        x_axis, y_axis, z_axis = axes(place())
        self.assertVector(x_axis, (0, 1, 0))
        self.assertVector(z_axis, (0, 0, 1))
        self.assertVector(y_axis, (-1, 0, 0))

    def test_rows_running_east_with_a_tilted_face_looking_north(self):
        x_axis, y_axis, z_axis = axes(place(yaw=90, tilt=25, facing=0))
        self.assertVector(x_axis, (1, 0, 0))
        self.assertVector(z_axis, (0, math.sin(math.radians(25)), math.cos(math.radians(25))))
        self.assertGreater(y_axis[1], 0)  # the width runs north...
        self.assertLess(y_axis[2], 0)  # ...and down: the high edge is the south one

    def test_the_matrix_carries_the_translation_in_the_last_column(self):
        rows = matrix_rows(place(), 1000)
        self.assertEqual([row[3] for row in rows], [1000, 2000, 3000])

    def test_the_axes_are_a_right_handed_frame(self):
        x_axis, y_axis, z_axis = axes(place(yaw=37, tilt=20, facing=127))
        determinant = (x_axis[0] * (y_axis[1] * z_axis[2] - y_axis[2] * z_axis[1])
                       - x_axis[1] * (y_axis[0] * z_axis[2] - y_axis[2] * z_axis[0])
                       + x_axis[2] * (y_axis[0] * z_axis[1] - y_axis[1] * z_axis[0]))
        self.assertAlmostEqual(determinant, 1.0)

    def test_a_face_must_look_at_a_right_angle_to_the_rows(self):
        self.assertTrue(faces_across_the_rows(90, 0))
        self.assertTrue(faces_across_the_rows(90, 180))
        self.assertFalse(faces_across_the_rows(90, 45))


if __name__ == "__main__":
    unittest.main()
