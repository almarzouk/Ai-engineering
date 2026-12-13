from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI()

class DocumentInput(BaseModel):
    title: str = Field(min_length=1, max_length=80)

@app.post("/documents", status_code=201, response_model=DocumentInput)
def create_document(payload: DocumentInput) -> DocumentInput:
    return payload

if __name__ == "__main__":
    with TestClient(app) as client:
        response = client.post("/documents", json={"title": "Shipping terms"})
        assert response.json() == {"title": "Shipping terms"}
        assert client.post("/documents", json={"title": ""}).status_code == 422
        print(response.status_code)
