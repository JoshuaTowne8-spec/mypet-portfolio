import unittest

import mypet_camera_bridge as camera


class CameraGeometryTests(unittest.TestCase):
    def test_box_centre_is_normalized_with_positive_y_up(self):
        self.assertEqual(camera.normalized_box_target((0, 0, 100, 100), 200, 200), (-.5, .5))
        self.assertEqual(camera.normalized_box_target((50, 50, 150, 150), 200, 200), (0.0, 0.0))

    def test_area_ratio_supports_near_hand_threshold(self):
        self.assertAlmostEqual(camera.box_area_ratio((0, 0, 128, 96), 640, 480), .04)

    def test_largest_hand_box_is_selected(self):
        small = (0, 0, 40, 40)
        large = (20, 20, 160, 140)
        self.assertEqual(camera.choose_largest_box([small, large], 640, 480), large)

    def test_camera_target_smoothing_reduces_jitter(self):
        self.assertEqual(camera.smooth_target(None, (.4, -.2), .35), (.4, -.2))
        x, y = camera.smooth_target((0.0, 0.0), (1.0, -1.0), .25)
        self.assertAlmostEqual(x, .25)
        self.assertAlmostEqual(y, -.25)

    def test_target_orientation_can_mirror_camera_x(self):
        self.assertEqual(camera.orient_target((.4, -.2), True), (-.4, -.2))
        self.assertEqual(camera.orient_target((.4, -.2), False), (.4, -.2))


if __name__ == "__main__":
    unittest.main()
