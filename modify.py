from pathlib import Path

from excel import modify_xls
from pdf import modify_pdf

# Path handling
BASE = Path(__file__).resolve().parent
input_folder = BASE / "in"
output_folder = BASE / "out"

if not input_folder.is_dir():
    raise SystemExit(f"Input folder not found: {input_folder}")
output_folder.mkdir(exist_ok=True)

modify_pdf(input_folder=input_folder, output_folder=output_folder)
modify_xls(input_folder=input_folder, output_folder=output_folder)
