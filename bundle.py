"""Assemble only the local runtime and manifest. No collected data or network."""

import hashlib
import json
import tomllib
from pathlib import Path
from zipfile import ZipFile, ZipInfo

project = tomllib.loads(Path("pyproject.toml").read_text())["project"]
version = project["version"]
manifest = {
    "manifest_version": "0.4",
    "name": "bucketbrief",
    "display_name": "BucketBrief",
    "version": version,
    "author": {"name": "natezhn"},
    "description": "Compare Cloudflare R2 and Backblaze B2 costs, migration payback and download thresholds.",
    "server": {"type": "uv", "entry_point": "start.py"},
    "tools": [
        {
            "name": "compare_storage",
            "description": "Compare storage costs for a constant monthly workload.",
        }
    ],
}
Path("dist").mkdir(exist_ok=True)
path = Path("dist/bucketbrief.mcpb")
with ZipFile(path, "w") as archive:
    for name in [
        "NOTICE.txt",
        "bucketbrief/__init__.py",
        "bucketbrief/core.py",
        "bucketbrief/rates.json",
        "bucketbrief/server.py",
    ]:
        archive.writestr(ZipInfo(name), Path(name).read_bytes())
    archive.writestr(
        ZipInfo("start.py"), "from bucketbrief.server import main\nmain()\n"
    )
    archive.writestr(ZipInfo("manifest.json"), json.dumps(manifest, indent=2))
    runtime = {k: project[k] for k in ["name", "version", "requires-python"]}
    runtime["dependencies"] = project["optional-dependencies"]["mcp"]
    archive.writestr(
        ZipInfo("pyproject.toml"),
        "[project]\n"
        + "".join(f"{key} = {json.dumps(value)}\n" for key, value in runtime.items()),
    )
print(hashlib.sha256(path.read_bytes()).hexdigest(), path)

repo = project["urls"]["Repository"]
record = {
    "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
    "name": "io.github.natezhn/bucketbrief",
    "title": "BucketBrief",
    "description": manifest["description"],
    "repository": {"url": repo, "source": "github"},
    "version": version,
    "packages": [
        {
            "registryType": "mcpb",
            "identifier": f"{repo}/releases/download/v{version}/{path.name}",
            "fileSha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "transport": {"type": "stdio"},
        }
    ],
}
Path("server.json").write_text(json.dumps(record, indent=2) + "\n")
