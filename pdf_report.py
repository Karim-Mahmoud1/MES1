"""Dependency-free, paginated PDF report layout for the Ball Pen MES HMI."""

from __future__ import annotations

import textwrap
import unicodedata
from pathlib import Path


PAGE_WIDTH = 595
PAGE_HEIGHT = 842
LEFT = 44
RIGHT = 551
CONTENT_WIDTH = RIGHT - LEFT
BOTTOM = 56

NAVY = (0.05, 0.12, 0.19)
TEAL = (0.00, 0.48, 0.54)
TEXT = (0.12, 0.18, 0.24)
MUTED = (0.34, 0.42, 0.50)
PALE = (0.95, 0.97, 0.98)
WHITE = (1.00, 1.00, 1.00)
BORDER = (0.84, 0.88, 0.91)
GREEN = (0.12, 0.55, 0.38)
AMBER = (0.78, 0.46, 0.08)
RED = (0.72, 0.20, 0.22)


def _safe_text(value: object) -> str:
    text = str(value)
    for source, replacement in (("–", "-"), ("—", "-"), ("✓", "OK"), ("●", ""), ("■", ""), ("%", "%")):
        text = text.replace(source, replacement)
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _rgb(color: tuple[float, float, float]) -> str:
    return " ".join(f"{part:.3f}" for part in color)


