"""改必有证：先立契约，独立取证，可复算判定。"""

from .contract import CONTRACT_SCHEMA, load_contract, validate_contract
from .report import build_diagnosis, build_provenance, render_markdown
from .snapshot import SNAPSHOT_SCHEMA, load_snapshot, normalize_netlist_response
from .verify import RESULT_SCHEMA, verify_snapshots

__all__ = [
    "CONTRACT_SCHEMA",
    "RESULT_SCHEMA",
    "SNAPSHOT_SCHEMA",
    "build_diagnosis",
    "build_provenance",
    "load_contract",
    "load_snapshot",
    "normalize_netlist_response",
    "render_markdown",
    "validate_contract",
    "verify_snapshots",
]

__version__ = "0.1.0a1"
