import unittest

from tilegen.tilegen_lib.sidewalk_classification import (
    ORIGINAL,
    REPLACEMENT,
    PATH_ZOOM_ORIGINAL,
    PATH_ZOOM_REPLACEMENT,
    _git_blob_sha,
    patch_transportation_source,
)


class SidewalkClassificationTests(unittest.TestCase):
    def test_replaces_only_highway_line_subclass(self):
        source = 'before\n' + ORIGINAL + '\n' + PATH_ZOOM_ORIGINAL + '\nafter'
        patched = patch_transportation_source(source)
        self.assertEqual(patched, 'before\n' + REPLACEMENT + '\n' + PATH_ZOOM_REPLACEMENT + '\nafter')
        self.assertIn('element.source().hasTag("footway", "sidewalk")', patched)
        self.assertIn('? "sidewalk" :', patched)
        self.assertIn('element.source().hasTag("footway", "crossing")', patched)
        self.assertIn('? "crossing" :', patched)
        self.assertIn('"footway".equals(highway) ?', patched)
        self.assertEqual(patched.count('.setAttr(Fields.SUBCLASS,'), 1)

    def test_subclass_priority_and_fallback(self):
        # These assertions ensure sidewalk/crossing testing is guarded by
        # highway=footway and that unrelated path subclasses are preserved.
        highway_guard = REPLACEMENT.index('"footway".equals(highway) ?')
        sidewalk_check = REPLACEMENT.index('hasTag("footway", "sidewalk")')
        crossing_check = REPLACEMENT.index('hasTag("footway", "crossing")')
        fallback = REPLACEMENT.rindex('highwaySubclass(')
        self.assertLess(highway_guard, sidewalk_check)
        self.assertLess(sidewalk_check, crossing_check)
        self.assertLess(crossing_check, fallback)
        self.assertEqual(REPLACEMENT.count('highwaySubclass('), 2)

    def test_only_ordinary_pedestrian_paths_get_z12(self):
        self.assertIn('"path".equals(highway)', PATH_ZOOM_REPLACEMENT)
        self.assertIn('"footway".equals(highway)', PATH_ZOOM_REPLACEMENT)
        self.assertIn('!element.source().hasTag("footway", "sidewalk", "crossing")', PATH_ZOOM_REPLACEMENT)
        self.assertIn('yield raisePedestrianPath ? 12 : routeRank == 1 ? 12 :', PATH_ZOOM_REPLACEMENT)
        self.assertIn('(z13Paths || !nullOrEmpty(element.name())', PATH_ZOOM_REPLACEMENT)
        self.assertIn('case FieldValues.CLASS_TRACK, FieldValues.CLASS_PATH', PATH_ZOOM_REPLACEMENT)

    def test_rejects_upstream_source_drift(self):
        with self.assertRaises(ValueError):
            patch_transportation_source('not the pinned transportation source')
        with self.assertRaises(ValueError):
            patch_transportation_source(ORIGINAL + ORIGINAL + PATH_ZOOM_ORIGINAL)

    def test_git_blob_header_hash(self):
        self.assertEqual(
            _git_blob_sha(b'hello world\n'),
            '3b18e512dba79e4c8300dd08aeb37f8e728b8dad',
        )


if __name__ == '__main__':
    unittest.main()
