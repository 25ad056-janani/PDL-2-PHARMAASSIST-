"""Safe storage of prescription uploads."""
import uuid
from pathlib import Path

from flask import current_app
from werkzeug.utils import secure_filename

from services.validation import ApiError

SIGNATURES = {"png": b"\x89PNG\r\n\x1a\n", "jpg": b"\xff\xd8\xff",
              "jpeg": b"\xff\xd8\xff", "pdf": b"%PDF-"}


def save_prescription_upload(file):
    """Check extension and file signature, store under a random name, return that name."""
    if file is None or not file.filename:
        raise ApiError("A file is required in the 'file' field.")
    name = secure_filename(file.filename)
    extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if extension not in current_app.config["ALLOWED_UPLOAD_EXTENSIONS"]:
        raise ApiError("Only PNG, JPG and PDF files are allowed.")
    start = file.stream.read(8)
    file.stream.seek(0)
    if not start.startswith(SIGNATURES[extension]):
        raise ApiError("The file content does not match its extension.")
    stored = f"{uuid.uuid4().hex}.{extension}"
    file.save(upload_path(stored))
    return stored


def upload_path(filename):
    return Path(current_app.config["UPLOAD_FOLDER"]) / secure_filename(filename)


def delete_upload(filename):
    if filename:
        upload_path(filename).unlink(missing_ok=True)
