import math
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

MODEL = "gemini-embedding-001"
DIM = 768


def _normalize(v: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in v))
    return [x / norm for x in v]


def embed_texts(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    vectors: list[list[float]] = []
    for i in range(0, len(texts), 50):
        batch = texts[i:i + 50]
        result = client.models.embed_content(
            model=MODEL,
            contents=batch, # type: ignore
            config=types.EmbedContentConfig(
                task_type=task_type,
                output_dimensionality=DIM,
            ),
        )
        for e in result.embeddings or []:
            if e.values is None:
                raise ValueError("Gemini returned empty vector")
            vectors.append(_normalize(list(e.values)))
    return vectors


def embed_query(question: str) -> list[float]:
    return embed_texts([question], task_type="RETRIEVAL_QUERY")[0]