"""Server-side input validation shared by all routes."""
import math
import re
from datetime import date

from flask import request

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_INT = 2_147_483_647


class ApiError(Exception):
    def __init__(self, message, status=400, fields=None):
        super().__init__(message)
        self.message, self.status, self.fields = message, status, fields


def request_data():
    """Accept a JSON object or an ordinary HTML form."""
    if request.is_json:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ApiError("Request body must be a JSON object.")
        return data
    return request.form.to_dict()


def text(max_length=200):
    def check(value):
        if not isinstance(value, str):
            raise ValueError("must be text")
        value = value.strip()
        if len(value) > max_length:
            raise ValueError(f"must be at most {max_length} characters")
        if "\x00" in value:
            raise ValueError("contains an invalid character")
        return value
    return check


def email(value):
    value = text(254)(value).lower()
    if value and not EMAIL_RE.match(value):
        raise ValueError("must be a valid email address")
    return value


def iso_date(value):
    value = text(10)(value)
    if value:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("must be a date in YYYY-MM-DD format")
        date.fromisoformat(value)
    return value


def birth_date(value):
    value = iso_date(value)
    if value and not "1900-01-01" <= value <= date.today().isoformat():
        raise ValueError("must be between 1900-01-01 and today")
    return value


def choice(*options):
    def check(value):
        if value not in options:
            raise ValueError("must be one of: " + ", ".join(options))
        return value
    return check


def positive_int(value):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ValueError("must be a whole number")
    if isinstance(value, str) and not re.fullmatch(r"\s*\d{1,10}\s*", value):
        raise ValueError("must be a whole number")
    number = int(value)
    if not 0 < number <= MAX_INT:
        raise ValueError("must be a positive whole number")
    return number


def price(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError("must be a number")
    try:
        number = float(value)
    except (ValueError, OverflowError):
        raise ValueError("must be a number")
    if not math.isfinite(number) or not 0 <= number <= 10_000_000:
        raise ValueError("must be between 0 and 10000000")
    return round(number, 2)


def validate(data, rules, required=(), partial=False):
    """Return cleaned values for known fields, or raise ApiError listing every problem.

    Blank optional values become None. With partial=True only supplied fields are checked.
    """
    clean, errors = {}, {}
    for name, check in rules.items():
        if name not in data:
            if name in required and not partial:
                errors[name] = "is required"
            continue
        value = data[name]
        if value is not None and value != "":
            try:
                value = check(value)
            except ValueError as error:
                errors[name] = str(error)
                continue
        if value is None or value == "":
            if name in required:
                errors[name] = "is required"
                continue
            value = None
        clean[name] = value
    if errors:
        raise ApiError("Validation failed.", 400, errors)
    if partial and not clean:
        raise ApiError("No valid fields were supplied.")
    return clean


def like_pattern(term):
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def check_id(value):
    if not 0 < value <= MAX_INT:
        raise ApiError("Record not found.", 404)
    return value


def page_args():
    limit = request.args.get("limit", 50, type=int)
    offset = request.args.get("offset", 0, type=int)
    return max(1, min(limit, 200)), max(0, min(offset, MAX_INT))
