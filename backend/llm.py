# backend/llm.py
import re
from sentence_transformers import SentenceTransformer
from typing import Dict, Any, List
from backend.normalizer import norm_list
from pydantic import BaseModel, ValidationError
import torch


# Überprüfe das verfügbare Gerät (CPU, CUDA oder MPS)
if torch.cuda.is_available():
    device = "cuda"
elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
    device = "mps"
else:
    device = "cpu"

# Initialisiere das Modell explizit auf dem verfügbaren Gerät
try:
    model = SentenceTransformer("all-MiniLM-L6-v2", device=device)
    print(f"SentenceTransformer erfolgreich auf {device} geladen.")
except Exception as e:
    print(f"Fehler beim Laden des SentenceTransformer-Modells: {e}")
    print("Falle auf CPU zurück.")
    model = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")


class ParsedRequirements(BaseModel):
    team_size: int
    required_roles: list[str]
    must_have: list[str]
    should_have: list[str]
    nice_to_have: list[str]
    goal: str

def parse_requirements(text: str) -> Dict[str, Any]:
    # 1. Versuch: LLM (hier als Platzhalter, kann später ersetzt werden)
    try:
        # Hier könnte ein echter LLM-Call stehen, z.B. OpenAI, HuggingFace etc.
        # llm_result = call_llm(text)
        # parsed = ParsedRequirements.parse_obj(llm_result)
        # return parsed.dict()
        pass  # LLM-Stub, wird übersprungen
    except Exception:
        pass  # Fallback bei LLM-Fehler

    # 2. Fallback: Regex/Heuristik
    team_size = 4
    required_roles = []
    must_have = []
    should_have = []
    nice_to_have = []
    goal = ""

    # Teamgröße
    m = re.search(r"(?:team|größe|size)[^\d]*(\d+)", text, re.I)
    if m:
        team_size = int(m.group(1))

    # Rollen
    roles = re.findall(r"(projektleiter|project lead|data scientist|ml engineer|backend|frontend|pm)", text, re.I)
    required_roles = norm_list(roles)

    # Must-Have Skills
    musts = re.findall(r"(muss|must|benötigt|required)[^:]*:?\s*([a-zA-Z0-9, ]+)", text, re.I)
    if musts:
        must_have = norm_list(re.split(r"[,\s]+", musts[0][1]))

    # Should-Have Skills
    shoulds = re.findall(r"(sollte|should|empfohlen|recommended)[^:]*:?\s*([a-zA-Z0-9, ]+)", text, re.I)
    if shoulds:
        should_have = norm_list(re.split(r"[,\s]+", shoulds[0][1]))

    # Nice-To-Have Skills
    nices = re.findall(r"(nice to have|optional|wünschenswert)[^:]*:?\s*([a-zA-Z0-9, ]+)", text, re.I)
    if nices:
        nice_to_have = norm_list(re.split(r"[,\s]+", nices[0][1]))

    # Ziel
    goal_match = re.search(r"(ziel|goal|purpose)[^:]*:?\s*(.+)", text, re.I)
    if goal_match:
        goal = goal_match.group(2).strip()
    else:
        m = re.search(r"(PoC|MVP|Demo|Produktivstellung|Launch|8 Wochen|4 Wochen|6 Monate)", text, re.I)
        if m:
            goal = m.group(0)

    # Validierung mit Pydantic
    try:
        parsed = ParsedRequirements(
            team_size=team_size,
            required_roles=required_roles,
            must_have=must_have,
            should_have=should_have,
            nice_to_have=nice_to_have,
            goal=goal
        )
        return parsed.dict()
    except ValidationError:
        # Fallback: Minimalstruktur
        return {
            "team_size": team_size,
            "required_roles": required_roles or ["project_lead"],
            "must_have": must_have,
            "should_have": should_have,
            "nice_to_have": nice_to_have,
            "goal": goal
        }

# Hook für späteren echten LLM-Call
def parse_requirements_llm(text: str) -> Dict[str, Any]:
    return parse_requirements(text)

def chunk_text(text: str, max_tokens: int = 500, overlap: int = 50) -> List[str]:
    """
    Teilt einen langen Text in kleinere Chunks mit optionaler Überlappung.

    :param text: Der zu chunkende Text.
    :param max_tokens: Maximale Anzahl an Tokens pro Chunk.
    :param overlap: Anzahl der überlappenden Tokens zwischen Chunks.
    :return: Liste von Text-Chunks.
    """
    words = text.split()
    chunks = []
    start = 0

    while start < len(words):
        end = start + max_tokens
        chunk = words[start:end]
        chunks.append(" ".join(chunk))
        start += max_tokens - overlap  # Überlappung berücksichtigen

    return chunks

# Beispiel-Nutzung:
# chunks = chunk_text(text)
# embeddings = [embed(chunk) for chunk in chunks]

# Optional: Embedding-Cache-Invalidator
# embedding_cache = {}
# def invalidate_cache():
#     embedding_cache.clear()
