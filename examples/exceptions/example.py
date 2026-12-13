class InvalidDocumentCount(ValueError):
    pass

def parse_count(value: str) -> int:
    try:
        count = int(value)
    except ValueError as error:
        raise InvalidDocumentCount("Document count must be an integer") from error
    if count < 0:
        raise InvalidDocumentCount("Document count cannot be negative")
    return count

assert parse_count("7") == 7
try:
    parse_count("seven")
except InvalidDocumentCount as error:
    print(error)
