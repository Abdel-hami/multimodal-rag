from stores.processing.providers.PDFProcessor import PDFProcessor
from stores.processing.providers.ImageProcessor import ImageProcessor
from stores.processing.providers.TableProcessor import TableProcessor
from controllers.ProcessController import ProcessController
from tests.factories import multimodal_pdf, ocr_image, spreadsheet


def test_pdf_text_tables_and_real_tesseract_ocr(tmp_path):
    source = tmp_path / "mixed.pdf"
    source.write_bytes(multimodal_pdf())
    documents = PDFProcessor().load(str(source))
    kinds = {d.metadata["content_type"] for d in documents}
    assert {"pdf_text", "pdf_table", "pdf_image_ocr"} <= kinds
    assert any("ORCHID" in d.page_content.upper() for d in documents if d.metadata["content_type"] == "pdf_image_ocr")
    assert all(d.metadata["page"] == 1 for d in documents)
    chunks = ProcessController("701").process_file_content(documents, "mixed.pdf", 80, 10)
    assert chunks and all(len(c.page_content) <= 80 for c in chunks)
    assert all(c.metadata["file_id"] == "mixed.pdf" for c in chunks)
    assert {c.metadata["content_type"] for c in chunks} >= kinds


def test_image_and_spreadsheet_parsers(tmp_path):
    image = tmp_path / "scan.png"
    image.write_bytes(ocr_image())
    assert "ORCHID" in ImageProcessor().load(str(image))[0].page_content.upper()
    excel = tmp_path / "orders.xlsx"
    excel.write_bytes(spreadsheet())
    documents = TableProcessor().load(str(excel))
    assert documents[0].metadata["sheet"] == "Orders"
    assert "ORCHID" in documents[0].page_content and "42" in documents[0].page_content


def test_csv_and_tsv_keep_row_metadata(tmp_path):
    for extension, separator in [("csv", ","), ("tsv", "\t")]:
        source = tmp_path / f"orders.{extension}"
        source.write_text(f"Item{separator}Quantity\nORCHID{separator}42\n", encoding="utf-8")
        documents = TableProcessor().load(str(source))
        assert len(documents) == 1
        assert documents[0].metadata["row"] == 1
        assert "Quantity: 42" in documents[0].page_content
