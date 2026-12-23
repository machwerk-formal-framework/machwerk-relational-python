import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(kind, filename):
    return subprocess.run([sys.executable, "-m", "machwerk_relational", kind,
                           str(ROOT/"examples"/filename)], cwd=ROOT, text=True,
                          capture_output=True, check=True)


class CLITests(unittest.TestCase):
    def test_trd(self):
        result = json.loads(run_cli("trd","network.json").stdout)
        self.assertFalse(result["consistent"])
        self.assertEqual(result["cycle_rank"],1)
        self.assertTrue(result["cycle_checks"][0]["product"] in ("12/11","11/12"))

    def test_observe(self):
        result = json.loads(run_cli("observe","observation.json").stdout)
        self.assertEqual(result["type_1"],["3D0"])
        self.assertEqual(result["type_2"],["3D0"])
        self.assertEqual(result["type_P"],["2D"])
        self.assertEqual(result["m2"],["ref"])

    def test_design(self):
        result = json.loads(run_cli("design","design.json").stdout)
        self.assertEqual(result["designs"],[["Y1_sign"]])

    def test_compare(self):
        result = json.loads(run_cli("compare","compare.json").stdout)
        self.assertEqual(result["compatible"],["coherent"])
        self.assertEqual(result["incompatible"],["stochastic"])
        self.assertEqual(result["indeterminate"],["single_gate_only"])

    def test_bad_path(self):
        result = subprocess.run([sys.executable,"-m","machwerk_relational","trd",
                                 str(ROOT/"nonexistent.json")],cwd=ROOT,text=True,
                                capture_output=True)
        self.assertEqual(result.returncode,2)
        self.assertIn("error:",result.stderr)


if __name__=="__main__":
    unittest.main()
