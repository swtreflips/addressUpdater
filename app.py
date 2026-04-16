"""PySide6 GUI for Ship To address replacement.

Flow:
  1. File dialog to pick a delivery-order PDF
  2. Small dialog to type the new 4-line address
  3. Auto-detects standard vs. edge case and dispatches
  4. Saves output as <input>_updated.pdf in the same folder
"""

import os
import sys

from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QVBoxLayout,
)

from pdf_updater import update_address


class AddressDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("New Ship To address")
        self.resize(360, 180)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Enter the new address (one line per row):"))

        self.text = QPlainTextEdit()
        self.text.setPlaceholderText(
            "Line Commerce\n"
            "4000 Union Pacific Ave\n"
            "Commerce, CA 90023\n"
            "United States"
        )
        layout.addWidget(self.text)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_lines(self):
        raw = self.text.toPlainText()
        return [line.strip() for line in raw.splitlines() if line.strip()]


def main():
    app = QApplication(sys.argv)

    # Step 1 — pick the input PDF
    pdf_path, _ = QFileDialog.getOpenFileName(
        None, "Select PDF to update", "", "PDF Files (*.pdf)"
    )
    if not pdf_path:
        return

    # Step 2 — get the new address
    dlg = AddressDialog()
    if dlg.exec() != QDialog.Accepted:
        return

    address_lines = dlg.get_lines()
    if not address_lines:
        QMessageBox.warning(None, "Empty address", "Please enter an address.")
        return

    # Step 3 — compute output path and run
    base, ext = os.path.splitext(pdf_path)
    output_path = f"{base}_updated{ext}"

    try:
        case = update_address(pdf_path, output_path, address_lines)
    except Exception as exc:
        QMessageBox.critical(None, "Error", str(exc))
        return

    QMessageBox.information(
        None,
        "Success",
        f"Saved to:\n{output_path}\n\nCase used: {case}",
    )


if __name__ == "__main__":
    main()
