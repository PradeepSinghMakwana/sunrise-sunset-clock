import tempfile
import unittest
from pathlib import Path

from PIL import Image

from scripts.compare_widget_pixels import compare


class ExactPixelComparisonTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.reference = self.root / "reference.png"
        self.actual = self.root / "actual.png"
        self.diff = self.root / "diff.png"
        Image.new("RGBA", (4, 3), (10, 20, 30, 255)).save(self.reference)

    def tearDown(self):
        self.temp.cleanup()

    def test_identical_frames_pass_with_zero_mismatches(self):
        Image.new("RGBA", (4, 3), (10, 20, 30, 255)).save(self.actual)
        result = compare(self.reference, self.actual, self.diff)
        self.assertTrue(result["passed"])
        self.assertEqual(0, result["differing_pixels"])
        self.assertEqual(12, result["total_pixels"])

    def test_single_channel_change_in_one_pixel_fails(self):
        image = Image.new("RGBA", (4, 3), (10, 20, 30, 255))
        image.putpixel((2, 1), (10, 20, 31, 255))
        image.save(self.actual)
        result = compare(self.reference, self.actual, self.diff)
        self.assertFalse(result["passed"])
        self.assertEqual(1, result["differing_pixels"])
        self.assertEqual(1, result["max_channel_error"])
        self.assertTrue(self.diff.is_file())

    def test_dimension_mismatch_fails_without_resizing(self):
        Image.new("RGBA", (5, 3), (10, 20, 30, 255)).save(self.actual)
        result = compare(self.reference, self.actual, self.diff)
        self.assertFalse(result["passed"])
        self.assertEqual("dimension_mismatch", result["reason"])


if __name__ == "__main__":
    unittest.main()
