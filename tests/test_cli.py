import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_blueprint import EXAMPLE


class CliTests(unittest.TestCase):
    def test_cli_roundtrip_across_processes(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "state.sqlite3"
            env = {k: v for k, v in os.environ.items() if not k.startswith("AWS_")}
            env["AWS_EC2_METADATA_DISABLED"] = "true"

            def cli(*args):
                p = subprocess.run([sys.executable, "-B", "-m", "app.cli", "--db", str(db), *args],
                                   capture_output=True, text=True, env=env, timeout=10, check=True)
                return json.loads(p.stdout)
            w = cli("create", str(EXAMPLE), "--key", "create")
            for action in ("plan", "start", "verify", "end"):
                j = cli("submit", w["id"], action, "--key", action)
                self.assertEqual(cli("run", w["id"], j["id"])["status"], "succeeded")
            self.assertEqual(cli("get", w["id"])["state"], "ended")
            self.assertEqual(cli("get", w["id"])["inventory"], [])
