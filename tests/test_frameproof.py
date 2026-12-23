import unittest
from frameproof import validate, dimensions

PROFILE = dict(ratio_width=3, ratio_height=2, min_width=1500, min_height=1000, tolerance_ppm=2000)


def asset(filename='a.jpg', width=1500, height=1000, orientation=1):
    return dict(filename=filename, width=width, height=height, orientation=orientation)


def run(*entries, **profile):
    return validate(dict(profile=PROFILE | profile, deliverables=list(entries)))


class Tests(unittest.TestCase):
    def test_exact_ratio_and_minimum(self):
        self.assertTrue(run(asset())['ready'])

    def test_orientation(self):
        for orientation in range(1, 9):
            with self.subTest(orientation=orientation):
                self.assertEqual(dimensions(asset(width=1000, height=1500, orientation=orientation)), (1000, 1500) if orientation < 5 else (1500, 1000))
        self.assertTrue(run(asset(width=1000, height=1500, orientation=6))['ready'])
        self.assertFalse(run(asset(width=1000, height=1500))['ready'])

    def test_minimum_distinct_from_ratio(self):
        checks = run(asset(width=1200, height=800))['deliverables'][0]['checks']
        self.assertEqual(checks['FP-ORIENT-SIZE'], 'FAIL')
        self.assertEqual(checks['FP-RATIO'], 'PASS')

    def test_exact_tolerance_boundary(self):
        self.assertTrue(run(asset(width=1503))['ready'])
        self.assertFalse(run(asset(width=1504))['ready'])
        self.assertFalse(run(asset(width=1502), tolerance_ppm=1000)['ready'])
        self.assertTrue(run(asset(width=1502), tolerance_ppm=1334)['ready'])
        self.assertFalse(run(asset(width=1502), tolerance_ppm=1333)['ready'])

    def test_unicode_collision_nonadjacent(self):
        result = run(asset('Café.JPG'), asset('b.jpg'), asset('Cafe\u0301.jpg'))
        self.assertEqual([x['checks']['FP-NAME'] for x in result['deliverables']], ['FAIL', 'PASS', 'FAIL'])

    def test_casefold_expands(self):
        self.assertFalse(run(asset('Straße.jpg'), asset('STRASSE.JPG'))['ready'])

    def test_invalid_filenames(self):
        for name in ('', ' ', '.', '..', '../a.jpg', 'a\\b.jpg', 'a\x00b.jpg', None):
            with self.subTest(name=name):
                self.assertEqual(run(asset(name))['deliverables'][0]['checks']['FP-NAME'], 'INVALID')

    def test_invalid_dimensions(self):
        for item in (asset(width=0), asset(height=-1), asset(width=True), asset(width=1.5), asset(orientation=0), asset(orientation=9), asset(orientation=True)):
            with self.subTest(item=item):
                checks = run(item)['deliverables'][0]['checks']
                self.assertEqual(checks['FP-RATIO'], 'INVALID')
                self.assertEqual(checks['FP-ORIENT-SIZE'], 'INVALID')
        item = asset(); del item['orientation']
        self.assertFalse(run(item)['ready'])

    def test_invalid_profile_and_empty(self):
        for kwargs in (dict(ratio_height=0), dict(min_height=True), dict(tolerance_ppm=-1), dict(tolerance_ppm=100001)):
            with self.assertRaises(ValueError):
                run(asset(), **kwargs)
        with self.assertRaises(ValueError):
            run()
        with self.assertRaises(ValueError):
            validate({'profile': PROFILE, 'deliverables': [None]})

if __name__ == '__main__':
    unittest.main()
