"""Local integration regression for incorrect rule / receipt associations."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CHECKOUT = os.environ.get('FRAMEPROOF_KNOLO_CHECKOUT')
EVIDENCE = os.environ.get('FRAMEPROOF_EVIDENCE')


@unittest.skipUnless(CHECKOUT and EVIDENCE, 'set FRAMEPROOF_KNOLO_CHECKOUT and FRAMEPROOF_EVIDENCE for local replay integration')
class ReceiptBindingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.evidence = Path(self.tmp.name) / 'evidence'
        shutil.copytree(EVIDENCE, self.evidence)

    def report(self):
        return subprocess.run([sys.executable, str(ROOT / 'demo_report.py'), CHECKOUT,
                               str(self.evidence), str(ROOT / 'manifest.example.json')],
                              capture_output=True, text=True, timeout=180)

    def read_summary(self):
        return json.loads((self.evidence / 'summary.json').read_text(encoding='utf-8'))

    def write_summary(self, summary):
        (self.evidence / 'summary.json').write_text(json.dumps(summary), encoding='utf-8')

    def test_correct_receipts_replayed_and_bound(self):
        result = self.report()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        rules = data['rule_receipts']
        self.assertEqual(set(rules), {'FP-NAME', 'FP-ORIENT-SIZE', 'FP-RATIO'})
        self.assertEqual(len({entry['rule_object_id'] for entry in rules.values()}), 3)
        self.assertEqual(rules['FP-NAME']['rule_source'], 'rules/names.md')
        self.assertEqual(rules['FP-ORIENT-SIZE']['rule_source'], 'rules/orientation.md')
        self.assertEqual(rules['FP-RATIO']['rule_source'], 'rules/ratio.md')
        self.assertEqual(sum(check['decision'] == 'FAIL' for item in data['preflight']['deliverables']
                             for check in item['checks'].values()), 4)

    def test_swapped_valid_receipts_and_summary_rejected(self):
        # Both swapped bundles are individually valid for the same pack.
        a, b = 'FP-NAME', 'FP-RATIO'
        summary = self.read_summary()
        summary['queries'][a], summary['queries'][b] = summary['queries'][b], summary['queries'][a]
        self.write_summary(summary)
        ap, bp = self.evidence / f'{a}.receipt.json', self.evidence / f'{b}.receipt.json'
        ab, bb = ap.read_bytes(), bp.read_bytes()
        ap.write_bytes(bb)
        bp.write_bytes(ab)
        result = self.report()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unexpected rule query: FP-NAME', result.stderr)
        self.assertEqual(result.stdout, '')

    def test_summary_query_cannot_relabel_rule(self):
        summary = self.read_summary()
        summary['queries']['FP-NAME']['query'] = summary['queries']['FP-RATIO']['query']
        self.write_summary(summary)
        result = self.report()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unexpected rule query: FP-NAME', result.stderr)
        self.assertEqual(result.stdout, '')

    def test_correct_label_but_wrong_returned_chunk_rejected(self):
        summary = self.read_summary()
        name, ratio = summary['queries']['FP-NAME'], summary['queries']['FP-RATIO']
        # A text label is not sufficient. Re-use the valid ratio replay, but
        # label it as a filename query; the actual retrieved object differs.
        name['receipt_id'] = ratio['receipt_id']
        self.write_summary(summary)
        bundle = json.loads((self.evidence / 'FP-RATIO.receipt.json').read_text(encoding='utf-8'))
        bundle['receipt']['query'] = name['query']
        (self.evidence / 'FP-NAME.receipt.json').write_text(json.dumps(bundle), encoding='utf-8')
        result = self.report()
        self.assertNotEqual(result.returncode, 0)
        # The real pinned Knolo verifier rejects changing the query string.
        # This is distinct from the intact-bundle label swap above, which it
        # accepts in isolation but our application must refuse to associate.
        self.assertIn('Knolo receipt verify exited 1', result.stderr)
        self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
