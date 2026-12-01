# Sidewalk tagging overlay

OpenFreeMap's normal Planetiler job uses the upstream OpenMapTiles schema. This repository does not own the Java code for the `transportation` layer. To expose OpenStreetMap sidewalk tags **without breaking existing clients**, `make-sidewalks` generates a separate vector-tile archive.

## Generate

```sh
./tilegen/scripts/tilegen.py make-sidewalks monaco
# Use a previously downloaded extract:
./tilegen/scripts/tilegen.py make-sidewalks monaco --osm-path /data/monaco.osm.pbf
# Planet builds require a local planet PBF:
./tilegen/scripts/tilegen.py make-sidewalks planet --osm-path /data/planet.osm.pbf
```

The command writes `sidewalks.mbtiles` and `sidewalks.pmtiles` under `runs/sidewalks/<area>/<timestamp>/`. It requires the deployed Planetiler JAR and PMTiles CLI. It is **opt-in**; the normal tile build, published TileJSON, and hosted tiles are unchanged. Consumers must host the generated PMTiles themselves or integrate it into the deployment pipeline before it becomes publicly accessible.

## Layers (zoom 13 and above)

- `road_sidewalk`: the centerline of a road explicitly tagged with `sidewalk`, `sidewalk:left`, `sidewalk:right`, or `sidewalk:both`. These attributes are verbatim OSM strings. `sidewalk=no` represents a *known absence* and is intentionally retained; it is not a sidewalk geometry.
- `sidewalk`: separately mapped `highway=footway + footway=sidewalk` line features. Includes `surface` and `wheelchair` when tagged.

The road layer represents the **road centerline**, not an inferred physical offset, width, or separate sidewalk geometry. Do not treat road-side presence tags as separately routed paths. There is no invented geometry for sidewalks inferred from street tags.

## Validation

Use the installed Planetiler version's schema verifier before running a full build:

```sh
java -jar /data/ofm/tilegen/planetiler_bin/planetiler.jar verify tilegen/sidewalks.yml
```

Then inspect the resulting MBTiles with a vector tile reader (see [inspecting tiles](inspecting_tiles.md)) and verify that a road tagged `sidewalk=both` has `road_sidewalk.sidewalk=both`, a separately mapped sidewalk is in `sidewalk`, and unrelated `highway=footway` paths are excluded. Running the command does not alter OSM; tagging means retaining OSM tag metadata in vector tiles.
