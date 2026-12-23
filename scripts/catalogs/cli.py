"""The catalogs command, which the mise tasks run."""

import argparse
import json
import sys
from pathlib import Path

from catalogs import e2e
from catalogs.catalog import catalog_name
from catalogs.formatting import dump_yaml
from catalogs.generate import generated_files, stale, write
from catalogs.models import Target
from catalogs.sources import SourceError, Sources, load_sources

ROOT = Path(__file__).resolve().parents[2]


def _generate(args: argparse.Namespace) -> int:
    write(ROOT, generated_files(load_sources(ROOT)))
    return 0


def _check(args: argparse.Namespace) -> int:
    diffs = stale(ROOT, generated_files(load_sources(ROOT)))
    for path, diff in diffs.items():
        print(f"{diff}{path} is stale: run `mise run generate`", file=sys.stderr)
    return 1 if diffs else 0


def _target(args: argparse.Namespace, sources: Sources) -> Target:
    target = Target(args.major, args.os)
    if not sources.postgresql.runs_on(target):
        sys.exit(f"{catalog_name(target.os)} has no image for PostgreSQL {target.major}")
    return target


def _e2e_manifests(args: argparse.Namespace) -> int:
    sources = load_sources(ROOT)
    print(dump_yaml(e2e.manifests(sources, _target(args, sources))), end="")
    return 0


def _e2e_sql(args: argparse.Namespace) -> int:
    sources = load_sources(ROOT)
    clusters = e2e.clusters(sources, _target(args, sources))
    if args.cluster not in clusters:
        sys.exit(f"the e2e test has no Cluster {args.cluster}")
    print(e2e.sql(clusters[args.cluster]), end="")
    return 0


def _e2e_matrix(args: argparse.Namespace) -> int:
    print(json.dumps(e2e.matrix(load_sources(ROOT)), separators=(",", ":")))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="catalogs", description=__doc__)
    commands = parser.add_subparsers(required=True)

    commands.add_parser("generate", help="write catalogs/ and schemas/").set_defaults(run=_generate)
    commands.add_parser("check", help="fail if catalogs/ or schemas/ is stale").set_defaults(
        run=_check
    )
    manifests = commands.add_parser(
        "e2e-manifests", help="print the e2e test's manifests for one catalog image"
    )
    manifests.add_argument("os")
    manifests.add_argument("major", type=int)
    manifests.set_defaults(run=_e2e_manifests)
    sql = commands.add_parser("e2e-sql", help="print the psql script for one of the e2e Clusters")
    sql.add_argument("os")
    sql.add_argument("major", type=int)
    sql.add_argument("cluster")
    sql.set_defaults(run=_e2e_sql)
    commands.add_parser(
        "e2e-matrix", help="print every catalog image on every architecture as JSON"
    ).set_defaults(run=_e2e_matrix)

    args = parser.parse_args()
    try:
        return args.run(args)
    except SourceError as e:
        print(e, file=sys.stderr)
        return 1
