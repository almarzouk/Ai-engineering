import csv
from io import StringIO

def sourced_rows(text: str, filename: str):
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    if next(reader, None) != ["invoice", "description"]:
        raise ValueError("Invalid invoice header")
    while True:
        start = reader.line_num + 1
        row = next(reader, None)
        if row is None:
            return
        if len(row) != 2 or not row[0]:
            raise ValueError(f"{filename}:{start}: invalid invoice row")
        end = reader.line_num
        yield {
            "invoice": row[0], "description": row[1],
            "source": {"file": filename, "start_line": start, "end_line": end},
        }

if __name__ == "__main__":
    text = 'invoice,description\nA-1,"Parts\nand labour"\nA-2,Delivery\n'
    first, second = sourced_rows(text, "export.csv")
    assert second["source"]["start_line"] == 4
    source = first["source"]
    print(first["invoice"], f"{source['start_line']}-{source['end_line']}")
