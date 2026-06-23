"""
PDF extractor — routes a PDF to the right pipeline stage.

Text-based PDFs (lab reports exported from a system) → returns extracted text
Scanned PDFs (photographed pages, no selectable text) → returns page images

A page is considered "scanned" if fewer than 80 characters of real text
are extractable from it. Both outputs can be non-empty when a PDF has a
mix of typed and scanned pages.
"""
from pathlib import Path
import tempfile

MIN_TEXT_CHARS = 80   # below this per page → treat as scanned


def extract_pdf(pdf_path: str | Path, tmp_dir: str | Path | None = None) -> tuple[str, list[Path]]:
    """
    Process a PDF file.

    Args:
        pdf_path: Path to the PDF.
        tmp_dir:  Directory for rendered page images. A new temp dir is created
                  if not supplied; the caller is responsible for cleanup.

    Returns:
        (text, image_paths)
          text        – concatenated text from all text-based pages
          image_paths – PNG files rendered from scanned/image-only pages
    """
    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise ImportError(
            "PyMuPDF is required for PDF support. Run: pip install pymupdf"
        )

    pdf_path = Path(pdf_path)
    if tmp_dir is None:
        tmp_dir = Path(tempfile.mkdtemp())
    tmp_dir = Path(tmp_dir)

    doc = fitz.open(str(pdf_path))
    text_parts: list[str] = []
    image_paths: list[Path] = []

    for page_num, page in enumerate(doc, start=1):
        raw_text = page.get_text().strip()

        if len(raw_text) >= MIN_TEXT_CHARS:
            # Text-based page — send to text parser
            text_parts.append(f"[PDF page {page_num}]\n{raw_text}")
        else:
            # Scanned or image-only page — render and send to vision model
            # 2× zoom gives ~144 dpi which is sufficient for the vision model
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            img_path = tmp_dir / f"{pdf_path.stem}_page{page_num}.png"
            pix.save(str(img_path))
            image_paths.append(img_path)

    doc.close()
    return "\n\n".join(text_parts), image_paths
