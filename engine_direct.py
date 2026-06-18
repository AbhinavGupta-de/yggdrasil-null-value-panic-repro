"""Feed a malformed constraint to yggdrasil-engine. No server involved."""
import importlib.metadata
import json
import sys

from yggdrasil_engine.engine import UnleashEngine

state = {
    "version": 2,
    "features": [
        {
            "name": "bad_flag",
            "enabled": True,
            "strategies": [
                {
                    "name": "flexibleRollout",
                    "parameters": {
                        "rollout": "100",
                        "stickiness": "default",
                        "groupId": "bad_flag",
                    },
                    "constraints": [
                        {
                            "contextName": "createdAt",
                            "operator": "DATE_AFTER",
                            "value": None,
                            "values": ["2024-01-01T00:00:00Z"],
                            "caseInsensitive": False,
                            "inverted": False,
                        }
                    ],
                }
            ],
        }
    ],
}

print(f"python:           {sys.version.split()[0]}")
print(f"yggdrasil-engine: {importlib.metadata.version('yggdrasil-engine')}")
print(f"UnleashClient:    {importlib.metadata.version('UnleashClient')}")
print("calling take_state ...")
sys.stdout.flush()

engine = UnleashEngine()
result = engine.take_state(json.dumps(state))

print(f"take_state returned: {result!r}")
print(f"list_known_toggles:  {engine.list_known_toggles()}")
print(f"is_enabled bad_flag: {engine.is_enabled('bad_flag', {})}")
