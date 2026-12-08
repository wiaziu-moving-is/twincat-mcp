"""ANVIL local-only policy: no ADS route management, and an AMS Net ID allowlist.

Both rules fail closed. Route operations are removed from the catalog. Every
amsNetId in a request, including inside workflow.sequence steps, must appear in
TWINCAT_MCP_ALLOWED_NETIDS (comma-separated). If the variable is unset or empty,
every operation that names a target is refused.
"""

import os

from .errors import OperationError

ROUTE_OPERATIONS = frozenset({"system.routes", "system.route_upsert", "system.route_remove"})
ROUTE_REASON = "Disabled by ANVIL local-only policy: ADS route management is not allowed."
ALLOWED_ENV = "TWINCAT_MCP_ALLOWED_NETIDS"


def disable_routes(entries):
    for entry in entries:
        if entry["id"] in ROUTE_OPERATIONS:
            entry["available"] = False
            entry["unavailableReason"] = ROUTE_REASON


def allowed_net_ids():
    raw = os.environ.get(ALLOWED_ENV, "")
    return frozenset(part.strip() for part in raw.split(",") if part.strip())


def check_targets(operation, arguments):
    if operation in ROUTE_OPERATIONS:
        raise OperationError("unsupported_integration", ROUTE_REASON)
    targets = []
    if "amsNetId" in arguments:
        targets.append(arguments["amsNetId"])
    if operation == "workflow.sequence":
        for step in arguments.get("steps", []):
            check_targets(step["operation"], step.get("arguments", {}))
    if not targets:
        return
    allowed = allowed_net_ids()
    for target in targets:
        if target not in allowed:
            raise OperationError(
                "target_not_allowed",
                f"AMS Net ID {target!r} is not in {ALLOWED_ENV}"
                + ("" if allowed else " (unset: every target is refused)")
                + ".",
            )
