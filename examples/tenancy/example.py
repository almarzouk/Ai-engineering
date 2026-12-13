from __future__ import annotations

documents = {
    ("office", "D-1"): "Office terms",
    ("warehouse", "D-1"): "Warehouse terms",
}

def read_document(tenant: str, document_id: str) -> str | None:
    return documents.get((tenant, document_id))

assert read_document("unknown", "D-1") is None
print(read_document("office", "D-1"))
