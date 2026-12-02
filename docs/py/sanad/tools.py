"""Tools with typed arguments, errors and a timeout (Day 2, Lab 2.3).

These are SIMULATIONS for the course: no report reaches any emergency service.
`create_report` stores a report in memory; `check_emergency_status` reads it back.
EMG-3333 is wired to answer slowly so the timeout path can be tested.
"""
import itertools
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

from pydantic import ValidationError

from .schemas import EmergencyMessage, EmergencyStatusArgs

_REPORTS: dict[str, dict] = {}
_COUNTER = itertools.count(1)
_LOCK = threading.Lock()
_POOL = ThreadPoolExecutor(max_workers=4)
SLOW_IDS = {"EMG-3333": 3.0}

TOOLS = [
    {"type": "function", "function": {
        "name": "check_emergency_status",
        "description": "Check the status of a simulated Sanad report by its id, such as EMG-0001.",
        "parameters": EmergencyStatusArgs.model_json_schema()}},
]


def create_report(msg: EmergencyMessage, numbers: list[dict]) -> str:
    with _LOCK:
        rid = f"EMG-{next(_COUNTER) % 10000:04d}"
        _REPORTS[rid] = {"emergency_id": rid, "status": "logged_simulation", "severity": msg.severity,
                         "emergency_type": msg.emergency_type, "advised_numbers": [n["number"] for n in numbers]}
    return rid


def _lookup(emergency_id: str) -> dict:
    time.sleep(SLOW_IDS.get(emergency_id, 0))
    if emergency_id not in _REPORTS:
        return {"error": "unknown_report", "emergency_id": emergency_id}
    return dict(_REPORTS[emergency_id])


def check_emergency_status(emergency_id: str, timeout: float = 1.0) -> dict:
    try:
        args = EmergencyStatusArgs(emergency_id=emergency_id.strip().upper())
    except ValidationError:
        return {"error": "invalid_arguments", "expected": "EMG-0000 format"}
    future = _POOL.submit(_lookup, args.emergency_id)
    try:
        return future.result(timeout=timeout)
    except FutureTimeout:
        return {"error": "timeout", "emergency_id": args.emergency_id, "timeout_s": timeout}
