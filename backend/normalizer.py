# backend/normalizer.py
from typing import List

SYNONYM_MAP = {
    "k8s": "kubernetes",
    "py": "python",
    "llms": "llm",
    "ts": "typescript",
    "mlops": "mlops",
    "nlp": "nlp",
    "frontend": "frontend",
    "backend": "backend",
    "ds": "data_scientist",
    "ml engineer": "ml_engineer",
    "project lead": "project_lead",
    "pm": "project_lead",
    "data scientist": "data_scientist",
    "mlengineer": "ml_engineer",
    "ml-engineer": "ml_engineer",
    "project manager": "project_lead",
    "ai": "ai",
    "llm": "llm",
    "kubernetes": "kubernetes",
    "python": "python",
    "typescript": "typescript"
}

def norm_token(token: str) -> str:
    t = token.strip().lower()
    return SYNONYM_MAP.get(t, t)

def norm_list(tokens: List[str]) -> List[str]:
    seen = set()
    result = []
    for token in tokens:
        normed = norm_token(token)
        if normed and normed not in seen:
            seen.add(normed)
            result.append(normed)
    return result# backend/llm.py
    import re
    from typing import Dict, Any
    from backend.normalizer import norm_list
    from pydantic import BaseModel, ValidationError

    class ParsedRequirements(BaseModel):
        team_size: int
        required_roles: list[str]
        must_have: list[str]
        should_have: list[str]
        nice_to_have: list[str]
        goal: str

    def parse_requirements(text: str) -> Dict[str, Any]:
        # Heuristik: Suche nach Schlüsselwörtern und Zahlen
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
            # Fallback: Suche nach "Ziel: ..." oder "Goal: ..."
            m = re.search(r"(PoC|MVP|Demo|Produktivstellung|Launch|8 Wochen|4 Wochen|6 Monate)", text, re.I)
            if m:
                goal = m.group(0)

        # Validierung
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
        # Stub: gleiche Signatur, gleiche Rückgabe
        return parse_requirements(text)# backend/normalizer.py

        from typing import List

        # Synonym-Map für die Normalisierung
        SYNONYM_MAP = {
            "k8s": "kubernetes",
            "py": "python",
            "ts": "typescript",
            "llms": "llm",
            "mlops": "machine learning operations"
        }

        def norm_token(token: str) -> str:
            """
            Normalisiert ein einzelnes Token basierend auf der Synonym-Map.
            """
            token = token.strip().lower()  # Kleinbuchstaben und Whitespace entfernen
            return SYNONYM_MAP.get(token, token)  # Synonym ersetzen oder Original zurückgeben

        def norm_list(tokens: List[str]) -> List[str]:
            """
            Normalisiert eine Liste von Tokens und entfernt Duplikate.
            """
            return list(set(norm_token(token) for token in tokens if token))
