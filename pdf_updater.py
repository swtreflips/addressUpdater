"""Core PDF address-replacement logic.

Unifies the two hardcoded scripts from ../updateAddress/ behind one entry
point (`update_address`) plus a case detector (`detect_case`).

Two handlers:
  - update_standard: existing address (or enough empty space) below "Ship To".
                     Redacts the block and writes the new address at the same spot.
  - update_edge:     table sits too close to "Ship To" to fit 4 lines.
                     Shifts the middle band of the page down 50pt and inserts
                     the new lines in the gap using show_pdf_page 3-band composition.

See ../updateAddress/CLAUDE.md for the coordinate-system and font conventions.
"""

import fitz          # PyMuPDF
import pdfplumber

# ── Layout constants (fitz top-left origin, y increases downward) ────────────
FONT_SIZE        = 10.0
X_START          = 36.0
SHIP_TO_BASELINE = 174.92   # pdfplumber "bottom" of the "Ship To" header line

# Detection: if the gap between Ship To and the table header is this small,
# we need the edge-case handler. Otherwise standard redact+insert is safe.
MIN_GAP_FOR_STANDARD = 40.0


# ── Case detection ───────────────────────────────────────────────────────────
def detect_case(pdf_path):
    """Return 'standard' or 'edge' for the given delivery-order PDF."""
    with pdfplumber.open(str(pdf_path)) as pdf:
        page = pdf.pages[0]
        words = page.extract_words()

        ship_to = next(
            (w for w in words if w["text"] == "Ship" and w["top"] < 300),
            None,
        )
        if ship_to is None:
            raise ValueError("Could not locate 'Ship To' label in PDF")
        ship_to_bottom = ship_to["bottom"]

        table_tops = [
            w["top"] for w in words
            if w["text"] in ("PO", "Order", "SKU") and w["top"] > ship_to_bottom + 2
        ]
        if not table_tops:
            return "standard"
        table_top = min(table_tops)

        # Also consider the gray table-header background rect, if present
        for r in page.rects:
            if not r.get("fill"):
                continue
            y0 = r["top"]
            if ship_to_bottom < y0 < table_top + 5:
                table_top = min(table_top, y0)

        gap = table_top - ship_to_bottom
        return "standard" if gap >= MIN_GAP_FOR_STANDARD else "edge"


# ── Standard handler (port of updateAddress/main.py) ─────────────────────────
def update_standard(input_path, output_path, address_lines):
    doc  = fitz.open(str(input_path))
    page = doc[0]

    # Permanently redact the old Ship To block
    page.add_redact_annot(fitz.Rect(30, 161, 220, 218), fill=(1, 1, 1))
    page.apply_redactions()

    # "Ship To" header — bold, dark gray
    page.insert_text(
        fitz.Point(X_START, SHIP_TO_BASELINE),
        "Ship To",
        fontname="hebo",
        fontsize=FONT_SIZE,
        color=(0.2, 0.2, 0.2),
    )

    # Address body lines — regular, black
    for i, line in enumerate(address_lines, start=1):
        page.insert_text(
            fitz.Point(X_START, SHIP_TO_BASELINE + FONT_SIZE * i),
            line,
            fontname="helv",
            fontsize=FONT_SIZE,
            color=(0.0, 0.0, 0.0),
        )

    doc.save(str(output_path), garbage=4, deflate=True)
    doc.close()


# ── Edge handler (port of updateAddress/main2.py) ────────────────────────────
def update_edge(input_path, output_path, address_lines):
    SPLIT_TOP    = 183
    SPLIT_BOTTOM = 380
    SHIFT        = 50

    src  = fitz.open(str(input_path))
    W, H = src[0].rect.width, src[0].rect.height

    out      = fitz.open()
    out_page = out.new_page(width=W, height=H)

    # Band 1 — top (Ship To + company header): unchanged
    top_rect = fitz.Rect(0, 0, W, SPLIT_TOP)
    out_page.show_pdf_page(top_rect, src, 0, clip=top_rect)

    # Band 2 — middle (table + signing block): shifted down SHIFT points
    mid_src = fitz.Rect(0, SPLIT_TOP,         W, SPLIT_BOTTOM)
    mid_dst = fitz.Rect(0, SPLIT_TOP + SHIFT, W, SPLIT_BOTTOM + SHIFT)
    out_page.show_pdf_page(mid_dst, src, 0, clip=mid_src)

    # Band 3 — bottom (footer / page #): unchanged
    bot_rect = fitz.Rect(0, SPLIT_BOTTOM, W, H)
    out_page.show_pdf_page(bot_rect, src, 0, clip=bot_rect)

    # New address lines in the gap just below the existing "Ship To"
    for i, line in enumerate(address_lines, start=1):
        out_page.insert_text(
            fitz.Point(X_START, SHIP_TO_BASELINE + FONT_SIZE * i),
            line,
            fontname="helv",
            fontsize=FONT_SIZE,
            color=(0.0, 0.0, 0.0),
        )

    out.save(str(output_path), garbage=4, deflate=True)
    out.close()
    src.close()


# ── Orchestrator ─────────────────────────────────────────────────────────────
def update_address(input_path, output_path, address_lines):
    """Detect which handler to use and run it. Returns the case name used."""
    case = detect_case(input_path)
    if case == "standard":
        update_standard(input_path, output_path, address_lines)
    else:
        update_edge(input_path, output_path, address_lines)
    return case
