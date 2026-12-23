"""Offline preflight for photo delivery manifests. No image decoding or network."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import sys
import unicodedata


def load_manifest(path):
    """Refuse ambiguous or nonstandard JSON before making a QA decision."""
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'duplicate JSON member: {key!r}')
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError(f'non-JSON numeric constant: {value}')

    return json.loads(Path(path).read_text(encoding='utf-8'),
                      object_pairs_hook=unique_keys,
                      parse_constant=reject_constant)


def positive_int(value):
    return type(value) is int and value > 0


def normalized_name(value):
    return unicodedata.normalize('NFC', unicodedata.normalize('NFC', value).casefold())


def dimensions(item):
    w, h, orientation = (item.get(k) for k in ('width', 'height', 'orientation'))
    if not positive_int(w) or not positive_int(h) or type(orientation) is not int or not 1 <= orientation <= 8:
        return None
    return (h, w) if orientation >= 5 else (w, h)


def validate(manifest):
    if not isinstance(manifest, dict) or not isinstance(manifest.get('deliverables'), list) or not manifest['deliverables']:
        raise ValueError('deliverables must be a nonempty array')
    if not isinstance(manifest.get('profile'), dict):
        raise ValueError('profile must be an object')
    profile = manifest['profile']
    rw, rh, mw, mh, tolerance = [profile.get(k) for k in ('ratio_width', 'ratio_height', 'min_width', 'min_height', 'tolerance_ppm')]
    if not all(map(positive_int, (rw, rh, mw, mh))) or type(tolerance) is not int or not 0 <= tolerance <= 100000:
        raise ValueError('invalid profile: positive ratio/minimum and tolerance_ppm 0..100000 required')
    entries = manifest['deliverables']
    if not all(isinstance(item, dict) for item in entries):
        raise ValueError('deliverables must contain objects')
    names = [item.get('filename') for item in entries]
    valid_names = [isinstance(name, str) and bool(name.strip()) and name not in ('.', '..') and not any(c in name for c in ('/', '\\', '\x00')) for name in names]
    counts = Counter(normalized_name(name) for name, valid in zip(names, valid_names) if valid)
    results = []
    for i, item in enumerate(entries):
        name = names[i]
        if not valid_names[i]:
            name_decision = 'INVALID'
        else:
            name_decision = 'FAIL' if counts[normalized_name(name)] > 1 else 'PASS'
        displayed = dimensions(item)
        if displayed is None:
            size_decision = ratio_decision = 'INVALID'
            error_ppm = None
        else:
            w, h = displayed
            size_decision = 'PASS' if w >= mw and h >= mh else 'FAIL'
            # Exact relative aspect error; comparison avoids floating point boundaries.
            error = Fraction(abs(w * rh - h * rw) * 1000000, h * rw)
            ratio_decision = 'PASS' if error <= tolerance else 'FAIL'
            error_ppm = {'numerator': error.numerator, 'denominator': error.denominator}
        results.append({'index': i, 'filename': name, 'display_dimensions': displayed,
                        'ratio_error_ppm': error_ppm,
                        'checks': {'FP-NAME': name_decision, 'FP-ORIENT-SIZE': size_decision, 'FP-RATIO': ratio_decision}})
    return {'ready': all(all(status == 'PASS' for status in item['checks'].values()) for item in results), 'deliverables': results}


def main(argv):
    if len(argv) != 2:
        print('usage: python frameproof.py manifest.json', file=sys.stderr)
        return 2
    try:
        result = validate(load_manifest(argv[1]))
    except (ValueError, OSError) as exc:
        print(f'invalid manifest: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result['ready'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
