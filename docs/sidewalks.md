# Sidewalk classification in the standard transportation layer

Separately mapped sidewalks (`highway=footway` and `footway=sidewalk`) are tagged
as `transportation.subclass=sidewalk` in the normal OpenMapTiles output.
Crossings (`highway=footway` plus `footway=crossing`) are likewise emitted as `transportation.subclass=crossing`. Other `highway=footway` ways remain `transportation.subclass=footway`.

| OSM way tags | Transportation layer | Subclass |
| --- | --- | --- |
| `highway=footway`, `footway=sidewalk` | `transportation` | `sidewalk` |
| `highway=footway`, `footway=crossing` | `transportation` | `crossing` |
| `highway=footway` | `transportation` | `footway` |
| `highway=path` | `transportation` | `path` |

Only explicitly mapped crossing way geometries are reclassified; `highway=crossing` nodes or `crossing=*` tags on roads do not create sidewalk or crossing line geometries. The `footway` tag is used directly, avoiding inferred shapes.

Ordinary `highway=footway` (excluding mapped sidewalks and crossings) and `highway=path` ways now appear starting at **zoom 12**. Mapped sidewalks and crossings retain their original Planetiler zoom thresholds: normally z14, with existing z12/z13 exceptions for major hiking routes, named ways and `sac_scale`. Other highway classes such as tracks, cycleways and bridleways keep their previous thresholds. Geometry and all other transportation attributes remain unchanged. A road tagged `sidewalk=both`
is **not** itself a separately drawn sidewalk: only an explicitly mapped way
tagged `footway=sidewalk` receives the sidewalk subclass.

## Style independently

In MapLibre GL, add separate line layers with the existing vector source:

```json
{
  "id": "sidewalk-lines",
  "type": "line",
  "source": "openfreemap",
  "source-layer": "transportation",
  "filter": ["all", ["==", ["get", "class"], "path"], ["==", ["get", "subclass"], "sidewalk"]],
  "paint": {"line-color": "#cda87d", "line-width": 2}
}
```

Filter crossings independently with `["==", ["get", "subclass"], "crossing"]`.
Filter other footways with `["==", ["get", "subclass"], "footway"]` or exclude
`sidewalk` and `crossing` from a general path line layer to avoid duplicate styling.

## How this works

The pinned Planetiler JAR embeds the upstream OpenMapTiles Java profile,
rather than reading a local YAML transportation schema. The tilegen now
downloads the **exact** `Transportation.java` source from the OpenMapTiles
commit pinned as a Git submodule inside the chosen Planetiler release.
Its Git blob hash is verified before guarded source transformations that set subclasses for `footway=sidewalk` and `footway=crossing` and selectively lower the zoom threshold of ordinary footways and hiking paths to z12.

The modified class is compiled with `javac` against the pinned JAR and loaded
ahead of the JAR on the Java classpath. This happens automatically on the first
tile generation after deployment, caches the compiled classes alongside the
JAR, and fails visibly if upstream changes invalidate the patch. Java 25 JDK
(including `javac`) and connectivity to raw.githubusercontent.com are required
on that first generation.

No second tile archive, supplemental tile source, or separate hosting pipeline
is needed. Regenerate the planet and deploy the new tile version for public
consumers to receive the new attribute.

## Validation

Run the unit tests:

```sh
uv run python -m unittest discover -s tests
```

Then run a small tile generation:

```sh
./tilegen/scripts/tilegen.py make-tiles monaco
```

Inspect `transportation` features in the output using
[the tile-inspection guide](inspecting_tiles.md) to confirm sidewalk, crossing, and ordinary footway features have distinct subclasses. The full-planet run is not required
to check the classification, but public tiles will only change after deployment.
