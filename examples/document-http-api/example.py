from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Response
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sqlite-repository"))
from example import Documents

class DocumentInput(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")

class DocumentOutput(DocumentInput):
    id: str

def app_for(database: Path) -> FastAPI:
    app = FastAPI()
    store = Documents(database)

    @app.post("/documents", status_code=201, response_model=DocumentOutput)
    def create_document(payload: DocumentInput, response: Response) -> dict:
        identifier = uuid4().hex
        store.save(identifier, payload.title, payload.sha256)
        response.headers["Location"] = f"/documents/{identifier}"
        return {"id": identifier, **payload.model_dump()}

    @app.get("/documents/{identifier}", response_model=DocumentOutput)
    def read_document(identifier: str) -> dict:
        document = store.find(identifier)
        if document is None:
            raise HTTPException(status_code=404, detail="Document not found")
        return document

    return app

if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        path = Path(temp) / "documents.db"
        with TestClient(app_for(path)) as client:
            created = client.post("/documents", json={"title": "Policy", "sha256": "a" * 64})
            invalid = client.post("/documents", json={"title": "Policy", "sha256": "abc"})
            assert created.status_code == 201
            assert invalid.status_code == 422
        with TestClient(app_for(path)) as client:
            loaded = client.get(created.headers["Location"])
            missing = client.get("/documents/unknown")
            assert loaded.status_code == 200 and loaded.json() == created.json()
            assert missing.status_code == 404
        print(created.status_code, loaded.status_code, missing.status_code, invalid.status_code)
