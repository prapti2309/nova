import io
import pytest
from pypdf import PdfWriter

from app.core.config import get_settings
from app.services.document_service import MalwareScanError, chunk_pages, extract_pages, scan_bytes


def _blank_pdf(num_pages: int) -> bytes:
    w = PdfWriter()
    for _ in range(num_pages):
        w.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def test_pdf_limits_corrupted_and_empty():
    # Empty/image-only PDF rejected
    with pytest.raises(ValueError, match="no extractable text"):
        extract_pages(".pdf", _blank_pdf(1))

    # Over 100-page PDF limit rejected
    with pytest.raises(ValueError, match="100-page limit"):
        extract_pages(".pdf", _blank_pdf(101))

    # Corrupted PDF rejected
    with pytest.raises(ValueError, match="corrupted"):
        extract_pages(".pdf", b"%PDF-1.4 corrupted-bytes")


def test_chunk_pages_preserves_page_metadata():
    pages = [(1, "alpha beta gamma"), (2, "delta epsilon zeta")]
    chunks = chunk_pages(pages, chunk_size=2, overlap=0)
    assert chunks[0][0] == 1
    assert chunks[-1][0] == 2


def test_malware_scanner_modes(monkeypatch):
    s = get_settings()
    # Dev mode skipped
    monkeypatch.setattr(s, "malware_scan_enabled", False)
    assert scan_bytes(b"hello") == "skipped"

    # Mandatory scan fails closed when no scanner daemon is configured
    monkeypatch.setattr(s, "malware_scan_enabled", True)
    with pytest.raises(MalwareScanError) as exc:
        scan_bytes(b"hello")
    assert exc.value.status_code == "scanner_unavailable"
