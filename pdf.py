def modify_pdf(input_folder, output_folder):

    import datetime
    import math

    import pymupdf

    # Constants
    ALLOWED_FORMATS = {".pdf",}

    PERMITTED_VARIETIES = {"KI", "KP"}

    ORDER_QTY_BOX = pymupdf.Rect(375, 220, 480, 320)
    VARIETY_BOX = pymupdf.Rect(250, 220, 330, 320)
    NUM_PALLETS_BOX = pymupdf.Rect(205, 100, 305, 200)
    NEW_STRING_BOX = pymupdf.Rect(323, 26, 423, 76)

    NUM_PALLETS_FONT_SIZE = 56
    NEW_STRING_FONT_SIZE = 16

    OLD_STRING = "JOB #"
    NEW_STRING = "Weight (KG)"

    # Find latest pdf
    pdf_all = [f for f in input_folder.iterdir() if f.suffix.lower() in ALLOWED_FORMATS]
    pdf_latest = max(pdf_all, key=lambda f: f.stat().st_mtime)
    print(f"Modifying {pdf_latest.name}")

    if not pdf_all:
        print("No PDFs found"); return

    # Load into pymupdf
    with pymupdf.open(pdf_latest) as pdf_working:

        # Detect variety
        variety = [str(page.get_text("text", clip=VARIETY_BOX)).strip() for page in pdf_working]

        # Purge non-permitted pages
        keep = [i for i, v in enumerate(variety) if v in PERMITTED_VARIETIES]
        pdf_working.select(keep)

        # Detect order quantity
        order_qty_values = [str(page.get_text("text", clip=ORDER_QTY_BOX)).strip() for page in pdf_working]

        # Calculate pallet totals for each page, remembering how many copies it needs
        counts = []
        for page, qty in zip(pdf_working.pages(), order_qty_values):
            try:
                count = max(1, math.ceil(int(qty.replace(",", "")) / 50))
            except ValueError:
                print(f"Page {page.number + 1}: couldn't read quantity {qty!r}, skipping")
                counts.append(0)
                continue
            counts.append(count)

            # Redact old string
            for rect in page.search_for(OLD_STRING):
                page.add_redact_annot(rect, fill=(1, 1, 1))
            page.apply_redactions(images=0)

            # Insert pallet count and new string
            page.insert_textbox(
                NUM_PALLETS_BOX,
                str(count),
                fontsize=NUM_PALLETS_FONT_SIZE,
                fontname="helv",
                color=(0, 0, 0),
                align=pymupdf.TEXT_ALIGN_CENTER,
            )
            page.insert_textbox(
                NEW_STRING_BOX,
                NEW_STRING,
                fontsize=NEW_STRING_FONT_SIZE,
                fontname="helv",
                color=(0, 0, 0),
            )

        # Duplicate each page according to "count"
        copies = [i for i, c in enumerate(counts) for _ in range(c)]
        pdf_working.select(copies)

        # Save pdf
        date = datetime.datetime.now().strftime("%Y_%m_%d")
        output_title = f"Stickers_{date}.pdf"
        pdf_working.save(output_folder / output_title, garbage=4, deflate=True)
        print("Done!")
