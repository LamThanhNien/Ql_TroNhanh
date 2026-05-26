"""Architectural guard tests — fail if layer boundaries are violated."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2] / "app"

ROUTER_DIR = ROOT / "api" / "routers"
APPLICATION_DIR = ROOT / "application"
DOMAIN_DIR = ROOT / "domain"

BAD_ROUTER_IMPORT = re.compile(r"from\s+app\.infrastructure\.database\.models\b")
BAD_APP_SESSION = re.compile(r"\buow\._session\b|\bself\.uow\._session\b")
BAD_DOMAIN_IMPORT = re.compile(r"from\s+app\.(infrastructure|application)\b")


def test_routers_do_not_import_infra_models():
    violations = []
    for py in ROUTER_DIR.rglob("*.py"):
        text = py.read_text(encoding="utf-8")
        if BAD_ROUTER_IMPORT.search(text):
            violations.append(str(py.relative_to(ROOT.parent)))
    assert not violations, f"Routers importing infra models: {violations}"


def test_application_layer_does_not_access_uow_session():
    violations = []
    for py in APPLICATION_DIR.rglob("*.py"):
        text = py.read_text(encoding="utf-8")
        if BAD_APP_SESSION.search(text):
            violations.append(str(py.relative_to(ROOT.parent)))
    assert not violations, f"Application files touch uow._session: {violations}"


def test_domain_layer_is_pure():
    """Domain must not import from infrastructure or application."""
    violations = []
    for py in DOMAIN_DIR.rglob("*.py"):
        text = py.read_text(encoding="utf-8")
        if BAD_DOMAIN_IMPORT.search(text):
            violations.append(str(py.relative_to(ROOT.parent)))
    assert not violations, f"Domain files reach out of layer: {violations}"
