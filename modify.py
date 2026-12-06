from pathlib import Path

<<<<<<< HEAD
from excel import modify_xls

=======
from pdf import modify_pdf
from excel import modify_xls


>>>>>>> 2cb878d (Added re-written pdf modifier script)
# Path handling
BASE = Path(__file__).resolve().parent
input_folder = BASE / "in"
output_folder = BASE / "out"

modify_xls(input_folder, output_folder)
<<<<<<< HEAD
=======
modify_pdf(input_folder, output_folder)
>>>>>>> 2cb878d (Added re-written pdf modifier script)
