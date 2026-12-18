"""Build a deterministic, allowlisted MCP bundle and registry metadata."""
import hashlib
import json
import zipfile
from pathlib import Path

version = json.loads(Path("manifest.json").read_text())["version"]
repo = "https://github.com/Thecoder201061/linkedin-desk-mcp"
bundle = Path("linkedin-desk-mcp.mcpb")
with zipfile.ZipFile(bundle, "w") as z:
    for path in ["manifest.json", "server.py", "review.tpl", "pyproject.toml", "skills/linkedin-desk/SKILL.md"]:
        z.writestr(zipfile.ZipInfo(path), Path(path).read_bytes().replace(b"\r\n", b"\n"))
record = {
    "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
    "name": "io.github.Thecoder201061/linkedin-desk-mcp",
    "description": "Draft LinkedIn posts, track jobs and analyze user-supplied engagement metrics locally.",
    "repository": {"url": repo, "source": "github"},
    "websiteUrl": "https://thecoder201061.github.io/linkedin-desk-mcp/",
    "version": version,
    "packages": [{"registryType": "mcpb", "identifier": f"{repo}/releases/download/v{version}/{bundle}",
                  "fileSha256": hashlib.sha256(bundle.read_bytes()).hexdigest(),
                  "transport": {"type": "stdio"}}]
}
Path("server.json").write_text(json.dumps(record, indent=2)+"\n")
