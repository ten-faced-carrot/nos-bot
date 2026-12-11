import json
from pathlib import Path

_DATA = Path(__file__).parent / "data" / "stopwords-iso.json"

with _DATA.open(encoding="utf-8") as f:
    _STOPWORDS = json.load(f)


def stopwords(language: str) -> set[str]:
    return set(_STOPWORDS[language])
