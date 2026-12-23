"""Read bounded plain text and summarize imports without loading project code."""
import re
import sys
from collections import defaultdict


def overview(root, metadata):
    def read(name):
        path = root/name
        if path.is_symlink() or not path.is_file():
            return ""
        with path.open("rb") as stream:
            return stream.read(48000).decode("utf-8-sig","replace")

    readme = read("README.md") or read("README.rst") or read("README")
    requirements = []
    for line in read("requirements.txt").splitlines():
        match = re.fullmatch(r"([\w.-]+)(?:\[[\w,.-]+\])?\s*([<>=~!\d.*,a-zA-Z+ -]*)",line.partition("#")[0].strip())
        if match:
            requirements.append(match.group(0))
    local = {path.removeprefix("src/").split("/")[0].removesuffix(".py") for path in metadata}
    external = defaultdict(list)
    events = []
    for file,info in metadata.items():
        for library in info["imports"]:
            if library not in sys.stdlib_module_names and library not in local:
                external[library].append(file)
        for line,widget,owner in info["widgets"]:
            events.append(dict(file=file,line=line,target=widget,owner=owner))
    return dict(readme=readme,requirements=requirements,libraries=dict(sorted(external.items())),
                events=events)
