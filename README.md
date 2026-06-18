# yggdrasil null-value constraint panic — repro

Minimal reproduction for an `Option::unwrap()` panic in `unleash-yggdrasil`.
Filed upstream: [Unleash/yggdrasil#344](https://github.com/Unleash/yggdrasil/pull/344).

## What goes wrong

`yggdrasil_engine.UnleashEngine.take_state(...)` aborts (yggdrasil-engine 1.0.0)
or fails the entire call (yggdrasil-engine 1.3.0) when the input JSON contains a
constraint shaped like this:

```json
{
  "contextName": "createdAt",
  "operator": "DATE_AFTER",
  "value": null,
  "values": ["2024-01-01T00:00:00Z"]
}
```

Any single-value operator (`NUM_*` / `DATE_*` / `SEMVER_*`) paired with
`value: null` reaches `unleash-yggdrasil/src/strategy_upgrade.rs`:

```rust
constraint.value.clone().unwrap()   // panic on None
```

Same panic site exists in `v0.18.1` (embedded in `yggdrasil-engine 1.0.0`) at
line 342 and in `v0.21.1` (embedded in `1.3.0`) at line 350.

## 1.0.0 vs 1.3.0

| | yggdrasil-engine 1.0.0 | yggdrasil-engine 1.3.0 |
|---|---|---|
| Underlying Rust unwrap | fires | fires |
| Process | **SIGABRT, exit 134** | survives |
| stderr | full Rust backtrace + abort msg | Rust panic message |
| `take_state` returns | (process dead) | `None` |
| `list_known_toggles()` | (process dead) | `[]` — entire state load lost |

The underlying unwrap is unchanged between the two versions. What changed is the
FFI binding: commit
[`3cbfbc6`](https://github.com/Unleash/yggdrasil-bindings/commit/3cbfbc6)
(Oct 2025) wrapped every FFI entry point in `panic::catch_unwind`, so the panic
no longer aborts the process — but the whole `take_state` call still fails and
all toggles in the payload are dropped.

## Run

```bash
# 1.0.0 — the version that aborts
python3 -m venv .venv-old
.venv-old/bin/pip install -r requirements-old.txt
.venv-old/bin/python engine_direct.py
# → exit 134, panic backtrace, SIGABRT

# 1.3.0 — panic guard at the FFI layer
python3 -m venv .venv-new
.venv-new/bin/pip install -r requirements-new.txt
.venv-new/bin/python engine_direct.py
# → exit 0, panic printed, take_state returned None, list_known_toggles == []
```

## What about the server?

For completeness, `docker-compose.yml` boots Unleash 7.6.4 OSS + Postgres, and
`seed_bad_flag.py` POSTs the malformed constraint via the admin API. Result on
7.6.4:

```
400 BadDataError: { "message": "\"value\" must be a valid date." }
```

So a current Unleash server doesn't produce this shape via the admin API.
The engine is a library, though — it consumes JSON from whatever source, and
the unwrap is reachable any time a producer (older server, direct DB write,
bootstrap file, test fixture, non-admin write path) emits the shape.

```bash
docker compose up -d
python3 seed_bad_flag.py
```

## License

MIT.
