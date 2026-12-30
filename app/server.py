"""Local development runner. Binding address and worker count are fixed."""
import argparse
from pathlib import Path

import uvicorn

from app.api import create_app


def main():
    parser = argparse.ArgumentParser(description="Run SpawnReady's local simulated control plane")
    parser.add_argument("--db", type=Path, required=True, help="Private local SQLite path")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("port must be 1024–65535")
    uvicorn.run(create_app(args.db), host="127.0.0.1", port=args.port,
                workers=1, proxy_headers=False, access_log=False)


if __name__ == "__main__":
    main()
