def modify_pdf(input_folder, output_folder):
    import datetime
    import math

    from pypdf import PageObject, PdfWriter
    from pypdf.generic import DictionaryObject, NameObject, StreamObject

    # Constant strings
    PERMITTED_FORMATS = {".pdf"}
    PERMITTED_VARIETIES = {"KI", "KP"}
    NEW_STRING = "Weight (KG)"

    # Text detection boxes
    ORDER_QTY_BOX = (260, 124, 480, 145)
    VARIETY_BOX = (200, 124, 250, 145)
    OLD_STRING_BOX = (321.8, 367, 430, 388)

    # Positions of new text
    COUNT_POS = (230, 260)
    WEIGHT_POS = (324, 375)

    # Font sizes
    COUNT_FONT_SIZE = 56
    WEIGHT_FONT_SIZE = 16

    # Find latest pdf
    pdf_all = [f for f in input_folder.iterdir() if f.suffix.lower() in PERMITTED_FORMATS]
    if not pdf_all:
        print("No PDFs found")
        return

    pdf_latest = max(pdf_all, key=lambda f: f.stat().st_mtime)
    print(f"Modifying {pdf_latest.name}")

    # Load into pypdf (Writer)
    pdf_working = PdfWriter(clone_from=pdf_latest)

    # Detect text in areas on the pages for variety and order quantity
    def get_text_in_box(page, box):
        x0, y0, x1, y1 = box
        found = []

        def visitor(text, cm, tm, font_dict, font_size):
            if not text.strip():
                return
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            if x0 <= x <= x1 and y0 <= y <= y1:
                found.append((round(x, 1), round(y, 1), text))
        page.extract_text(visitor_text=visitor)
        return found

    def joined(hits):
        return "".join(t for _, _, t in hits).strip()

    # Mark pages without a permitted variety for removal
    pages_to_remove = []
    for i, page in enumerate(pdf_working.pages):
        variety_hits = get_text_in_box(page, VARIETY_BOX)
        if joined(variety_hits) not in PERMITTED_VARIETIES:
            pages_to_remove.append(i)

    # Filter out unwanted pages
    for i in reversed(pages_to_remove):
        pdf_working.remove_page(i)

    # Calculate number of pallets
    counts = []
    for i, page in enumerate(pdf_working.pages):
        qty = joined(get_text_in_box(page, ORDER_QTY_BOX))
        try:
            count = max(1, math.ceil(int(qty.replace(",", "")) / 50))
        except ValueError:
            print(f"Page {i + 1}: couldn't read quantity {qty!r}, skipping")
            counts.append(0)
            continue
        counts.append(count)

    # Insert pallet count as text on each page
    font = pdf_working._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica-Bold"),
    }))
    for page, count in zip(pdf_working.pages, counts):
        if not count:
            continue
        stream = StreamObject()
        stream.set_data(
            f"BT /FStamp {COUNT_FONT_SIZE} Tf {COUNT_POS[0]} {COUNT_POS[1]} Td ({count}) Tj ET".encode()
        )
        overlay = PageObject.create_blank_page(None, page.mediabox.width, page.mediabox.height)
        overlay[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/FStamp"): font})
        })
        overlay[NameObject("/Contents")] = pdf_working._add_object(stream)
        page.merge_page(overlay)

    # Cover "JOB #" text with a white box, then add the new string
    x0, y0, x1, y1 = OLD_STRING_BOX
    new_text = NEW_STRING.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    for page in pdf_working.pages:
        stream = StreamObject()
        stream.set_data(
            f"q 1 g {x0} {y0} {x1 - x0} {y1 - y0} re f Q "
            f"BT 0 g /FStamp {WEIGHT_FONT_SIZE} Tf {WEIGHT_POS[0]} {WEIGHT_POS[1]} Td ({new_text}) Tj ET".encode()
        )
        overlay = PageObject.create_blank_page(None, page.mediabox.width, page.mediabox.height)
        overlay[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/FStamp"): font})
        })
        overlay[NameObject("/Contents")] = pdf_working._add_object(stream)
        page.merge_page(overlay)

    # Duplicate each page once per pallet
    pdf_duplicated = PdfWriter()
    for page, count in zip(pdf_working.pages, counts):
        for _ in range(max(count, 1)):
            pdf_duplicated.add_page(page)
    pdf_working = pdf_duplicated

    # Save pdf
    date = datetime.datetime.now().strftime("%Y_%m_%d")
    output_title = f"Stickers_{date}.pdf"
    pdf_working.write(output_folder / output_title)
    print("Done!")
