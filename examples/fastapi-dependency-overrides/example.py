from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

def document_title() -> str:
    return "original"

@app.get("/document")
def document(title: str = Depends(document_title)) -> dict:
    return {"title": title}

if __name__ == "__main__":
    app.dependency_overrides[document_title] = lambda: "synthetic"
    try:
        with TestClient(app) as client:
            replaced = client.get("/document").json()["title"]
    finally:
        app.dependency_overrides.pop(document_title)
    with TestClient(app) as client:
        original = client.get("/document").json()["title"]
    print(replaced, original)
