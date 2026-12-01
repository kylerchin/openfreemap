"""Build a pinned Planetiler transportation class override to classify mapped sidewalks.

Explicitly mapped highway=footway sidewalks and crossings receive distinct subclasses.
Ordinary footways and hiking paths start at z12; sidewalks and crossings retain upstream zoom rules.
"""

import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

import requests

# Exact OpenMapTiles submodule of the Planetiler JAR pinned in install_planetiler.py.
OPENMAPTILES_COMMIT = '92c0cf958a81da8b27ef5a524e55776600c0e4d8'
TRANSPORTATION_BLOB = '3aa96089f1f73341e69d48a6956314ddd0733220'
TRANSPORTATION_URL = (
    'https://raw.githubusercontent.com/openmaptiles/planetiler-openmaptiles/'
    f'{OPENMAPTILES_COMMIT}/src/main/java/org/openmaptiles/layers/Transportation.java'
)
OVERRIDE_VERSION = 'pedestrian-subclass-and-selective-z12-v3'
ORIGINAL = (
    '.setAttr(Fields.SUBCLASS, highwaySubclass(highwayClass, element.publicTransport(), highway))'
)
REPLACEMENT = (
    '.setAttr(Fields.SUBCLASS, "footway".equals(highway) ? '
    '(element.source().hasTag("footway", "sidewalk") ? "sidewalk" : '
    'element.source().hasTag("footway", "crossing") ? "crossing" : '
    'highwaySubclass(highwayClass, element.publicTransport(), highway)) : '
    'highwaySubclass(highwayClass, element.publicTransport(), highway))'
)


# Keep the upstream route-rank, name, and sac_scale zoom exceptions for
# sidewalks/crossings, and preserve track/cycleway/bridleway behavior.
PATH_ZOOM_ORIGINAL = (
    'case FieldValues.CLASS_TRACK, FieldValues.CLASS_PATH -> routeRank == 1 ? 12 :\\n'
    '          (z13Paths || !nullOrEmpty(element.name()) || routeRank <= 2 || !nullOrEmpty(element.sacScale())) ? 13 : 14;'
)
PATH_ZOOM_REPLACEMENT = (
    'case FieldValues.CLASS_TRACK, FieldValues.CLASS_PATH -> {\\n'
    '          boolean raisePedestrianPath = "path".equals(highway) ||\\n'
    '            ("footway".equals(highway) &&\\n'
    '              !element.source().hasTag("footway", "sidewalk", "crossing"));\\n'
    '          yield raisePedestrianPath ? 12 : routeRank == 1 ? 12 :\\n'
    '            (z13Paths || !nullOrEmpty(element.name()) || routeRank <= 2 || !nullOrEmpty(element.sacScale())) ? 13 : 14;\\n'
    '        }'
)


def patch_transportation_source(source: str) -> str:
    """Keep the upstream profile intact except for mapped sidewalk/crossing classification."""
    for original, replacement in (
        (ORIGINAL, REPLACEMENT),
        (PATH_ZOOM_ORIGINAL, PATH_ZOOM_REPLACEMENT),
    ):
        if source.count(original) != 1:
            raise ValueError(f'Pinned Transportation.java no longer matches expected implementation: {original}')
        source = source.replace(original, replacement, 1)
    return source


def _git_blob_sha(content: bytes) -> str:
    return hashlib.sha1(f'blob {len(content)}\0'.encode() + content).hexdigest()


def ensure_sidewalk_classes(planetiler_jar: Path) -> Path:
    """Compile classpath-first overrides for the *pinned* Planetiler distribution.

    Place the output beside the jar so a jar reinstall also invalidates the cache.
    This executes only when the overrides are missing or outdated.
    """
    override_dir = planetiler_jar.parent / 'sidewalk-classes'
    marker = override_dir / '.version'
    jar_stat = planetiler_jar.stat()
    patch_hash = hashlib.sha256((REPLACEMENT + PATH_ZOOM_REPLACEMENT).encode()).hexdigest()[:16]
    expected = (
        f'{OVERRIDE_VERSION}:{TRANSPORTATION_BLOB}:{patch_hash}:'
        f'{jar_stat.st_size}:{jar_stat.st_mtime_ns}'
    )
    class_file = override_dir / 'org/openmaptiles/layers/Transportation.class'
    if class_file.is_file() and marker.is_file() and marker.read_text() == expected:
        return override_dir

    response = requests.get(TRANSPORTATION_URL, timeout=60)
    response.raise_for_status()
    source_bytes = response.content
    if _git_blob_sha(source_bytes) != TRANSPORTATION_BLOB:
        raise RuntimeError('Downloaded OpenMapTiles Transportation.java does not match pinned Git blob')

    patched = patch_transportation_source(source_bytes.decode('utf-8'))
    with tempfile.TemporaryDirectory(dir=planetiler_jar.parent) as tempdir:
        temp = Path(tempdir)
        java_file = temp / 'org/openmaptiles/layers/Transportation.java'
        java_file.parent.mkdir(parents=True)
        java_file.write_text(patched)
        classes_dir = temp / 'classes'
        classes_dir.mkdir()
        subprocess.run(
            ['javac', '-cp', str(planetiler_jar), '-d', str(classes_dir), str(java_file)],
            check=True,
        )
        if not (classes_dir / 'org/openmaptiles/layers/Transportation.class').is_file():
            raise RuntimeError('Planetiler sidewalk class was not compiled')
        # Use a stable destination; a complete rebuild precedes the marker write.
        if override_dir.exists():
            shutil.rmtree(override_dir)
        shutil.copytree(classes_dir, override_dir)
        marker.write_text(expected)

    return override_dir
