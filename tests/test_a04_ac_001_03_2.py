import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS_PAGE = ROOT / "frontend" / "src" / "pages" / "ReservationStatusPage.jsx"
STYLES_CSS = ROOT / "frontend" / "src" / "styles.css"


def test_AC_001_03_status_page_renders_purpose_below_reserver():
    status_src = STATUS_PAGE.read_text(encoding="utf-8")
    css_src = STYLES_CSS.read_text(encoding="utf-8")

    assert "api.fetchReservations(date)" in status_src
    assert "room.reservations.map" in status_src

    reserver_block_pattern = re.compile(
        r'<div className="reserver-block">\s*'
        r'<span className="reserver-name">\{item\.reserver_name\}</span>\s*'
        r'\{item\.purpose && \(\s*'
        r'<span className="reservation-purpose">\{item\.purpose\}</span>\s*'
        r'\)\}\s*'
        r'</div>'
    )
    match = reserver_block_pattern.search(status_src)
    assert match is not None

    block_html = match.group(0)
    assert block_html.index("item.reserver_name") < block_html.index("item.purpose")

    css_column_pattern = re.compile(
        r"\.reserver-block\s*\{[^}]*display:\s*flex;[^}]*flex-direction:\s*column;",
        re.DOTALL,
    )
    assert css_column_pattern.search(css_src) is not None
