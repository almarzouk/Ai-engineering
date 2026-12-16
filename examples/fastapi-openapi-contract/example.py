from fastapi import FastAPI
from pydantic import BaseModel

class Document(BaseModel):
    id: int
    title: str

app = FastAPI()

@app.get("/documents/{identifier}", response_model=Document, operation_id="getDocument")
def detail(identifier: int) -> Document:
    return Document(id=identifier, title="Policy")

if __name__ == "__main__":
    operation = app.openapi()["paths"]["/documents/{identifier}"]["get"]
    field, = operation["parameters"]
    assert field["in"] == "path" and field["schema"]["type"] == "integer"
    assert operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    print(operation["operationId"], "200")
