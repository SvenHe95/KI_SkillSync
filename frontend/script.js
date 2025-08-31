const form = document.getElementById("project-form");
const teamCards = document.getElementById("team-cards");
const coverageChart = document.getElementById("coverage-chart");
const missingMust = document.getElementById("missing-must");
const unfilledRoles = document.getElementById("unfilled-roles");
const resultsBox = document.getElementById("results");

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const projectText = document.getElementById("project-text").value;

    try {
        const response = await fetch("http://localhost:8000/match_llm", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ project_text: projectText })
        });

        if (!response.ok) {
            throw new Error("Fehler bei der API-Anfrage");
        }

        const data = await response.json();
        renderResults(data);
        resultsBox.style.display = "block";
    } catch (error) {
        alert(`Fehler: ${error.message}`);
    }
});

function renderResults(data) {
    // Coverage-Chart für Must-Have und Should-Have Skills
    const ctx = coverageChart.getContext("2d");
    const labels = [
        ...data.coverage.must_have_covered.map(s => `Must: ${s}`),
        ...data.coverage.must_have_missing.map(s => `Must (fehlt): ${s}`),
        ...data.coverage.should_have_covered.map(s => `Should: ${s}`)
    ];
    const chartData = [
        ...data.coverage.must_have_covered.map(() => 1),
        ...data.coverage.must_have_missing.map(() => 0),
        ...data.coverage.should_have_covered.map(() => 1)
    ];
    const chartColors = [
        ...data.coverage.must_have_covered.map(() => "green"),
        ...data.coverage.must_have_missing.map(() => "red"),
        ...data.coverage.should_have_covered.map(() => "blue")
    ];
    if (window.coverageChartInstance) {
        window.coverageChartInstance.destroy();
    }
    window.coverageChartInstance = new Chart(ctx, {
        type: "bar",
        data: {
            labels: labels,
            datasets: [{
                label: "Skill Coverage",
                data: chartData,
                backgroundColor: chartColors
            }]
        },
        options: {
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: { beginAtZero: true, max: 1 }
            }
        }
    });

    // Fehlende Must-Have-Skills rot anzeigen
    if (data.coverage.must_have_missing.length > 0) {
        missingMust.innerHTML = `<span style="color:red;">Fehlende Must-Have-Skills: ${data.coverage.must_have_missing.join(", ")}</span>`;
    } else {
        missingMust.innerHTML = "";
    }

    // Unbesetzte Rollen anzeigen
    if (data.unfilled_roles && data.unfilled_roles.length > 0) {
        unfilledRoles.innerHTML = `<span style="color:orange;">Unbesetzte Rollen: ${data.unfilled_roles.join(", ")}</span>`;
    } else {
        unfilledRoles.innerHTML = "";
    }

    // Teamkarten rendern inkl. Begründung
    teamCards.innerHTML = "";
    data.team.forEach(member => {
        const coversText = member.covers && member.covers.length > 0
            ? member.covers.join(", ")
            : "Keine Pflicht- oder Wunsch-Skills abgedeckt";
        const rationale = data.rationales && data.rationales[member.id] ? data.rationales[member.id] : "";
        const card = document.createElement("div");
        card.className = "team-card";
        card.innerHTML = `
            <h3>${member.name} (${member.role})</h3>
            <p>Skills: ${member.skills.join(", ")}</p>
            <p>Score: ${(member.score * 100).toFixed(2)}%</p>
            <p>Deckt: ${coversText}</p>
            <p><strong>Begründung:</strong> ${rationale}</p>
        `;
        teamCards.appendChild(card);
    });
}

// Vorschlagsliste für Rollen entfällt, da alles als Freitext eingegeben wird.
