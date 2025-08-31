# backend/matching.py
import csv
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer, util
from backend.normalizer import norm_list
from backend.requirements import extract_requirements

# Globale Konstante für das Modell
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Hinweis: Änderungen an employees.csv invalidieren den Embedding-Cache.
# Das Modell wird bei jedem Call geladen (Prototyp-Verhalten).

# Laden der Mitarbeiterdaten aus der CSV
def load_employees(csv_path: str) -> List[Dict[str, Any]]:
    """
    Lädt Mitarbeiterdaten aus einer CSV-Datei.
    """
    employees = []
    with open(csv_path, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            row['skills'] = norm_list(row['skills'].split(","))
            row['interests'] = norm_list(row['interests'].split(","))
            row['years_experience'] = int(row['years_experience'])
            employees.append(row)
    return employees

# Erstellen von Embeddings
def embed(texts: List[str]) -> List[Any]:
    """
    Erstellt Embeddings für eine Liste von Texten.
    """
    model = SentenceTransformer(EMBEDDING_MODEL)
    return model.encode(texts, convert_to_tensor=True)

# Projektvektor basierend auf Anforderungen
def project_vector(req: Dict[str, Any]) -> Any:
    """
    Erstellt einen Projekt-Embedding-Vektor basierend auf den Anforderungen.
    """
    model = SentenceTransformer(EMBEDDING_MODEL)
    combined_text = " ".join(req['must_have'] + req['should_have'] + req['required_roles'])
    return model.encode(combined_text, convert_to_tensor=True)

# Scoring der Kandidaten
def score_candidates(req: Dict[str, Any], employees: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Bewertet alle Kandidaten nach Ähnlichkeit und Erfahrung.
    """
    project_vec = project_vector(req)
    model = SentenceTransformer(EMBEDDING_MODEL)
    for employee in employees:
        candidate_vec = model.encode(" ".join(employee['skills'] + employee['interests']), convert_to_tensor=True)
        cosine_sim = util.cos_sim(project_vec, candidate_vec).item()
        must_hits = len(set(req['must_have']).intersection(employee['skills']))
        new_keyword_coverage = len(set(req['should_have']).difference(employee['skills']))
        employee['score'] = (
            0.9 * cosine_sim +
            min(employee['years_experience'] / 10, 0.2) +
            0.1 * must_hits +
            0.05 * new_keyword_coverage
        )
    return sorted(employees, key=lambda x: x['score'], reverse=True)

def calculate_coverage(team: List[Dict[str, Any]], requirements: Dict[str, Any]) -> Dict[str, Any]:
    """
    Berechnet die Coverage für Must-Have- und Should-Have-Skills.
    Gibt an, welche Must-Have-Skills abgedeckt und welche noch offen sind.
    """
    team_skills = {skill for member in team for skill in member['skills']}
    must_have_covered = set(requirements["must_have"]).intersection(team_skills)
    must_have_missing = set(requirements["must_have"]).difference(team_skills)
    should_have_covered = set(requirements["should_have"]).intersection(team_skills)
    ratio_must = len(must_have_covered) / len(requirements["must_have"]) if requirements["must_have"] else 1.0
    ratio_overall = len(must_have_covered.union(should_have_covered)) / \
                    len(requirements["must_have"] + requirements["should_have"]) if requirements["must_have"] + requirements["should_have"] else 1.0
    return {
        "must_have_covered": list(must_have_covered),
        "must_have_missing": list(must_have_missing),
        "should_have_covered": list(should_have_covered),
        "ratio_must": ratio_must,
        "ratio_overall": ratio_overall
    }

def has_all_must_skills(employee: Dict[str, Any], must_have: List[str]) -> bool:
    """
    Prüft, ob ein Mitarbeiter alle Muss-Skills besitzt.
    """
    return all(skill in employee['skills'] for skill in must_have)

# Auswahl des Teams
def select_team(requirements: Dict[str, Any], ranked: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Wählt ein Team aus, das alle Constraints erfüllt:
    - Kein Mitarbeiter doppelt
    - Nur Mitarbeiter mit allen Muss-Skills
    - Pflichtrollen zuerst besetzen
    - Maximal ein project_lead
    - Teamgröße strikt einhalten
    Gibt auch die Coverage und unbesetzte Rollen zurück.
    """
    team = []
    unfilled_roles = requirements['required_roles'][:] if requirements['required_roles'] else []
    project_lead_added = False
    used_ids = set()

    # Nur Kandidaten mit allen Muss-Skills zulassen
    filtered_ranked = [c for c in ranked if has_all_must_skills(c, requirements['must_have'])]

    # Pflichtrollen zuerst besetzen
    for role in requirements['required_roles']:
        found = False
        for candidate in filtered_ranked:
            if candidate['id'] in used_ids:
                continue
            if candidate['role'] == role:
                # Nur einen project_lead zulassen
                if candidate['role'] == "project_lead":
                    if project_lead_added:
                        continue
                    project_lead_added = True
                team.append(candidate)
                used_ids.add(candidate['id'])
                found = True
                break
        if found:
            unfilled_roles.remove(role)

    # Restliche Plätze mit besten Kandidaten auffüllen
    for candidate in filtered_ranked:
        if len(team) >= requirements['team_size']:
            break
        if candidate['id'] in used_ids:
            continue
        if candidate['role'] == "project_lead" and project_lead_added:
            continue
        team.append(candidate)
        used_ids.add(candidate['id'])
        if candidate['role'] == "project_lead":
            project_lead_added = True

    # Teamgröße strikt einhalten
    team = team[:requirements['team_size']]

    coverage = calculate_coverage(team, requirements)
    return {
        "team": team,
        "unfilled_roles": unfilled_roles,
        "coverage": coverage
    }

def rationale_for_member(member: Dict[str, Any], requirements: Dict[str, Any]) -> str:
    """
    Erstellt eine Begründung für ein Teammitglied basierend auf abgedeckten Skills und Erfahrung.
    """
    covered_must = set(member["skills"]).intersection(set(requirements["must_have"]))
    covered_should = set(member["skills"]).intersection(set(requirements["should_have"]))
    rationale = []
    if covered_must:
        rationale.append(f"Deckt Must-Have: {', '.join(covered_must)}")
    if covered_should:
        rationale.append(f"Deckt Should-Have: {', '.join(covered_should)}")
    rationale.append(f"Erfahrung: {member.get('years_experience', 0)} Jahre als {member.get('role', '')}")
    return " und ".join(rationale)

# Unit-Tests
def test_no_duplicates():
    """Test: Kein Mitarbeiter doppelt im Team."""
    req = {
        "team_size": 3,
        "required_roles": ["frontend", "backend", "project_lead"],
        "must_have": ["python"],
        "should_have": [],
        "nice_to_have": [],
        "goal": ""
    }
    employees = [
        {"id": "1", "name": "A", "role": "frontend", "skills": ["python"], "interests": [], "years_experience": 1},
        {"id": "2", "name": "B", "role": "backend", "skills": ["python"], "interests": [], "years_experience": 1},
        {"id": "3", "name": "C", "role": "project_lead", "skills": ["python"], "interests": [], "years_experience": 1},
        {"id": "1", "name": "A", "role": "frontend", "skills": ["python"], "interests": [], "years_experience": 1},
    ]
    ranked = employees
    result = select_team(req, ranked)
    team_ids = [member["id"] for member in result["team"]]
    assert len(team_ids) == len(set(team_ids)), "Duplikate im Team gefunden!"

def test_coverage():
    """Test: Coverage-Berechnung Must/Should."""
    req = {
        "team_size": 2,
        "required_roles": ["frontend", "backend"],
        "must_have": ["python", "docker"],
        "should_have": ["react"],
        "nice_to_have": [],
        "goal": ""
    }
    team = [
        {"id": "1", "name": "A", "role": "frontend", "skills": ["python", "react"], "interests": [], "years_experience": 1},
        {"id": "2", "name": "B", "role": "backend", "skills": ["python", "docker"], "interests": [], "years_experience": 1},
    ]
    coverage = calculate_coverage(team, req)
    assert "python" in coverage["must_have_covered"]
    assert "docker" in coverage["must_have_covered"]
    assert "react" in coverage["should_have_covered"]

def test_unfilled_roles():
    """Test: Unbesetzte Rollen werden korrekt erkannt."""
    req = {
        "team_size": 2,
        "required_roles": ["frontend", "backend", "project_lead"],
        "must_have": ["python"],
        "should_have": [],
        "nice_to_have": [],
        "goal": ""
    }
    employees = [
        {"id": "1", "name": "A", "role": "frontend", "skills": ["python"], "interests": [], "years_experience": 1},
        {"id": "2", "name": "B", "role": "backend", "skills": ["python"], "interests": [], "years_experience": 1},
    ]
    ranked = employees
    result = select_team(req, ranked)
    assert "project_lead" in result["unfilled_roles"], "Unbesetzte Rolle nicht erkannt!"

def test_rationale():
    """Test: Begründung pro Teammitglied."""
    req = {
        "team_size": 1,
        "required_roles": ["frontend"],
        "must_have": ["python"],
        "should_have": ["react"],
        "nice_to_have": [],
        "goal": ""
    }
    member = {"id": "1", "name": "A", "role": "frontend", "skills": ["python", "react"], "interests": [], "years_experience": 5}
    rationale = rationale_for_member(member, req)
    assert "Deckt Must-Have: python" in rationale
    assert "Deckt Should-Have: react" in rationale
    assert "Erfahrung: 5 Jahre als frontend" in rationale

if __name__ == "__main__":
    test_no_duplicates()
    print("Test: Keine Duplikate bestanden.")
    test_coverage()
    print("Test: Coverage bestanden.")
    test_unfilled_roles()
    print("Test: Unbesetzte Rollen bestanden.")
    test_rationale()
    print("Test: Rationale bestanden.")

# Test: Kein Mitarbeiter doppelt im Team
if __name__ == "__main__":
    # Dummy-Daten
    req = {
        "team_size": 5,
        "required_roles": ["frontend", "backend", "project_lead"],
        "must_have": ["python"],
        "should_have": [],
        "nice_to_have": [],
        "goal": ""
    }
    employees = [
        {"id": "1", "name": "A", "role": "frontend", "skills": ["python"], "interests": [], "years_experience": 1},
        {"id": "2", "name": "B", "role": "backend", "skills": ["python"], "interests": [], "years_experience": 1},
        {"id": "3", "name": "C", "role": "project_lead", "skills": ["python"], "interests": [], "years_experience": 1},
        {"id": "4", "name": "D", "role": "ml_engineer", "skills": ["python"], "interests": [], "years_experience": 1},
        {"id": "5", "name": "E", "role": "data_scientist", "skills": ["python"], "interests": [], "years_experience": 1},
        # Duplikat absichtlich
        {"id": "1", "name": "A", "role": "frontend", "skills": ["python"], "interests": [], "years_experience": 1},
    ]
    ranked = employees  # Im echten Fall: score_candidates(req, employees)
    result = select_team(req, ranked)
    team_ids = [member["id"] for member in result["team"]]
    assert len(team_ids) == len(set(team_ids)), "Duplikate im Team gefunden!"
    print("Test bestanden: Kein Mitarbeiter doppelt im Team.")

# Test: Edge-Case - Nicht alle Pflichtrollen besetzbar
if __name__ == "__main__":
    # Dummy-Daten
    req = {
        "team_size": 3,
        "required_roles": ["frontend", "backend", "project_lead"],
        "must_have": ["python", "docker"],
        "should_have": [],
        "nice_to_have": [],
        "goal": ""
    }
    employees = [
        {"id": "1", "name": "A", "role": "frontend", "skills": ["python", "docker"], "interests": [], "years_experience": 1},
        {"id": "2", "name": "B", "role": "backend", "skills": ["python"], "interests": [], "years_experience": 1},  # fehlt docker
        {"id": "3", "name": "C", "role": "project_lead", "skills": ["python", "docker"], "interests": [], "years_experience": 1},
        {"id": "4", "name": "D", "role": "ml_engineer", "skills": ["python", "docker"], "interests": [], "years_experience": 1},
    ]
    ranked = employees  # Im echten Fall: score_candidates(req, employees)
    result = select_team(req, ranked)
    print("Team:", [m["name"] for m in result["team"]])
    print("Unbesetzte Rollen:", result["unfilled_roles"])
    assert "backend" in result["unfilled_roles"], "Edge-Case-Test fehlgeschlagen: Backend sollte unbesetzt sein!"
    print("Edge-Case-Test bestanden: Unbesetzte Rollen korrekt erkannt.")
