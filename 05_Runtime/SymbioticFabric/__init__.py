"""ArcaneXus SymbioticFabric: offline-safe protocol primitives; no active transport."""
from .protocol import SCHEMA, canonical_bytes, make_event, verify_event_integrity, verify_peer_event, compare_vector_clocks, reconcile_snapshots, select_route
