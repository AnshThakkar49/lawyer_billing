"""Show and print exactly the pages of the PDF."""
import base64
import io

import pypdfium2 as pdfium


def pdf_pages(pdf: bytes) -> list[bytes]:
    doc = pdfium.PdfDocument(pdf)
    pages = []
    for page in doc:
        buf = io.BytesIO()
        page.render(scale=200 / 72).to_pil().save(buf, format="PNG")
        pages.append(buf.getvalue())
    doc.close()
    return pages


def print_button_html(pages: list[bytes]) -> str:
    images = "".join(f'<img src="data:image/png;base64,{base64.b64encode(p).decode()}">' for p in pages)
    return f"""<!doctype html><html><head><style>
      body {{ margin: 0; }}
      button {{ width: 100%; height: 40px; border: 1px solid #c9c9d1; border-radius: 8px;
               background: #fff; font: 16px sans-serif; cursor: pointer; }}
      img {{ display: none; }}
      @page {{ size: A4; margin: 0; }}
      @media print {{
        button {{ display: none; }}
        img {{ display: block; width: 100%; page-break-after: always; }}
        img:last-child {{ page-break-after: auto; }}
      }}
    </style></head><body>
    <button onclick="window.focus(); window.print()">Print</button>{images}
    </body></html>"""
