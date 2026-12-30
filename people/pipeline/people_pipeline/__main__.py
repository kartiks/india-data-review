"""Run the whole pipeline: (download) -> build datasets -> checks.

    uv run python -m people_pipeline             # use files already in sources/
    uv run python -m people_pipeline --fetch     # download anything missing (after adding a survey to sources.py)
    uv run python -m people_pipeline --refresh   # re-download everything; changed files are kept in sources/snapshots/

Exits non-zero if any check fails, so it can gate a website build. There is no --refresh-api: nothing here is revised
between surveys (people/README.md, "Keeping it up to date").
"""

import sys

from pipeline_common import cli
from pipeline_common import log as pipeline_log

from . import build, checks, fetch


def main(argv: list[str] | None = None) -> int:
    pipeline_log.setup(__package__)
    args = cli.parser(__doc__).parse_args(argv)
    if args.fetch or args.refresh:
        fetch.main(force=args.refresh)
    return checks.main(build.main())


if __name__ == "__main__":
    sys.exit(main())
