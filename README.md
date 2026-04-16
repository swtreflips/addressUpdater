# Ship-To Address Updater

A small desktop tool that replaces the "Ship To" address block on delivery-order PDFs. Select a PDF, type the new address, and get an updated copy saved next to the original.

## Setup

1. Clone or download this repository.
2. Create the Conda environment (one-time):

   ```
   conda env create -f environment.yml
   ```

3. If the environment already exists and you need to update it:

   ```
   conda env update -f environment.yml --prune
   ```

## Usage

**Option A** — double-click `launch.vbs` (activates the environment with no CMD window).

**Option B** — from a terminal:

```
conda activate invoices
python app.py
```

1. A file picker opens — select the delivery-order PDF.
2. Enter the new 4-line Ship-To address (company, street, city/state/zip, country).
3. The updated PDF is saved as `<original-name>_updated.pdf` in the same folder.

## How it works

The tool inspects the PDF to decide between two strategies:

- **Standard case** — enough space exists below the "Ship To" header. The old address is redacted and the new one is written in place.
- **Edge case** — the table sits too close to the header. The page is split into three bands; the middle band is shifted down to make room for the new address.
