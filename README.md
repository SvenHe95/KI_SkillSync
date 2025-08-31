# SkillSync

Name: Sven Heidschmidt

HAW-Hamburg

## Voraussetzungen

- Python 3.9 oder neuer  
- pip (Python-Paketmanager)  
- Ein moderner Webbrowser  

## Benötigte Python-Pakete

Installiere alle erforderlichen Pakete im `backend`-Ordner mit folgendem Befehl:

```bash
pip install fastapi uvicorn pydantic sentence-transformers torch torchvision numpy scikit-learn pandas requests 
```

Falls bei der Installation von `sentence-transformers` oder `torch` Probleme auftreten, kannst du die Pakete auch einzeln installieren:

```bash
pip install torch torchvision
```

## Schnellstart

### Variante 1: Terminal-Befehle

1. **Backend starten**

   ```bash
   cd backend
   uvicorn app:app --reload
   ```

   Das Backend läuft anschließend unter [http://localhost:8000](http://localhost:8000).

2. **Frontend öffnen**

   Öffne die Datei `frontend/index.html` direkt im Browser (z.B. per Doppelklick oder Rechtsklick → "Öffnen mit Browser").

---

### Variante 2: Python direkt ausführen

1. **Backend**

   ```bash
   cd backend
   python -m uvicorn app:app --reload
   ```

2. **Frontend**

   Öffne wie oben die HTML-Datei im Browser.

---

### Variante 3: Mit VS Code

- Öffne das Projekt in VS Code.
- Starte das Backend über das Terminal oder die Run-Funktion.
- Öffne die HTML-Datei mit der "Live Server"-Extension für automatisches Reload.

## Bedienung der UI

- **Freitextfeld:** Gib alle Informationen zum Projekt in das große Textfeld ein. Dort kannst du Projektbeschreibung, gewünschte Teamgröße, Rollen, Muss- und Soll-Skills sowie das Ziel frei formulieren.

- Klicke auf **"Team vorschlagen (LLM)"**, um einen passenden Teamvorschlag zu erhalten.

## Anforderungen-Extraktion

Die Extraktion der Team-Anforderungen aus dem Freitext erfolgt in zwei Schritten:

1. **Claude (Large Language Model):** Die App nutzt jetzt Claude (anstelle von GPT) zur Extraktion der Anforderungen als JSON. Dafür wird ein API-Key benötigt.

   **Wichtig:**  
   Um Claude nutzen zu können, muss ein API-Key in der Datei `backend/requirements.py` bei der Variable `my_api_key` eingetragen werden:
   ```python
   my_api_key = "DEIN_CLAUDE_API_KEY"
   ```
   Ein API-Key für Claude ist erforderlich, um das Modell verwenden zu können. Ohne API-Key wird automatisch die Regex-Heuristik verwendet.

2. **Fallback Regex:** Falls kein API-Key vorhanden ist oder Fehler auftreten, wird die Extraktion per regulären Ausdrücken (Regex) durchgeführt.

   **Hinweis:**  
   Die Regex-Heuristik ist deutlich weniger leistungsfähig und deckt weniger Fälle ab als das LLM. Sie funktioniert nur zuverlässig bei klar strukturierten und einfachen Prompts.

> Die App funktioniert auch ohne API-Key, allerdings ist die Qualität der Extraktion mit Claude deutlich besser und flexibler.

Die Integration des LLM (Claude) erfolgt in `backend/requirements.py` über die Funktion `call_llm`.

## Beispiel-Prompts für die Projektbeschreibung

Die folgenden Beispiel-Prompts sind getestet und funktionieren zuverlässig. Sie decken typische Usecases ab und helfen dabei, klare Anforderungen zu formulieren:

---

**Prompt 1: Minimal**

```
Teamgröße: 2, Rollen: frontend, backend, Muss: python
```
![Ergebnis Beispiel-Prompt 1](images/Promt1.png)
---


**Prompt 2: Vollständig**

```
Stelle ein Team aus genau 5 Personen zusammen.
Rollen: project_lead, frontend, backend, data_scientist, ml_engineer.
Jeder muss mindestens einen Muss-Skill besitzen: python.
Ziel: MVP in 8 Wochen.
```
![Ergebnis Beispiel-Prompt 2](images/Promt2.png)
---

**Prompt 3: Alternativ**

```
Wir benötigen ein Team mit 5 Personen für eine Web-App.
Rollen: project_lead, frontend, backend, data_scientist, ml_engineer.
Muss: python.
Ziel: MVP in 8 Wochen.
```
![Ergebnis Beispiel-Prompt 3](images/Promt3.png)
---

**Prompt 4: Mit mehreren Muss-Skills**

```
Stelle ein Team aus 5 Personen zusammen: project_lead, frontend, backend, data_scientist, ml_engineer.
Muss-Skills: python, mlops, docker.
```
![Ergebnis Beispiel-Prompt 4](images/Promt4.png)

---

> **Tipp:**  
> Achte darauf, dass die Rollen und Skills exakt so geschrieben sind wie in der Datei `employees.csv`, damit die Team-Zuordnung funktioniert.

## Hinweise

- Änderungen an `employees.csv` invalidieren den Embedding-Cache, da das Modell bei jedem Aufruf neu geladen wird.
- Vorschläge des LLM, die nicht in der CSV existieren, werden automatisch verworfen.
- Die Extraktion mit Claude ist flexibler bei unstrukturiertem Text, während der Regex-Fallback am besten mit klar strukturierten Eingaben funktioniert.
- Das Frontend kommuniziert mit dem Backend über `localhost:8000`. Stelle sicher, dass das Backend läuft, bevor du das Frontend verwendest.
- Lange Texte werden intern in Chunks verarbeitet (siehe `llm.py`).

## Fehlerbehebung

Falls du auf Probleme mit PyTorch oder `sentence-transformers` stößt, insbesondere den Fehler `NotImplementedError: Cannot copy out of meta tensor`, kann es helfen, das Modell explizit auf der CPU zu laden.

Dazu bearbeite die Datei `backend/llm.py` und stelle sicher, dass das Modell mit folgendem Parameter geladen wird:

```python
model = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
```

Falls nötig, installiere eine kompatible Version von PyTorch:

```bash
pip uninstall -y torch torchvision torchaudio
pip install torch==1.13.1 torchvision==0.14.1 --extra-index-url https://download.pytorch.org/whl/cpu
```

Starte anschließend das Backend neu:

```bash
uvicorn app:app --reload
```

---

**SkillSync ist ein Prototyp!**  
Das System dient Demonstrationszwecken und unterstützt aktuell nur die beschriebenen Anwendungsfälle. Kreative oder sehr unstrukturierte Eingaben können zu unerwarteten Ergebnissen führen. Verwende die Beispiel-Prompts als Vorlage für zuverlässige Resultate.

**Hinweis:**  
Da es sich um einen ersten Prototypen handelt, sind nicht alle möglichen Fälle und Formulierungen abgedeckt. Die Anwendung soll die grundsätzliche Funktionsweise zeigen und funktioniert am besten mit den vorgegebenen Beispiel-Prompts.
