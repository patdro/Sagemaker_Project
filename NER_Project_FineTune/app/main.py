from typing import List
from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForTokenClassification, pipeline
import os


MODEL_DIR = os.getenv("MODEL_DIR", "outputs/ner-bert-base/final")


app = FastAPI(title="NER Inference API", version="1.0")


tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
model = AutoModelForTokenClassification.from_pretrained(MODEL_DIR)
ner_pipe = pipeline("token-classification", model=model, tokenizer=tokenizer, aggregation_strategy="simple")

class NERRequest(BaseModel):
    text: str

class Entity(BaseModel):
    entity_group: str
    word: str
    score: float
    start: int
    end: int

class NERResponse(BaseModel):
    entities: List[Entity]

@app.get("/")
def root():
    return {"ok": True, "model": MODEL_DIR}

@app.post("/predict", response_model=NERResponse)
def predict(req: NERRequest):
    outputs = ner_pipe(req.text)
    ents = [
        {
            "entity_group": o["entity_group"],
            "word": o["word"],
            "score": float(o["score"]),
            "start": int(o["start"]),
            "end": int(o["end"]),
        }
        for o in outputs
    ]
    return {"entities": ents}

# To run: uvicorn app.main:app --host 0.0.0.0 --port 8000