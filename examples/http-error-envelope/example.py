from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

class DocumentNotFound(Exception):
    pass

def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={
        "error": {"code": code, "message": message},
    })

app = FastAPI()

@app.exception_handler(DocumentNotFound)
async def missing_document(request: Request, error: DocumentNotFound) -> JSONResponse:
    return error_response(404, "document_not_found", "Document not found")

@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
    return error_response(422, "invalid_request", "Check request fields")

@app.get("/documents/{identifier}")
def get_document(identifier: int) -> dict:
    if identifier != 1:
        raise DocumentNotFound()
    return {"id": identifier, "title": "Shipping terms"}

if __name__ == "__main__":
    with TestClient(app) as client:
        assert client.get("/documents/1").json()["title"] == "Shipping terms"
        missing = client.get("/documents/2")
        invalid = client.get("/documents/not-a-number")
        assert missing.status_code == 404 and invalid.status_code == 422
        assert set(invalid.json()["error"]) == {"code", "message"}
        print(missing.json()["error"]["code"], invalid.json()["error"]["code"])
