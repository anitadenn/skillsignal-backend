from io import BytesIO

import pdfplumber
from pdfminer.pdfdocument import PDFPasswordIncorrect
from pdfminer.pdfparser import PDFSyntaxError


MAX_RESUME_SIZE = 10 * 1024 * 1024


class ResumeTooLargeError(ValueError):
    pass


class InvalidResumeError(ValueError):
    pass


def parse_resume(contents: bytes) -> str:
    if len(contents) > MAX_RESUME_SIZE:
        raise ResumeTooLargeError("Resume must be 10 MB or smaller.")
    if not contents.startswith(b"%PDF-"):
        raise InvalidResumeError("Please upload a valid PDF resume.")

    text = ""
    try:
        with pdfplumber.open(BytesIO(contents)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + " "
    except (PDFSyntaxError, PDFPasswordIncorrect) as exc:
        raise InvalidResumeError("This PDF could not be read. Try exporting it again.") from exc

    return text.lower()