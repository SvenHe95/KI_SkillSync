# backend/app.py
import logging
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
from backend.matching import load_employees, score_candidates, select_team
from backend.requirements import extract_requirements

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CSV_PATH = os.path.join(os.path.dirname(__file__), "../employees.csv")

class MatchIn(BaseModel):
    project_text: str

@app.get("/employees")
def get_employees() -> List[Dict[str, Any]]:
    """
    Gibt alle Mitarbeiter aus der CSV zurück.
    """
    try:
        logger.info("GET /employees aufgerufen")
        employees = load_employees(CSV_PATH)
        return employees
    except Exception as e:
        logger.error("Fehler beim Laden der Mitarbeiterdaten: %s", e)
        raise HTTPException(status_code=500, detail=f"Fehler beim Laden der Mitarbeiterdaten: {str(e)}")

@app.post("/match_llm")
def match_llm(req: MatchIn) -> Dict[str, Any]:
    """
    Extrahiert Anforderungen aus dem Projekttext, berechnet das beste Team und Coverage.
    Gibt Coverage, unbesetzte Rollen und Begründungen für jedes Teammitglied zurück.
    """
    try:
        logger.info("POST /match_llm aufgerufen mit Daten: %s", req.dict())
        requirements = extract_requirements(req.project_text)
        logger.info(f"Extrahierte Anforderungen: {requirements}")

        # Prüfe auf leere Pflichtfelder
        if not requirements.get("team_size") or not requirements.get("required_roles") or not requirements.get("must_have"):
            logger.error("Extraktion ergab leere Pflichtfelder: %s", requirements)
            raise HTTPException(
                status_code=400,
                detail="Extraktion der Anforderungen fehlgeschlagen. Bitte gib mindestens Teamgröße, Rollen und Muss-Skills an."
            )

        employees = load_employees(CSV_PATH)
        ranked_candidates = score_candidates(requirements, employees)
        result = select_team(requirements, ranked_candidates)
        logger.info(f"Team-Resultat: {result}")

        # Hinweis, falls weniger als die gewünschte Teamgröße gefunden wurde
        team_size_hint = ""
        if len(result["team"]) < requirements["team_size"]:
            team_size_hint = (
                f"Achtung: Es konnten nur {len(result['team'])} von {requirements['team_size']} passenden Teammitgliedern gefunden werden. "
                "Das Team wurde mit den bestmöglichen verfügbaren Mitarbeitern aufgefüllt."
            )

        coverage = result["coverage"]

        must_and_should = set(requirements['must_have'] + requirements['should_have'])
        for member in result["team"]:
            member["covers"] = list(set(member["skills"]).intersection(must_and_should))

        # Begründungen pro Teammitglied
        rationales = {}
        for member in result["team"]:
            covered_must = set(member["skills"]).intersection(set(requirements["must_have"]))
            covered_should = set(member["skills"]).intersection(set(requirements["should_have"]))
            rationale = []
            if covered_must:
                rationale.append(f"Deckt Must-Have: {', '.join(covered_must)}")
            if covered_should:
                rationale.append(f"Deckt Should-Have: {', '.join(covered_should)}")
            rationale.append(f"Erfahrung: {member.get('years_experience', 0)} Jahre als {member.get('role', '')}")
            rationales[member["id"]] = " und ".join(rationale)

        return {
            "extracted": requirements,
            "team": result["team"],
            "coverage": coverage,
            "unfilled_roles": result["unfilled_roles"],
            "rationales": rationales,
            "team_size_hint": team_size_hint
        }
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error("Fehler beim Matching: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Fehler beim Matching: {str(e)}")

# Hinweis: employees.csv muss mit Beispielprofilen gefüllt werden.
# README.md sollte Startbefehle, CSV-Schema und Beispiel-Prompts enthalten.
# Testfälle nach Frontend-Implementierung prüfen.
# Das Embedding-Modell wird bei jedem Call geladen (kein Cache).
# LLM-Vorschläge, die nicht in CSV existieren, werden verworfen.
# Chunking für lange Texte ggf. in llm.py prüfen.
