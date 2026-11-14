"""Small dependency-free PDF writer for MES production reports."""

from __future__ import annotations

import textwrap
import unicodedata
from pathlib import Path


PAGE_WIDTH = 595
PAGE_HEIGHT = 842
LEFT = 44
CONTENT_BOTTOM = 52


def _safe_text(value: object) -> str:
    text = str(value).replace("–", "-").replace("—", "-").replace("✓", "OK")
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def _escape_pdf(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _text_command(x: int, y: int, value: str, *, size: int = 9,
                  font: str = "F1", color: str = "0.12 0.17 0.23") -> str:
    return f"BT /{font} {size} Tf {color} rg 1 0 0 1 {x} {y} Tm ({_escape_pdf(value)}) Tj ET\n"


def write_report(path: Path, report: dict) -> None:
    """Write the supplied MES snapshot as a paginated, text-based PDF."""
    path = Path(path)
    pages: list[str] = []
    commands = ""
    y = 0
    page_number = 0

    def start_page() -> None:
        nonlocal commands, y, page_number
        if commands:
            commands += f"0.75 0.79 0.84 RG 44 38 m 551 38 l S\n"
            commands += _text_command(44, 23, "Ball Pen MES - Production Report", size=8, color="0.35 0.40 0.47")
            commands += _text_command(510, 23, f"Page {page_number}", size=8, color="0.35 0.40 0.47")
            pages.append(commands)
        page_number += 1
        commands = "0.05 0.11 0.17 rg 0 770 595 72 re f\n"
        commands += _text_command(44, 811, "Ball Pen MES Production Report", size=18, font="F2", color="1 1 1")
        commands += _text_command(44, 788, _safe_text(f"Generated: {report['generated_at']}"), size=9, color="0.78 0.87 0.92")
        y = 750

    def add_line(text: object, *, kind: str = "body") -> None:
        nonlocal commands, y
        value = _safe_text(text)
        if kind == "section":
            y -= 8
            if y < CONTENT_BOTTOM + 22:
                start_page()
            commands += f"0.00 0.58 0.70 rg {LEFT} {y - 4} 4 17 re f\n"
            commands += _text_command(LEFT + 12, y, value, size=12, font="F2", color="0.02 0.27 0.35")
            y -= 18
            return
        if kind == "subheading":
            lines = textwrap.wrap(value, width=88) or [""]
            for part in lines:
                if y < CONTENT_BOTTOM + 12:
                    start_page()
                commands += _text_command(LEFT, y, part, size=9, font="F2", color="0.12 0.17 0.23")
                y -= 13
            return
        lines = textwrap.wrap(value, width=96, subsequent_indent="    ") or [""]
        for part in lines:
            if y < CONTENT_BOTTOM + 12:
                start_page()
            commands += _text_command(LEFT, y, part, size=8, color="0.18 0.22 0.28")
            y -= 11

    start_page()
    add_line("CURRENT HMI STATUS", kind="section")
    add_line(f"Production line status: {report['line_status']}")
    add_line(f"Active pipeline station: {report['active_stage']}")
    add_line(f"Current order: {report['current_order']}")
    add_line(f"Current order parts: {report['current_parts']}")
    add_line(f"Current order progress: {report['current_progress']}")
    add_line(f"Current order rejected: {report['current_rejected']}")
    add_line(f"Current order yield: {report['current_yield']}")
    add_line(f"Next queued order: {report['next_order']}")
    add_line(f"Queue summary: {report['queue_summary']}")
    add_line(f"Overall produced: {report['total_produced']}    Overall rejected: {report['total_rejected']}    Overall yield: {report['overall_yield']}")

    add_line("CONFIGURED WORK ORDERS", kind="section")
    if not report["work_orders"]:
        add_line("No work orders are configured.")
    for order in report["work_orders"]:
        add_line(f"Order #{order['number']} - {order['name']}", kind="subheading")
        add_line(f"Status: {order['status']} | Target: {order['target']} | Produced: {order['produced']} | Rejected: {order['rejected']} | Yield: {order['yield']}%")
        add_line(f"Parts: {order['parts']}")

    add_line("PENDING QUEUE", kind="section")
    if report["pending_orders"]:
        for order in report["pending_orders"]:
            add_line(f"Order #{order['number']} - {order['name']} | Target: {order['quantity']} | Parts: {order['parts']}")
    else:
        add_line("No pending work orders.")

    add_line("REJECTION LOG", kind="section")
    if report["rejections"]:
        for row in report["rejections"]:
            add_line(f"Order #{row[0]} | {row[1]} | Item: {row[2]} | Station: {row[3]} | Reason: {row[4]}")
    else:
        add_line("No rejected items are recorded.")

    add_line("PEN GENEALOGY AND TRACEABILITY", kind="section")
    if report["genealogy"]:
        for pen in report["genealogy"]:
            add_line(f"Pen #{pen['serial']} - {pen['order_name']} (Order #{pen['order_number']}) | Type: {pen['pen_type']} | Packaged: {pen['packaged']} | Shipped: {pen['timestamp']}", kind="subheading")
            if pen["components"]:
                for component in pen["components"]:
                    add_line(f"{component['name']}: Variant {component['variant']} | Machine {component['machine']} | Time {component['timestamp']}")
            else:
                add_line("No component trace is recorded for this pen.")
    else:
        add_line("No completed pens are recorded yet.")

    commands += f"0.75 0.79 0.84 RG 44 38 m 551 38 l S\n"
    commands += _text_command(44, 23, "Ball Pen MES - Production Report", size=8, color="0.35 0.40 0.47")
    commands += _text_command(510, 23, f"Page {page_number}", size=8, color="0.35 0.40 0.47")
    pages.append(commands)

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
    pdf.extend(
        f"trailer\n<< /Size {len(objects)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    path.write_bytes(pdf)
