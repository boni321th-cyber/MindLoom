import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class OptionalLibraryManifestPolicyTests(unittest.TestCase):
    EXPECTED_GROUPS = {
        "science-core.txt", "chemistry.txt", "biology.txt",
        "data-analytics.txt", "language-nlp.txt", "documents-ocr.txt",
        "visualization.txt", "visualization-light.txt", "visualization-heavy.txt", "audio-worker.txt", "astronomy.txt",
        "music.txt", "embedding-worker.txt", "engineering.txt", "geospatial.txt", "computer-vision.txt", "accessible-content.txt",
        "learning-science.txt", "multimodal-models.txt", "animation-rendering.txt",
        "notebook-sandbox.txt", "readability-accessibility.txt",
    }

    def test_all_optional_groups_exist_and_are_nonempty(self):
        directory = ROOT / "requirements-optional"
        self.assertTrue(directory.is_dir())
        actual = {path.name for path in directory.glob("*.txt")}
        self.assertEqual(actual, self.EXPECTED_GROUPS)
        for name in self.EXPECTED_GROUPS:
            with self.subTest(manifest=name):
                lines = [
                    line.strip() for line in (directory / name).read_text(encoding="utf-8").splitlines()
                    if line.strip() and not line.lstrip().startswith("#")
                ]
                self.assertTrue(lines)

    def test_render_base_requirements_do_not_pull_optional_science_stacks(self):
        base = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
        for package in (
            "sympy", "numpy", "scipy", "rdkit", "cantera", "spacy",
            "scikit-learn", "faster-whisper", "sentence-transformers", "pybkt", "transformers", "manim", "jupyterlab",
        ):
            with self.subTest(package=package):
                self.assertNotIn(package, base)

    def test_render_blueprint_does_not_install_every_optional_group(self):
        blueprint = (ROOT / "render.yaml").read_text(encoding="utf-8")
        self.assertIn("pip install -r requirements.txt", blueprint)
        self.assertNotIn("requirements-optional", blueprint)


if __name__ == "__main__":
    unittest.main()
