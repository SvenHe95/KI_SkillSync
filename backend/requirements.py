import re
from typing import Dict, Any
from pydantic import BaseModel, ValidationError
from backend.normalizer import norm_list
import anthropic

class ParsedRequirements(BaseModel):
    team_size: int
    required_roles: list[str]
    must_have: list[str]
    should_have: list[str]
    nice_to_have: list[str]
    goal: str

def call_llm(description: str) -> dict:
    """
    Nutzt Claude (Anthropic) API, um die Anforderungen als JSON zu extrahieren.
    Fallback: Gibt leeres Dict zurück bei Fehler.
    """

    my_api_key = ""  # Setze deinen Claude API Key hier
    try:
        client = anthropic.Anthropic(api_key=my_api_key)
        prompt = (
            f"Extrahiere aus folgendem Text die Felder team_size (int), required_roles (Liste), must_have (Liste), "
            f"should_have (Liste), nice_to_have (Liste), goal (String) als JSON:\n\n{description}\n\n"
            "Gib nur das JSON zurück."
        )
        response = client.messages.create(
            model="claude-3-opus-20240229",
            max_tokens=512,
            temperature=0,
            messages=[{"role": "user", "content": prompt}]
        )
        import json
        content = response.content[0].text.strip()
        content = content.replace("```json", "").replace("```", "").strip()
        return json.loads(content)
    except Exception:
        return {}

def extract_requirements(description: str) -> Dict[str, Any]:
    """
    Extrahiert Anforderungen aus der Projektbeschreibung.
    Nutzt zuerst das Claude-Modell und fällt bei fehlenden Feldern auf Regex zurück.
    """
    # 1. Versuch: LLM
    try:
        llm_result = call_llm(description)
        # Setze Defaults für fehlende Felder
        if not llm_result.get("team_size"):
            llm_result["team_size"] = 4
        if not llm_result.get("required_roles"):
            llm_result["required_roles"] = ["project_lead"]
        if not llm_result.get("must_have"):
            llm_result["must_have"] = ["python"]
        parsed = ParsedRequirements.parse_obj(llm_result)
        return parsed.dict()
    except (ValidationError, Exception):
        pass

    # 2. Fallback: Regex/Heuristik
    team_size = 4
    required_roles = []
    must_have = []
    should_have = []
    nice_to_have = []
    goal = ""

    # Teamgröße
    m = re.search(r"(?:team|größe|size)[^\d]*(\d+)", description, re.I)
    if m:
        team_size = int(m.group(1))

    # Rollen
    roles = re.findall(r"(projektleiter|project lead|data scientist|ml engineer|backend|frontend|pm)", description, re.I)
    required_roles = norm_list(roles)

    # Must-Have Skills
    musts = re.findall(r"(muss|must|benötigt|required)[^:]*:?\s*([a-zA-Z0-9, ]+)", description, re.I)
    if musts:
        must_have = norm_list(re.split(r"[,\s]+", musts[0][1]))

    # Should-Have Skills
    shoulds = re.findall(r"(sollte|should|empfohlen|recommended)[^:]*:?\s*([a-zA-Z0-9, ]+)", description, re.I)
    if shoulds:
        should_have = norm_list(re.split(r"[,\s]+", shoulds[0][1]))

    # Nice-To-Have Skills
    nices = re.findall(r"(nice to have|optional|wünschenswert)[^:]*:?\s*([a-zA-Z0-9, ]+)", description, re.I)
    if nices:
        nice_to_have = norm_list(re.split(r"[,\s]+", nices[0][1]))

    # Ziel
    goal_match = re.search(r"(ziel|goal|purpose)[^:]*:?\s*(.+)", description, re.I)
    if goal_match:
        goal = goal_match.group(2).strip()
    else:
        m = re.search(r"(PoC|MVP|Demo|Produktivstellung|Launch|8 Wochen|4 Wochen|6 Monate)", description, re.I)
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
    except ValidationError as e:
        raise ValueError(f"Fehler bei der Anforderungs-Extraktion: {str(e)}")

# Unit-Tests für die Extraktion
def test_extract_requirements():
    """
    Testet die Extraktion mit verschiedenen Prompts.
    """
    prompts = [
        "Teamgröße: 2, Rollen: frontend, backend, Muss: python",
        "Wir entwickeln eine Web-App für interne Prozesse. Das Team soll 5 Personen umfassen. Benötigte Rollen: frontend, backend, project_lead, data_scientist, ml_engineer. Muss: python, react, mlops. Sollte: docker, agile. Ziel: MVP in 8 Wochen.",
        "Nur ein Entwickler mit Python-Kenntnissen wird benötigt.",
        "Projektleiter und Data Scientist, Muss: python, Ziel: Demo",
        "Teamgröße: 3"
    ]
    for prompt in prompts:
        result = extract_requirements(prompt)
        print(f"Prompt: {prompt}")
        print(f"Extrahiert: {result}")
        assert result["team_size"] >= 1
        assert isinstance(result["required_roles"], list)
        assert isinstance(result["must_have"], list)
        assert result["team_size"] > 0
        assert len(result["required_roles"]) > 0
        assert len(result["must_have"]) > 0

if __name__ == "__main__":
    test_extract_requirements()
