"""Rebuild and optionally verify both distributed datasets from bundled inputs."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from routeiq.data import import_osm, read_json, save
from routeiq.sample import synthetic

ROOT = Path(__file__).resolve().parents[1]
BUNDLED = ROOT / "src/routeiq/datasets"
SOURCE = ROOT / "experiments/data/kochi-overpass.json.gz"
BOUNDS = [9.974, 76.273, 10.024, 76.326]


def rebuild(output):
    output.mkdir(parents=True, exist_ok=True)
    save(import_osm(read_json(SOURCE), "Central Kochi, Kerala", BOUNDS), output / "kochi.json.gz")
    save(synthetic(), output / "synthetic.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path)
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.output:
        rebuild(args.output)
        return
    with TemporaryDirectory(dir=ROOT / ".tmp") as temp:
        rebuild(Path(temp))
        for name in ("kochi.json.gz", "synthetic.json"):
            # gzip headers can differ across Python versions. Compare decoded data.
            if read_json(Path(temp) / name) != read_json(BUNDLED / name):
                parser.error(f"Rebuilt {name} differs from the bundled dataset")
    print("Both bundled datasets reproduced.")


if __name__ == "__main__":
    (ROOT / ".tmp").mkdir(exist_ok=True)
    main()
