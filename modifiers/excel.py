from pathlib import Path


def modify_xls(input_folder: Path, output_folder: Path, input_file: Path | None = None) -> bool:
    """Returns True if a spreadsheet was written, False if there was nothing to process."""
    import math
    from collections import Counter
    from datetime import datetime, timedelta

    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.page import PageMargins

    # Constants      A   B   C   D   E   F
    COLUMN_WIDTHS = [14, 14, 14, 15, 13, 24]

    ROWS_PER_PAGE = 49
    BOTTOM_OFFSET = 3
    FIRST_DATA_ROW = 2

    PERMITTED_VARIETY_STRINGS = ["Kikuyu - Fine Leaf", "Kings Pride"]
    PERMITTED_FORMATS = {".xls", ".xlsx", ".csv"}

    # Find latest spreadsheet file
    if input_file is not None:
        xls_latest = input_file
    else:
        xls_all = [f for f in input_folder.iterdir() if f.suffix.lower() in PERMITTED_FORMATS]
        if not xls_all:
            print("No spreadsheet files found")
            return False
        xls_latest = max(xls_all, key=lambda f: f.stat().st_mtime)
    print(f"Modifying {xls_latest.name}")

    # Copy values only into a fresh workbook (drops the export's leftover formatting)
    with open(xls_latest, "rb") as f:
        src = load_workbook(f, read_only=True, data_only=True).worksheets[0]
        wb = Workbook()
        ws = wb.worksheets[0]
        for row in src.iter_rows(values_only=True):
            ws.append(row)

    # Extract date from cell C3, then subtract one day
    date_raw = ws["C3"].value
    try:
        sheet_date = datetime.strptime(str(date_raw), "%d/%m/%y")
    except ValueError:
        raise ValueError(
            f"No valid date found in cell C3 (expected dd/mm/yy, found {date_raw!r})"
        ) from None
    date = (sheet_date - timedelta(days=1)).strftime("%d-%m-%y")
    print("Processing Date:", date)

    # Delete header rows
    ws.delete_rows(1, 8)

    # Delete blank spacer rows (from the bottom up)
    for row in range(ws.max_row, 0, -1):
        if all(c.value is None or str(c.value).strip() == "" for c in ws[row]):
            ws.delete_rows(row)

    # Delete any rows missing the 2 acceptable variety strings
    for row in range(ws.max_row, FIRST_DATA_ROW - 1, -1):
        del_na_value = str(ws.cell(row=row, column=2).value or "").strip().lower()
        if not any(s.lower() in del_na_value for s in PERMITTED_VARIETY_STRINGS):
            ws.delete_rows(row)

    # Delete unused columns
    ws.delete_cols(9) # TRANSPORT
    ws.delete_cols(6) # PAL QTY
    ws.delete_cols(5) # Est. KG's
    ws.delete_cols(3) # PAD LOC

    # Send order qty column to the right
    ws.move_range(f"C1:C{ws.max_row}", cols=ws.max_column - 2)
    ws.delete_cols(3)

    # Add pallet qty column
    col = {c.value: i for i, c in enumerate(ws[1], start=1)}
    size_c = ws.max_column + 1
    ws.cell(1, size_c, "PALLET QTY")

    # Change any rows with maxi roll type to also have maxi pallet type
    for r in range(2, ws.max_row + 1):
        if "maxi" in str(ws.cell(r, col["ROLL TYPE"]).value).lower():
            ws.cell(r, col["PALLET TYPE"], "MAXI")

    # Replace string "Kikuyu - Fine Leaf" with "Kikuyu"
    for cell in ws["B"]:
        if cell.value == "Kikuyu - Fine Leaf":
            cell.value = "Kikuyu"

    # Sort rows by variety and pallet type
    VARIETY_ORDER = ["Kikuyu", "Kings Pride"]
    TYPE_ORDER = ["SLIDE", "PLAIN", "PINK", "MAXI"]

    def sort_key(row):
        variety = str(row[col["TURF"] - 1]).strip()
        ptype = str(row[col["PALLET TYPE"] - 1]).strip().upper()
        return (
            VARIETY_ORDER.index(variety) if variety in VARIETY_ORDER else 99,
            TYPE_ORDER.index(ptype) if ptype in TYPE_ORDER else 99,
        )

    data = sorted(ws.iter_rows(min_row=2, values_only=True), key=sort_key)
    ws.delete_rows(2, ws.max_row)
    for i, row in enumerate(data, start=2):
        for j, v in enumerate(row, start=1):
            if v is not None:
                ws.cell(i, j, v)

    # Pallet logic for adding rows
    def split(qty, maxi):
        cap = 20 if maxi else 50
        pallets = []
        while qty > 0:
            if not maxi and 50 < qty < 60:
                return pallets + [40, qty - 40]
            pallets.append(min(qty, cap))
            qty -= cap
        return pallets

    # Add pallet rows and tally pallets in one pass (bottom-up)
    tally = Counter()

    for r in range(ws.max_row, 1, -1):
        qty = int(float(str(ws.cell(r, col["QTY"]).value or 0)))
        try:
            qty = int(float(str(ws.cell(r, col["QTY"]).value or 0).replace(",", "")))
        except ValueError:
            print(f"Row {r}: couldn't read quantity, treating as 0")
            qty = 0

        pallets = split(qty, "maxi" in str(ws.cell(r, col["ROLL TYPE"]).value).lower())

        turf = str(ws.cell(r, col["TURF"]).value).strip()
        ptype = str(ws.cell(r, col["PALLET TYPE"]).value).strip().upper()
        tally[(turf, ptype)] += len(pallets)

        if len(pallets) > 1:
            ws.insert_rows(r + 1, len(pallets) - 1)
        for i, p in enumerate(pallets):
            ws.cell(r + i, size_c, p)

    # Insert pallet totals block as the final rows of the last page
    TYPES = ("SLIDE", "TEMP", "PLAIN", "PINK", "MAXI")
    rows = [("TOTALS", *TYPES)] + [
        (v, *(tally[(v, t)] for t in TYPES)) for v in ("Kikuyu", "Kings Pride")
    ]
    page_end = math.ceil((ws.max_row + BOTTOM_OFFSET) / ROWS_PER_PAGE) * ROWS_PER_PAGE
    start = page_end - BOTTOM_OFFSET + 1
    for i, row in enumerate(rows):
        for c, val in enumerate(row, start=1):
            ws.cell(start + i, c, val)

    # Add "Weights" column
    ws["G1"].value = f"WEIGHTS {date}"

    # Insert a single space char in all cells in column G, so libreoffice calc prints the borders of blank rows
    for r in range(2, page_end + 1):
        if ws.cell(r, 7).value is None:
            ws.cell(r, 7, " ")

    # Delete roll type row
    ws.delete_cols(3)

    # Apply formatting to whole spreadsheet
    for row in ws.iter_rows(
        min_row=1,
        max_row=page_end,
        min_col=1,
        max_col=ws.max_column
    ):
        for cell in row:
            cell.border = Border(
                    left=Side(style="thin"),
                    right=Side(style="thin"),
                    top=Side(style="thin"),
                    bottom=Side(style="thin")
                )
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if cell.value not in (None, " "):
                cell.fill = PatternFill(start_color="DDDDDD", end_color="DDDDDD", fill_type="solid")
            if cell.value == "Kings Pride":
                cell.fill = PatternFill(start_color="9A9A9A", end_color="9A9A9A", fill_type="solid")

    # Darken header row and apply text formatting
    for cell in ws[1]:
        cell.fill = PatternFill(start_color="222222", end_color="222222", fill_type="solid")
        cell.font = Font(bold=True, color="FFFFFF")

    # Format maxi pallets to make them stand out
    for cell in ws["C"]:
        if cell.value == "MAXI":
            cell.fill = PatternFill(start_color="222222", end_color="222222", fill_type="solid")
            cell.font = Font(bold=True, color="FFFFFF")

    # Apply column widths
    for i, width in enumerate(COLUMN_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width

    # Force A4 page size
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT

    # Set page margins
    ws.page_margins = PageMargins(
        left=0.5,
        right=0.5,
        top=0.8,
        bottom=0.5,
        header=0.5,
        footer=0.5,
    )

    # Save spreadsheet
    output_title = f"WeightSheet_{date}.xlsx"
    wb.save(output_folder / output_title)
    print("EXIT EXCEL")
    return True
