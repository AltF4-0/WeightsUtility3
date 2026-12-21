from pathlib import Path


def modify_pdf(input_folder: Path, output_folder: Path, input_file: Path | None = None) -> bool:
    """Returns True if a PDF was written, False if there was nothing to process."""
    import datetime
    import math

    from pypdf import PageObject, PdfWriter
    from pypdf.generic import DictionaryObject, NameObject, StreamObject

    # Constant strings
    PERMITTED_FORMATS = {".pdf"}
    PERMITTED_VARIETIES = {"KI", "KP"}
    NEW_STRING = "Weight (KG)"

    # Sorting order
    VARIETY_ORDER = ["KI", "KP"]
    PALLET_TYPE_ORDER = ["SLIDE", "PLAIN", "PINK"]

    # Text detection boxes
    ORDER_QTY_BOX = (260, 124, 480, 145)
    VARIETY_BOX = (200, 124, 250, 145)
    PALLET_TYPE_BOX = (198, 325, 305, 350)
    OLD_STRING_BOX = (321.8, 367, 430, 388)

    # Positions of new text
    COUNT_POS = (230, 260)
    WEIGHT_POS = (324, 375)

    # Font sizes
    COUNT_FONT_SIZE = 56
    WEIGHT_FONT_SIZE = 16

    if input_file is not None:
        pdf_latest = input_file
    else:
        pdf_all = [f for f in input_folder.iterdir() if f.suffix.lower() in PERMITTED_FORMATS]
        if not pdf_all:
            print("No PDF files found")
            return False
        pdf_latest = max(pdf_all, key=lambda f: f.stat().st_mtime)

    print(f"Modifying {pdf_latest.name}")

    # Load into pypdf (Writer)
    pdf_working = PdfWriter(clone_from=pdf_latest)

    # Return text found inside boxes on each page
    def get_text_in_box(page, box):
        x0, y0, x1, y1 = box
        found = []
        def visitor(text, cm, tm, font_dict, font_size):
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            if text.strip() and x0 <= round(x, 1) <= x1 and y0 <= round(y, 1) <= y1:
                found.append(text)
        page.extract_text(visitor_text=visitor)
        return "".join(found).strip()

    # Define font for later use
    font = pdf_working._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica-Bold"),
    }))

    # Define overlay helper
    def overlay_content(page, content):
        stream = StreamObject()
        stream.set_data(content.encode())
        overlay = PageObject.create_blank_page(None, page.mediabox.width, page.mediabox.height)
        overlay[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/FStamp"): font})
        })
        overlay[NameObject("/Contents")] = pdf_working._add_object(stream)
        page.merge_page(overlay)

    # Read variety box and mark pages for removal
    varieties = [get_text_in_box(page, VARIETY_BOX) for page in pdf_working.pages]
    pages_to_remove = [i for i, variety in enumerate(varieties) if variety not in PERMITTED_VARIETIES]

    # Filter out unwanted pages
    for i in reversed(pages_to_remove):
        pdf_working.remove_page(i)
    varieties = [variety for variety in varieties if variety in PERMITTED_VARIETIES]

    # Read pallet type of each remaining page
    pallet_types = [get_text_in_box(page, PALLET_TYPE_BOX) for page in pdf_working.pages]

    # Calculate number of pallets
    counts = []
    for i, page in enumerate(pdf_working.pages):
        qty = get_text_in_box(page, ORDER_QTY_BOX)
        try:
            count = max(1, math.ceil(int(qty.replace(",", "")) / 50))
        except ValueError:
            print(f"Page {i + 1}: couldn't read quantity {qty!r}, skipping")
            count = 0
        counts.append(count)

    # Cover "JOB #" text with a white box, add the new string and the pallet count
    x0, y0, x1, y1 = OLD_STRING_BOX
    new_text = NEW_STRING.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    for page, count in zip(pdf_working.pages, counts):
        content = (
            f"q 1 g {x0} {y0} {x1 - x0} {y1 - y0} re f Q "
            f"BT 0 g /FStamp {WEIGHT_FONT_SIZE} Tf {WEIGHT_POS[0]} {WEIGHT_POS[1]} Td ({new_text}) Tj ET"
        )
        if count:
            content += f" BT 0 g /FStamp {COUNT_FONT_SIZE} Tf {COUNT_POS[0]} {COUNT_POS[1]} Td ({count}) Tj ET"
        overlay_content(page, content)

    # Duplicate each page once per pallet, keeping its pallet type and variety for sorting
    pages_all = [
        (page, pallet, variety)
        for page, count, pallet, variety in zip(pdf_working.pages, counts, pallet_types, varieties)
        for _ in range(max(count, 1))
    ]

    # Sort by pallet type, then variety (stable, so original order is kept within each group)
    pages_sorted = sorted(
        pages_all,
        key=lambda p: (VARIETY_ORDER.index(p[2]), PALLET_TYPE_ORDER.index(p[1])),
    )

    # Build the final pdf
    pdf_final = PdfWriter()
    for page, _, _ in pages_sorted:
        pdf_final.add_page(page)

    # Save pdf
    date = datetime.datetime.now().strftime("%Y_%m_%d")
    output_title = f"Stickers_{date}.pdf"
    pdf_final.write(output_folder / output_title)
    print("EXIT PDF")
    return True
