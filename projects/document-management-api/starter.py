"""Starter model boundary for the document management lab."""
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="Document Management Lab Starter")


class DocumentInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)


@app.post("/documents/preview")
def preview(document: DocumentInput):
    return document.model_dump()
