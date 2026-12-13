DOCUMENTS = {"D-1": {"title": "Shipping terms"}}

def get_document(document_id: str) -> tuple[int, dict]:
    document = DOCUMENTS.get(document_id)
    if document is None:
        return 404, {"detail": "Document not found"}
    return 200, document

assert get_document("D-1")[0] == 200
print(get_document("D-2")[0])