class _ReportLayout:
    def __init__(self, generated_at: str):
        self.generated_at = _safe_text(generated_at)
        self.pages: list[str] = []
        self.commands = ""
        self.page_number = 0
        self.y = 0
        self.new_page()

    def text(self, x: float, y: float, value: object, *, size: float = 8.5,
             bold: bool = False, color: tuple[float, float, float] = TEXT) -> None:
        font = "F2" if bold else "F1"
        self.commands += (
            f"BT /{font} {size:g} Tf {_rgb(color)} rg 1 0 0 1 {x:.1f} {y:.1f} Tm "
            f"({_escape(_safe_text(value))}) Tj ET\n"
        )

    def rect(self, x: float, y: float, width: float, height: float,
             color: tuple[float, float, float], *, stroke: tuple[float, float, float] | None = None) -> None:
        self.commands += f"{_rgb(color)} rg {x:.1f} {y:.1f} {width:.1f} {height:.1f} re f\n"
        if stroke is not None:
            self.commands += f"{_rgb(stroke)} RG {x:.1f} {y:.1f} {width:.1f} {height:.1f} re S\n"

    def line(self, x1: float, y1: float, x2: float, y2: float,
             color: tuple[float, float, float] = BORDER, width: float = 0.6) -> None:
        self.commands += f"{_rgb(color)} RG {width:.1f} w {x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S\n"

    def new_page(self) -> None:
        if self.commands:
            self._finish_page()
        self.page_number += 1
        self.commands = ""
        self.rect(0, 770, PAGE_WIDTH, 72, NAVY)
        self.text(LEFT, 812, "BALL PEN MES", size=9, bold=True, color=(0.47, 0.86, 0.87))
        self.text(LEFT, 788, "Production report", size=19, bold=True, color=WHITE)
        self.text(390, 812, "HMI SNAPSHOT", size=8, bold=True, color=WHITE)
        self.text(390, 793, f"Generated  {self.generated_at}", size=7.5, color=(0.82, 0.88, 0.92))
        self.y = 748

    def _finish_page(self) -> None:
        self.line(LEFT, 39, RIGHT, 39)
        self.text(LEFT, 24, "Ball Pen MES  |  Production and traceability", size=7.5, color=MUTED)
        self.text(RIGHT - 44, 24, f"Page {self.page_number}", size=7.5, color=MUTED)
        self.pages.append(self.commands)

    def ensure(self, height: float) -> None:
        if self.y - height < BOTTOM:
            self.new_page()

    def section(self, title: str, subtitle: str | None = None) -> None:
        self.ensure(36 if subtitle else 25)
        self.y -= 4
        self.rect(LEFT, self.y - 3, 4, 15, TEAL)
        self.text(LEFT + 12, self.y, title.upper(), size=10, bold=True, color=NAVY)
        self.y -= 15
        if subtitle:
            self.text(LEFT + 12, self.y, subtitle, size=7.5, color=MUTED)
            self.y -= 12
        self.y -= 5

    def paragraph(self, value: object, *, indent: int = 0, size: float = 8.5,
                  color: tuple[float, float, float] = TEXT) -> None:
        value = _safe_text(value)
        width = max(30, int((CONTENT_WIDTH - indent) / (size * 0.49)))
        lines = textwrap.wrap(value, width=width) or [""]
        for part in lines:
            self.ensure(12)
            self.text(LEFT + indent, self.y, part, size=size, color=color)
            self.y -= 11

    def kpi_cards(self, cards: list[tuple[str, str, str, tuple[float, float, float]]]) -> None:
        gap = 9
        card_width = (CONTENT_WIDTH - gap * (len(cards) - 1)) / len(cards)
        height = 58
        self.ensure(height + 8)
        bottom = self.y - height
        for index, (label, value, note, accent) in enumerate(cards):
            x = LEFT + index * (card_width + gap)
            self.rect(x, bottom, card_width, height, PALE, stroke=BORDER)
            self.rect(x, bottom, 3, height, accent)
            self.text(x + 10, bottom + 43, label.upper(), size=6.8, bold=True, color=MUTED)
            self.text(x + 10, bottom + 24, value, size=15, bold=True, color=accent)
            self.text(x + 10, bottom + 9, note, size=6.8, color=MUTED)
        self.y = bottom - 12

    def progress_bar(self, label: str, produced: int, target: int, rejected: int, yield_pct: float) -> None:
        self.ensure(42)
        ratio = min(1.0, produced / target) if target else 0.0
        yield_color = GREEN if yield_pct >= 90 else AMBER if yield_pct >= 70 else RED
        self.text(LEFT, self.y, label, size=8, bold=True)
        self.text(LEFT + 300, self.y, f"{produced}/{target} shipped   {rejected} NG   {yield_pct:.1f}% yield", size=7.5, color=MUTED)
        self.y -= 10
        self.rect(LEFT, self.y - 5, CONTENT_WIDTH, 7, BORDER)
        if ratio:
            self.rect(LEFT, self.y - 5, CONTENT_WIDTH * ratio, 7, TEAL)
        # A small yield marker gives the quality result a second visual cue.
        self.rect(RIGHT - 4, self.y - 5, 4, 7, yield_color)
        self.y -= 17

    def table(self, headers: list[str], rows: list[list[object]], widths: list[float]) -> None:
        if not rows:
            self.paragraph("No records available.", indent=8, color=MUTED)
            self.y -= 4
            return

        def draw_header() -> None:
            header_height = 24
            self.ensure(header_height + 8)
            bottom = self.y - header_height
            self.rect(LEFT, bottom, sum(widths), header_height, NAVY)
            x = LEFT
            for label, width in zip(headers, widths):
                self.text(x + 5, bottom + 8, label, size=7, bold=True, color=WHITE)
                x += width
            self.y = bottom - 1

        draw_header()
        for row_index, row in enumerate(rows):
            cell_lines = []
            for value, width in zip(row, widths):
                limit = max(7, int((width - 10) / 4.0))
                cell_lines.append(textwrap.wrap(_safe_text(value), width=limit) or [""])
            row_height = max(22, max(len(lines) for lines in cell_lines) * 9 + 10)
            if self.y - row_height < BOTTOM:
                self.new_page()
                draw_header()
            bottom = self.y - row_height
            fill = WHITE if row_index % 2 == 0 else PALE
            self.rect(LEFT, bottom, sum(widths), row_height, fill)
            self.line(LEFT, bottom, LEFT + sum(widths), bottom)
            x = LEFT
            for lines, width in zip(cell_lines, widths):
                text_y = self.y - 13
                for part in lines:
                    self.text(x + 5, text_y, part, size=7.2, color=TEXT)
                    text_y -= 9
                x += width
            self.y = bottom
        self.y -= 10

    def finish(self) -> list[str]:
        self._finish_page()
        return self.pages


