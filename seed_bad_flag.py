"""POST the malformed constraint to a local Unleash via the admin API.

Confirms whether the server accepts or rejects the shape we want to test.
"""
import json
import urllib.error
import urllib.request

BASE = "http://localhost:4242"
ADMIN = "*:*.test-admin-token"
CLIENT = "default:development.test-client-token"


def req(method, path, body=None, token=ADMIN):
    headers = {"Authorization": token, "Content-Type": "application/json"}
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(f"{BASE}{path}", data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as e:
        body = e.read()
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, body.decode(errors="replace")


print("create feature:")
print(req("POST", "/api/admin/projects/default/features", {"name": "bad_flag", "type": "release"}))

malformed_strategy = {
    "name": "flexibleRollout",
    "parameters": {"rollout": "100", "stickiness": "default", "groupId": "bad_flag"},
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

print("\nPOST malformed strategy (expect 400 on Unleash 7.x):")
print(req(
    "POST",
    "/api/admin/projects/default/features/bad_flag/environments/development/strategies",
    malformed_strategy,
))

print("\nenable env:")
print(req("POST", "/api/admin/projects/default/features/bad_flag/environments/development/on", {}))

print("\n/api/client/features bad_flag entry (what the SDK would receive):")
status, data = req("GET", "/api/client/features", token=CLIENT)
print(f"status={status}")
for f in data.get("features", []) if isinstance(data, dict) else []:
    if f["name"] == "bad_flag":
        print(json.dumps(f, indent=2))
