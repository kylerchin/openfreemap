"""Generate opt-in OSM sidewalk vector tiles without altering the base OpenMapTiles schema."""

import subprocess
from datetime import UTC, datetime
from pathlib import Path

from tilegen.tilegen_lib.tilegen_config import get_tilegen_config


def make_sidewalk_tiles(area: str, osm_path: Path | None = None) -> Path:
    """Build an independent MBTiles sidewalk overlay and matching PMTiles archive."""
    config = get_tilegen_config()
    if area not in config.areas:
        raise ValueError(f'Unknown tilegen area: {area}')

    if area == 'planet' and osm_path is None:
        raise ValueError('Planet sidewalk overlay requires --osm-path to a local planet OSM PBF')

    schema = Path(__file__).resolve().parents[1] / 'sidewalks.yml'
    run_dir = config.runs_dir / 'sidewalks' / area / datetime.now(UTC).strftime('%Y%m%d_%H%M%S')
    run_dir.mkdir(parents=True, exist_ok=False)
    command = [
        'java',
        '-Xmx30g' if area == 'planet' else '-Xmx1g',
        '-jar',
        str(config.planetiler_path),
        'generate-custom',
        f'--schema={schema}',
        f'--area={area}',
        f'--osm_url=geofabrik:{area}',
        f'--osm_local_path={osm_path.resolve() if osm_path else run_dir / "data" / "sources" / (area + ".osm.pbf")}',
        '--output=sidewalks.mbtiles',
        '--download',
        '--storage=mmap',
        '--force',
    ]
    if area == 'planet':
        command.extend(['--bounds=planet', '--nodemap-type=array'])
    elif area == 'monaco' and osm_path is None:
        command.append('--osm_url=https://download.geofabrik.de/europe/monaco/monaco-latest.osm.pbf')

    with (
        (run_dir / 'planetiler_out.log').open('w') as out,
        (run_dir / 'planetiler_err.log').open('w') as err,
    ):
        subprocess.run(command, cwd=run_dir, stdout=out, stderr=err, check=True)

    subprocess.run(
        [str(config.pmtiles_path), 'convert', 'sidewalks.mbtiles', 'sidewalks.pmtiles'],
        cwd=run_dir, check=True,
    )
    subprocess.run(
        [str(config.pmtiles_path), 'verify', 'sidewalks.pmtiles'],
        cwd=run_dir, check=True,
    )
    return run_dir
