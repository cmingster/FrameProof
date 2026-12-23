"""Refuse contradictory manifest policy before preflight or evidence retrieval."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from frameproof import load_manifest

ROOT = Path(__file__).resolve().parents[1]


def ambiguous_policy():
    manifest = json.loads((ROOT / 'manifest.example.json').read_text(encoding='utf-8'))
    manifest['deliverables'] = manifest['deliverables'][:1]
    return json.dumps(manifest).replace('"min_width": 1500',
                                        '"min_width": 2000, "min_width": 1500')


class ManifestTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / 'manifest.json'

    def test_conflicting_policy_rejected_by_checker(self):
        self.path.write_text(ambiguous_policy(), encoding='utf-8')
        result = subprocess.run([sys.executable, str(ROOT / 'frameproof.py'), str(self.path)],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2, result)
        self.assertEqual(result.stdout, '')
        self.assertIn('duplicate JSON member', result.stderr)

    def test_conflicting_policy_rejected_before_demo_retrieval(self):
        self.path.write_text(ambiguous_policy(), encoding='utf-8')
        # Nonexistent checkout/evidence: the input must fail before reading these.
        result = subprocess.run([sys.executable, str(ROOT / 'demo_report.py'),
                                 str(self.root / 'missing-checkout'),
                                 str(self.root / 'missing-evidence'), str(self.path)],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2, result)
        self.assertEqual(result.stdout, '')
        self.assertIn('duplicate JSON member', result.stderr)

    def test_nested_duplicate_including_escaped_key(self):
        self.path.write_text(r'{"deliverables":[{"width":1500,"\u0077idth":10}]}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'duplicate JSON member'):
            load_manifest(self.path)

    def test_non_json_constants(self):
        for constant in ('NaN', 'Infinity', '-Infinity'):
            with self.subTest(constant=constant):
                self.path.write_text('{"metadata":' + constant + '}', encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'non-JSON numeric constant'):
                    load_manifest(self.path)

    def test_valid_json_manifest_unchanged(self):
        ordinary = ROOT / 'manifest.example.json'
        self.assertEqual(load_manifest(ordinary), json.loads(ordinary.read_text(encoding='utf-8')))
