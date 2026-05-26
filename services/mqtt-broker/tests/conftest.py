from pathlib import Path
import sys


SERVICE_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = SERVICE_ROOT / "backend"

backend_root_str = str(BACKEND_ROOT)
service_root_str = str(SERVICE_ROOT)

# Root services/mqtt-broker/ contains a flat `config.py` that shadows the
# backend/config/ namespace package; strip cwd/service-root from sys.path so
# `from config.config import Config` resolves to backend/config/config.py.
for entry in ("", ".", service_root_str):
    while entry in sys.path:
        sys.path.remove(entry)

if backend_root_str in sys.path:
    sys.path.remove(backend_root_str)

sys.path.insert(0, backend_root_str)
