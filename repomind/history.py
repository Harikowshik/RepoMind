"""Read the working tree and local history. Never check out a revision."""
import re
import subprocess
from collections import defaultdict
from .explore import impact


def git(root, *args):
    result = subprocess.run(["git", "--no-pager", "--literal-pathspecs", "-C", str(root), *args],
                            capture_output=True, timeout=10, check=True)
    return result.stdout.decode("utf-8", "replace")


def history(root, file):
    try:
        return git(root, "log", "-5", "--format=%h  %cs  %s", "--", file).splitlines()
    except (OSError, subprocess.SubprocessError):
        return []


def changes(root, items, base="HEAD"):
    by_file = defaultdict(list)
    for s in items.values():
        by_file[s.file].append(s)
    try:
        git(root, "rev-parse", "--verify", base)
        paths = git(root, "diff", "--no-ext-diff", "--no-textconv", "--relative",
                    "--name-only", "-z", base, "--", ".").split("\0")
        new = set(git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", ".").split("\0"))
        touched = set()
        for path in sorted((set(paths) | new) & by_file.keys()):
            if path in new:
                touched.update(s.name for s in by_file[path])
                continue
            diff = git(root, "diff", "--no-ext-diff", "--no-textconv", "-U0", base, "--", path)
            for start, count in re.findall(r"^@@ -[0-9,]+ \+(\d+)(?:,(\d+))? @@", diff, re.M):
                lo = int(start)
                hi = lo + max(1, int(count or 1)) - 1
                for s in by_file[path]:
                    if s.name.endswith(".<module>") and any(
                        other.line <= lo and hi <= other.end for other in by_file[path]
                        if other is not s
                    ):
                        continue
                    if lo <= s.end and hi >= s.line:
                        touched.add(s.name)
    except (OSError, subprocess.SubprocessError):
        return {"base":base, "available":False, "changes":[]}
    rows = []
    for name in sorted(touched):
        callers = list(impact(items, name))
        tests = [x["name"] for x in callers if x["name"].split(".")[-1].startswith("test_")]
        rows.append(dict(name=name, callers=len(callers), tests=tests))
    return dict(base=base, available=True, changes=rows)
