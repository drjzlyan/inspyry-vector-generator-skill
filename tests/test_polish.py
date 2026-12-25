import contextlib
import io
import sys
import tempfile
import unittest
import xml.dom.minidom
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import polish as p  # noqa: E402

ART = '<path d="M400 400l200 0 0 200-200 0z" fill="#ff0000"/>'
SPECK = '<path d="M20 20l4 0 0 4z" fill="#000000"/>'
EYE = '<path d="M0 0l4 0 0 4z" fill="#ffffff" transform="translate(450,450)"/>'


def svg(*shapes, view="0 0 1000 1000"):
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s" width="1000" height="1000">%s</svg>' % (
        view,
        "".join(shapes),
    )


class PolishTest(unittest.TestCase):
    def test_removes_a_stray_but_keeps_details_of_the_artwork(self):
        out, changes = p.polish(svg(ART, SPECK, EYE))
        self.assertNotIn(SPECK, out)
        self.assertIn(EYE, out)
        self.assertEqual(changes, ["stray shapes removed: 1"])

    def test_leaves_a_clean_picture_unchanged(self):
        self.assertEqual(p.polish(svg(ART, EYE)), (svg(ART, EYE), []))

    def test_crops_to_the_artwork_with_a_margin(self):
        out, _ = p.polish(svg(ART), crop=True)
        self.assertIn('viewBox="392 392 216 216" width="216" height="216"', out)

    def test_does_not_crop_a_solid_background(self):
        ground = '<path d="M0 0l1000 0 0 1000-1000 0z" fill="#eeeeee"/>'
        self.assertEqual(p.polish(svg(ground, ART), crop=True)[1], [])

    def test_does_not_move_anything_inside_a_transformed_group(self):
        flipped = svg('<g transform="translate(1000,0) scale(-1,1)">', ART, SPECK, "</g>")
        self.assertEqual(p.polish(flipped, crop=True), (flipped, []))

    def test_recolours_one_exact_colour(self):
        out, changes = p.polish(svg(ART, EYE), recolour={"#FF0000": "#0f766e"})
        self.assertIn('fill="#0f766e"', out)
        self.assertIn('fill="#ffffff"', out)
        self.assertEqual(changes, ["#FF0000 changed to #0f766e: 1"])

    def test_adds_an_escaped_title_and_stays_valid(self):
        out, _ = p.polish(svg(ART), title="Salt & <pepper>")
        document = xml.dom.minidom.parseString(out)
        self.assertEqual(document.getElementsByTagName("title")[0].firstChild.data, "Salt & <pepper>")

    def test_measures_relative_and_absolute_paths(self):
        self.assertEqual(p.path_box("M1 1m1 1l1-1.5zm2 2c0 0 1 1 2 2"), (1, 0.5, 6, 6))
        self.assertIsNone(p.path_box("M0 0A5 5 0 0 1 9 9"))

    def test_keeps_the_original_file(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "a.svg"
            source.write_text(svg(ART), encoding="utf-8")
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                p.main([str(source), str(source)])
            self.assertEqual(source.read_text(encoding="utf-8"), svg(ART))


if __name__ == "__main__":
    unittest.main()
