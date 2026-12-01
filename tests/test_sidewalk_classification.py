import unittest

from tilegen.tilegen_lib.sidewalk_classification import (
    ORIGINAL,
    REPLACEMENT,
    _git_blob_sha,
    patch_transportation_source,
)


class SidewalkClassificationTests(unittest.TestCase):
    def test_replaces_only_highway_line_subclass(self):
        source = 'before\\n' + ORIGINAL + '\\nafter'
        patched = patch_transportation_source(source)
        self.assertEqual(patched, 'before\\n' + REPLACEMENT + '\\nafter')
        self.assertIn('element.source().hasTag("footway", "sidewalk")', patched)
        self.assertIn('? "sidewalk" : highwaySubclass(', patched)

    def test_rejects_upstream_source_drift(self):
        with self.assertRaises(ValueError):
            patch_transportation_source('not the pinned transportation source')
        with self.assertRaises(ValueError):
            patch_transportation_source(ORIGINAL + ORIGINAL)

    def test_git_blob_header_hash(self):
        self.assertEqual(
            _git_blob_sha(b'hello world\\n'),
            '3b18e512dba79e4c8300dd08aeb37f8e728b8dad',
        )


if __name__ == '__main__':
    unittest.main()
