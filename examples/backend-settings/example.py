from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from fastapi import FastAPI
from fastapi.testclient import TestClient

@dataclass(frozen=True)
class Settings:
    database: Path
    page_size: int

def load_settings(values: Mapping[str, str]) -> Settings:
    filename = values.get("HUB_DATABASE", "documents.db").strip()
    if not filename:
        raise ValueError("HUB_DATABASE must be a non-empty path")
    try:
        page_size = int(values.get("HUB_PAGE_SIZE", "20"))
    except ValueError as error:
        raise ValueError("HUB_PAGE_SIZE must be an integer") from error
    if not 1 <= page_size <= 100:
        raise ValueError("HUB_PAGE_SIZE must be between 1 and 100")
    return Settings(Path(filename), page_size)

def create_app(settings: Settings) -> FastAPI:
    app = FastAPI()

    @app.get("/limits")
    def limits() -> dict:
        return {"page_size": settings.page_size}

    return app

if __name__ == "__main__":
    settings = load_settings({"HUB_PAGE_SIZE": "3", "HUB_DATABASE": "test.db"})
    assert settings.database == Path("test.db")
    assert load_settings({}).page_size == 20
    try:
        load_settings({"HUB_PAGE_SIZE": "0"})
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid setting accepted")
    with TestClient(create_app(settings)) as client:
        response = client.get("/limits")
        print(response.json()["page_size"], response.status_code)
