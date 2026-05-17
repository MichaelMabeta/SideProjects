import fitz  # PyMuPDF
import os

PDF_FILE = "flashCards.pdf"
OUTPUT_DIR = "flashCards_png"

os.makedirs(OUTPUT_DIR, exist_ok=True)

doc = fitz.open(PDF_FILE)

for page_index in range(len(doc)):
    page = doc.load_page(page_index)
    pix = page.get_pixmap(dpi=300)

    output_path = os.path.join(
        OUTPUT_DIR,
        f"flashCards_page_{page_index + 1}.png"
    )
    pix.save(output_path)
    print(f"Saved: {output_path}")

doc.close()

print("✅ Done")
