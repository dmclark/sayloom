#!/usr/bin/env python3
"""Real isolated v3 browser fixture; prepared_editing.py owns editor/save checks.

Requires PLAYWRIGHT_MODULE (installed playwright-core) and CHROMIUM_EXECUTABLE.
Run with --serve for agent-browser against disposable synthetic state. Normal
application startup never migrates; only this explicit fixture creates its store.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from alembic import command
from fastapi.testclient import TestClient

from local_text.admin import _alembic_config
from local_text.app import create_app
from local_text.cleanup import CleanupService, PreparationMode
from local_text.config import Profile, Settings
from local_text.database import ApplicationDatabase
from local_text.prompt_store import PromptStore
from local_text.target_store import TargetStore

ROOT = Path(__file__).resolve().parents[2]


def run_checks(
    screenshots_dir: Path | None,
    *,
    serve: bool = False,
    checks: str | None = None,
    expected_counts: tuple[int, int] = (3, 3),
    cleanup_service: CleanupService | None = None,
) -> None:
    if checks is None:
        from prepared_editing import CHECKS

        checks = CHECKS
    scratch = Path(os.environ.get("TMPDIR", ROOT / ".amp/in/tmp")).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="local-text-correction-check-", dir=scratch) as temporary:
        database = ApplicationDatabase(Path(temporary) / "synthetic.sqlite3")
        command.upgrade(_alembic_config(database.url), "head")
        prompts = PromptStore(database)
        prompts.seed_default()
        prompts.set_preparation_default(PreparationMode.OFF)
        TargetStore(database).seed_defaults()
        settings = Settings(Profile.DEVELOPMENT, database_path=database.path)
        client = TestClient(create_app(settings, cleanup_service))
        lose_first_save_response = True

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, _format: str, *_args: object) -> None:
                pass

            def handle_request(self) -> None:
                nonlocal client, lose_first_save_response
                body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                if self.command == "POST" and self.path == "/__fixture/restart":
                    client.close()
                    client = TestClient(create_app(settings, cleanup_service))
                    payload, status, content_type = b"{}", 200, "application/json"
                elif self.path == "/api/cleanup" and cleanup_service is None:
                    request = json.loads(body)
                    original = request["original_text"]
                    result = {
                        "prepared_text": original,
                        "status": "unchanged",
                        "provider": "synthetic",
                        "model": "synthetic",
                        "correction_mode": request["correction_mode"],
                        "lexical_repairs": [],
                        "attempts": [],
                    }
                    payload, status, content_type = (
                        json.dumps(result).encode(),
                        200,
                        "application/json",
                    )
                else:
                    response = client.request(
                        self.command,
                        self.path,
                        content=body,
                        headers={"Content-Type": "application/json"} if body else {},
                    )
                    payload, status = response.content, response.status_code
                    content_type = response.headers.get("content-type", "application/json")
                    if (
                        self.path == "/api/personal-corrections/episodes"
                        and lose_first_save_response
                    ):
                        assert status == 201
                        lose_first_save_response = False
                        payload = json.dumps({"detail": "Synthetic lost acknowledgement"}).encode()
                        status = 503
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            do_GET = do_POST = do_DELETE = do_PUT = handle_request

        server = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", "0"))), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            if serve:
                print(f"Synthetic Prepared fixture ready on port {server.server_port}", flush=True)
                worker.join()
                return
            result = subprocess.run(
                [
                    "node",
                    "-e",
                    checks,
                    f"http://127.0.0.1:{server.server_port}",
                    str(screenshots_dir.resolve()) if screenshots_dir else "",
                ],
                cwd=ROOT,
                env=os.environ,
                capture_output=True,
                text=True,
                timeout=180,
            )
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)
            with sqlite3.connect(database.path) as connection:
                assert connection.execute(
                    "SELECT COUNT(*) FROM personal_correction_episodes"
                ).fetchone() == (expected_counts[0],)
                assert connection.execute(
                    "SELECT COUNT(*) FROM personal_correction_episode_mappings"
                ).fetchone() == (expected_counts[1],)
                assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
            print(result.stdout.strip())
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=2)
            client.close()
            database.engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots-dir", type=Path)
    parser.add_argument("--serve", action="store_true")
    arguments = parser.parse_args()
    run_checks(arguments.screenshots_dir, serve=arguments.serve)
