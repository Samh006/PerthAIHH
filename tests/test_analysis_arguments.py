import subprocess
import sys
import unittest
from pathlib import Path


ANALYSIS_DIR = Path(__file__).resolve().parents[1] / "analysis"


class AnalysisArgumentTests(unittest.TestCase):
    def test_scripts_reject_missing_or_extra_data_paths(self):
        for script in sorted(ANALYSIS_DIR.glob("*.py")):
            for arguments in ([], ["data", "extra"]):
                with self.subTest(script=script.name, arguments=arguments):
                    result = subprocess.run(
                        [sys.executable, "-I", str(script), *arguments],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("usage:", result.stderr.lower())


if __name__ == "__main__":
    unittest.main()
