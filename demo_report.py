"""Join manifest decisions to independently replayed Knolo rule receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import os
from frameproof import load_manifest, validate
from verify_pack import QUERIES

RULE_SOURCES = {
    'FP-NAME': 'rules/names.md',
    'FP-ORIENT-SIZE': 'rules/orientation.md',
    'FP-RATIO': 'rules/ratio.md',
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkout', type=Path)
    p.add_argument('evidence', type=Path)
    p.add_argument('manifest', type=Path)
    args = p.parse_args()
    cli = args.checkout.resolve() / 'packages/cli/bin/knolo.mjs'
    evidence = args.evidence.resolve()
    image = evidence / 'pack/files.v5'
    try:
        result = validate(load_manifest(args.manifest))
    except (ValueError, OSError) as exc:
        print(f'invalid manifest: {exc}', file=sys.stderr)
        return 2
    summary = json.loads((evidence / 'summary.json').read_text(encoding='utf-8'))
    image_digest = hashlib.sha256(image.read_bytes()).hexdigest()
    if image_digest != summary['sha256']:
        raise ValueError('image digest does not match the recorded pin')
    bindings = {}
    with tempfile.TemporaryDirectory(prefix='frameproof-report-') as home:
        env = {'PATH': os.environ['PATH'], 'HOME': home, 'LANG': 'C.UTF-8'}

        def knolo(*argv):
            run = subprocess.run(['node', str(cli), *map(str, argv)], capture_output=True,
                                 text=True, env=env, cwd=home, timeout=60)
            if run.returncode:
                raise ValueError(f'Knolo {argv[0]} {argv[1]} exited {run.returncode}')
            return json.loads(run.stdout)

        for rule, phrase in QUERIES.items():
            bundle = evidence / f'{rule}.receipt.json'
            record = knolo('receipt', 'verify', bundle, '--pack', image)
            receipt = json.loads(bundle.read_text(encoding='utf-8'))['receipt']
            query = summary['queries'][rule]
            if (not record['ok'] or record['integrity'] != 'record-and-replay' or record['decision'] != 'allow'
                    or record['receiptId'] != query['receipt_id'] or record['stateRoot'] != query['stateRoot']
                    or record['byteSha256'] != image_digest):
                raise ValueError(f'unexpected receipt or pin: {rule}')
            # A valid receipt is not necessarily a receipt for THIS rule. The
            # expected rule and query come from the code, not the saved summary.
            if query['query'] != phrase or receipt['query'] != phrase:
                raise ValueError(f'unexpected rule query: {rule}')
            direct = knolo('v5', 'query', image, f'FROM chunk SEARCH "{phrase}" LIMIT 8', '--json')
            hits = direct['hits']
            if (direct['stateRoot'] != record['stateRoot'] or len(hits) != 1
                    or not hits[0]['snippet'].startswith(f'source: {RULE_SOURCES[rule]} ')
                    or f'# {rule} — ' not in hits[0]['snippet']):
                raise ValueError(f'expected unique rule chunk not found: {rule}')
            object_id = hits[0]['objectId']
            if (receipt['hitCount'] != 1
                    or [hit['objectId'] for hit in receipt['returned']] != [object_id]
                    or receipt['authorization']['allowedHits'] != [{'objectId': object_id, 'kind': 'chunk'}]):
                raise ValueError(f'receipt did not return expected rule chunk: {rule}')
            # Recompute citation instead of trusting previously stored citation output.
            citation = knolo('receipt', 'cite', bundle, '--pack', image)
            bindings[rule] = {'receipt': bundle.name, 'receiptId': record['receiptId'],
                              'rule_source': RULE_SOURCES[rule], 'rule_object_id': object_id,
                              'citation': citation}
    for item in result['deliverables']:
        item['checks'] = {rule: {'decision': decision, 'rule_receipt': bindings[rule]['receipt']} for rule, decision in item['checks'].items()}
    print(json.dumps({'preflight': result, 'rule_receipts': bindings, 'limitation': 'The receipt verifies retrieval of rule text, not image metadata or correctness of the Python decision.'}, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    sys.exit(main())
