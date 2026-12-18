"""Print a client configuration without modifying user settings."""
import json
import sys
from pathlib import Path

print(json.dumps({"mcpServers": {"linkedin-desk": {
    "command": sys.executable, "args": [str(Path(__file__).resolve().with_name("server.py"))]
}}}, indent=2))
