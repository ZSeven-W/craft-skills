"""Exercise the still-image alpha gate with generated assets."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, features


VALIDATOR = Path(__file__).resolve().parents[1] / "scripts" / "validate_alpha.py"


class ValidateAlphaTests(unittest.TestCase):
    def check_asset(self, image_format, animated):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / f"asset.{image_format.lower()}"
            isolated = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
            isolated.putpixel((3, 3), (255, 128, 0, 255))
            opaque = Image.new("RGBA", (8, 8), (0, 64, 128, 255))
            options = {"save_all": True, "append_images": [opaque],
                       "duration": 100, "loop": 0} if animated else {}
            isolated.save(path, format=image_format, **options)
            original = path.read_bytes()
            result = subprocess.run(
                [sys.executable, str(VALIDATOR), "--require-transparent-corners", "--json", str(path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(path.read_bytes(), original)
            record, = json.loads(result.stdout)
            if animated:
                self.assertEqual(result.returncode, 1)
                self.assertEqual(record["verdict"], "fail")
                self.assertIn("animated-image-not-supported", record["failures"])
            else:
                self.assertEqual(result.returncode, 0)
                self.assertEqual(record["verdict"], "pass")
                self.assertEqual(record["corner_alpha"], [0, 0, 0, 0])

    def test_still_png(self):
        self.check_asset("PNG", animated=False)

    def test_animated_png(self):
        self.check_asset("PNG", animated=True)

    @unittest.skipUnless(features.check("webp"), "Pillow was built without WebP")
    def test_still_webp(self):
        self.check_asset("WEBP", animated=False)

    @unittest.skipUnless(features.check("webp"), "Pillow was built without WebP")
    def test_animated_webp(self):
        self.check_asset("WEBP", animated=True)


if __name__ == "__main__":
    unittest.main()
