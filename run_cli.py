from pathlib import Path

from modifiers.excel import modify_xls
from modifiers.pdf import modify_pdf

# Path handling
BASE = Path(__file__).resolve().parent
input_folder = BASE / "in"
output_folder = BASE / "out"

if not input_folder.is_dir():
    raise SystemExit(f"Input folder not found: {input_folder}")
output_folder.mkdir(exist_ok=True)

failed = False
for modify in (modify_pdf, modify_xls):  # a failed job must not stop the other
    try:
        modify(input_folder=input_folder, output_folder=output_folder)
    except Exception as e:  # noqa: BLE001
        print(f"ERROR in {modify.__name__}: {type(e).__name__}: {e}")
        failed = True

raise SystemExit(1 if failed else 0)
