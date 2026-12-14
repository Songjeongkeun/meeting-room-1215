import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
STYLES_CSS = ROOT / "frontend" / "src" / "styles.css"


def test_AC_001_03_status_page_renders_purpose_below_reserver():
    status_src = STATUS_PAGE.read_text(encoding="utf-8")
    styles_src = STYLES_CSS.read_text(encoding="utf-8")

    assert "api.fetchReservations(date)" in status_src

    block_match = re.search(
        r'<div className="reserver-block">(.*?)</div>',
        status_src,
        re.DOTALL,
    )
    assert block_match is not None
    block = block_match.group(1)

    name_match = re.search(
        r'<span className="reserver-name">\{item\.reserver_name\}</span>',
        block,
    )
    purpose_match = re.search(
        r'\{item\.purpose\s*&&\s*\(\s*<span className="reservation-purpose">\{item\.purpose\}</span>\s*\)\}',
        block,
        re.DOTALL,
    )
    assert name_match is not None
    assert purpose_match is not None
    assert name_match.start() < purpose_match.start()

    css_match = re.search(r'\.reserver-block\s*\{([^}]*)\}', styles_src, re.DOTALL)
    assert css_match is not None
    css_rules = css_match.group(1)
    assert "display: flex" in css_rules
    assert "flex-direction: column" in css_rules
