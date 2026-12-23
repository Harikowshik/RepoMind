"""Clone and parse in a local executor or a Celery worker sharing the checkout volume."""
import os
import subprocess
from pathlib import Path
from dataclasses import asdict
from .import_repo import clone_command
from .index import scan

broker = os.getenv("REPOMIND_REDIS_URL")


def checkout(repo, directory):
    root = Path(directory)
    cmd = clone_command(repo,root)
    env = {k:v for k,v in os.environ.items() if not k.startswith(("REPOMIND_","GEMINI_"))}
    env.update(GIT_TERMINAL_PROMPT="0",GIT_LFS_SKIP_SMUDGE="1")
    subprocess.run(cmd,timeout=120,check=True,env=env,capture_output=True)


if broker:
    from celery import Celery
    worker = Celery("repomind",broker=broker,backend=broker)
    worker.conf.update(result_expires=180,task_serializer="json",accept_content=["json"])

    @worker.task
    def prepare(repo, directory):
        import json
        root = Path(directory)
        checkout(repo,root)
        metadata = {}
        items, skipped = scan(root,metadata=metadata)
        # Keep source off the broker. Only the API and worker share this volume.
        (root.parent/"index.json").write_text(json.dumps([[asdict(x) for x in items.values()], skipped, metadata]),encoding="utf8")
        return len(items)