def _build_report_pages(report: dict) -> list[str]:
    layout = _ReportLayout(report["generated_at"])
    orders = report["work_orders"]
    produced = int(report["total_produced"])
    rejected = int(report["total_rejected"])
    target = int(report.get("total_target", sum(int(order["target"]) for order in orders)))
    yield_pct = float(report.get("overall_yield", 0))

    layout.section("Production at a glance", "Final production summary after all configured work orders have reached their targets.")
    layout.kpi_cards([
        ("Target", str(target), f"{len(orders)} configured order(s)", TEAL),
        ("Shipped", str(produced), f"{max(0, target - produced)} remaining", GREEN),
        ("Rejected", str(rejected), "NG items recorded", RED if rejected else MUTED),
        ("Yield", f"{yield_pct:.1f}%", "Accepted / inspected", GREEN if yield_pct >= 90 else AMBER if yield_pct >= 70 else RED),
    ])

    layout.table(
        ["HMI detail", "Snapshot"],
        [
            ["Line status", report["line_status"]],
            ["Active station", report["active_stage"]],
            ["Current order", report["current_order"]],
            ["Current order parts", report["current_parts"]],
            ["Current order progress", report["current_progress"]],
            ["Current order rejects / yield", f"{report['current_rejected']} / {report['current_yield']}"],
            ["Completed work orders", f"{report['completed_orders']} / {report['work_order_count']}"],
        ],
        [155, CONTENT_WIDTH - 155],
    )

    layout.section("Work-order performance", "Progress bars compare shipped quantity with each order target; the marker color indicates yield.")
    for order in orders:
        layout.progress_bar(
            f"#{order['number']}  {order['name']}",
            int(order["produced"]), int(order["target"]), int(order["rejected"]), float(order["yield"]),
        )
    layout.table(
        ["Order", "Name", "Target", "Shipped", "NG", "Left", "Yield", "Status"],
        [[
            order["number"], order["name"], order["target"], order["produced"],
            order["rejected"], max(0, int(order["target"]) - int(order["produced"])),
            f"{float(order['yield']):.1f}%", order["status"],
        ] for order in orders],
        [42, 90, 47, 52, 42, 47, 52, 135],
    )

    layout.section("Order specifications")
    layout.table(
        ["Order", "Name", "Quantity", "Configured parts"],
        [[order["number"], order["name"], order["target"], order["parts"]] for order in orders],
        [48, 112, 62, CONTENT_WIDTH - 222],
    )

    layout.section("Rejection log", "Each rejected component or pen shown in the HMI rejection log.")
    layout.table(
        ["Order", "Order name", "Item", "Station", "Reason"],
        [[row[0], row[1], row[2], row[3], row[4]] for row in report["rejections"]],
        [42, 95, 118, 106, CONTENT_WIDTH - 361],
    )

    layout.section("Pen genealogy and traceability", "Every shipped pen is followed by its recorded component variants, machines, quality, and timestamps.")
    if not report["genealogy"]:
        layout.paragraph("No completed pens are recorded yet.", indent=8, color=MUTED)
    for pen in report["genealogy"]:
        layout.paragraph(
            f"Pen #{pen['serial']}  |  {pen['order_name']} (Order #{pen['order_number']})  |  "
            f"{pen['pen_type']}  |  Quality: {pen['quality']}  |  Packaged: {pen['packaged']}  |  Shipped: {pen['timestamp']}",
            size=8, color=NAVY,
        )
        layout.table(
            ["Component", "Variant", "Machine", "Quality", "Timestamp"],
            [[item["name"], item["variant"], item["machine"], item["quality"], item["timestamp"]]
             for item in pen["components"]],
            [70, 112, 115, 62, CONTENT_WIDTH - 359],
        )

    return layout.finish()


def write_report(path: Path, report: dict) -> None:
    """Write a polished, multi-page MES PDF without third-party packages."""
    pages = _build_report_pages(report)
    objects: list[bytes] = [b""] * 5
    objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[3] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    objects[4] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"
    page_refs: list[str] = []

    for page in pages:
        page_id = len(objects)
        content_id = page_id + 1
        page_refs.append(f"{page_id} 0 R")
        stream = page.encode("ascii")
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_id} 0 R >>".encode("ascii")
        )
        objects.append(b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"endstream")

    objects[2] = f"<< /Type /Pages /Kids [{' '.join(page_refs)}] /Count {len(pages)} >>".encode("ascii")
    pdf = bytearray(b"%PDF-1.4\n%MES\n")
    offsets = [0] * len(objects)
    for object_id in range(1, len(objects)):
        offsets[object_id] = len(pdf)
        pdf.extend(f"{object_id} 0 obj\n".encode("ascii"))
        pdf.extend(objects[object_id])
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects)}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(f"trailer\n<< /Size {len(objects)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii"))
    Path(path).write_bytes(pdf)
