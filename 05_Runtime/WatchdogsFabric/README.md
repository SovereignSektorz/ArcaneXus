# ArcaneXus Watchdogs Fabric v1

Local-first Tier 0/1 foundation for the XCover reference node.

- SQLite state store for node presence, observations, durable jobs and audit events.
- SHA-256 chained event log with verification.
- Loopback-only service observations on ports 1121, 1125, 1127 and 11434.
- Explicit proposal/review state machine.
- No shell execution, credential collection, remote scanning or automatic job execution.

## Run
```sh
cd "$HOME/ArcaneXus/05_Runtime/WatchdogsFabric"
python -m unittest -v
python fabric.py init
python fabric.py observe
python fabric.py status
python fabric.py verify
python fabric.py jobs
```

Database: `05_Runtime/watchdogs_fabric.sqlite3`, created on first run.

Approval records human review only; it does not grant execution authority. A future executor requires a separately reviewed capability adapter, authenticated caller, bounded scope and rollback path. Do not expose the database or future API to an untrusted network.

## Knowledge graph and observer
- `knowledge_graph.py` stores typed entities, provenance, and directed relationships in the same SQLite database.
- `watchdog.py` periodically records the XCover heartbeat and loopback service observations; it updates local device/service graph entities.
- Start: `$HOME/ArcaneXus/scripts/watchdogs/start.sh`
- Stop: `$HOME/ArcaneXus/scripts/watchdogs/stop.sh`
- Optional boot integration: after installing Termux:Boot, place a copy of `scripts/watchdogs/termux-boot-hook.sh` in `~/.termux/boot/`. This hook is provided but not installed automatically.
- Default observer interval: 90 seconds. It does not acquire a wake lock.

## Durable agent bus and review workflow
- `bus.py` provides a SQLite WAL-backed durable local message bus with subjects, consumer offsets, and acknowledgements. It is a local-device bus, not a cross-device network broker.
- `agents.py --once` correlates the latest loopback observation and emits a proposal for any reachable local service not already under review.
- `watchdog.py` runs the observer and correlation pass every 90 seconds. No DNS sweep, remote port scan, credential access, or tool execution is performed.
- Review proposals: `python review.py list`, then `python review.py approve JOB_ID --reviewer SOV-MS-001 --note 'Reviewed'` or `python review.py deny JOB_ID --reviewer SOV-MS-001`.
- Approval is only a recorded human decision. The executor remains absent and execution remains disabled.

The supplied NATS/Docker/Tailscale design is not installed on this Android node: it needs a separate resource, routing, and security review. The current bus deliberately stays embedded in SQLite and offline-capable.

## Provenance-aware memory
- `memory.py` adds a local SQLite memory store with category, source, confidence, sensitivity, SHA-256 content digest, and explicit supersession.
- Restricted records are excluded from normal search unless `--restricted` is explicitly supplied.
- Add/search/get are available through `python -m 05_Runtime.WatchdogsFabric.memory`; writes append a `MEMORY_ADDED` event to the hash-chained audit ledger.
- No external embeddings, cloud sync, credential ingestion, or automatic memory seeding is enabled. The store is intentionally empty until reviewed facts are added.

## Mesh boundary
- The XCover currently has no Tailscale CLI and `wg show interfaces` reports no active WireGuard interface. Cross-device mesh is therefore NOT CONNECTED; this local fabric must not be represented as a multi-device mesh.
- On unrooted Android, a supported VPN app / Android VPN permission is required to establish a WireGuard or Tailscale tunnel. Configure and authorize that separately before adding remote peers or widening network scope.
- Sensitivity labels are metadata and default-search filtering, not encryption or an authorization boundary. Keep credentials and secrets out of this store; protect the device and database filesystem separately.
