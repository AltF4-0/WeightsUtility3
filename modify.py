from pathlib import Path

from pdf import modify_pdf
from excel import modify_xls

# Path handling
BASE = Path(__file__).resolve().parent
input_folder = BASE / "in"
output_folder = BASE / "out"

modify_xls(input_folder, output_folder)
modify_pdf(input_folder, output_folder)
