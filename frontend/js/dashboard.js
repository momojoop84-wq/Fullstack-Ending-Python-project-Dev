function graphique(id, type, labels, valeurs, couleurs, options = {}) {
  new Chart(document.getElementById(id), {
    type,
    data: { labels, datasets: [{ data: valeurs, backgroundColor: couleurs }] },
    options: {
      maintainAspectRatio: false,
      plugins: { legend: { display: type === "doughnut" } },
      ...options,
    },
  });
}

async function charger() {
  try {
    const s = await api("/stats");
    const kpis = [["Total des données", "total"], ["En base (actifs)", "total_db"],
      ["Depuis les fichiers JSON", "total_json"], ["Valides", "total_valides"],
      ["Invalides", "total_invalides"], ["Archivés", "total_archives"]];
    document.getElementById("kpis").replaceChildren(
      ...kpis.map(([titre, cle]) => el("div", {}, titre, el("strong", {}, String(s[cle])))));

    document.getElementById("top").replaceChildren(...s.top10.map((e, i) => el("tr", {},
      ...[i + 1, e.source, e.numero, `${e.prenom} ${e.nom}`, e.classe, e.moyenne.toFixed(2)]
        .map(v => el("td", {}, String(v))))));

    graphique("classes", "bar", s.par_classe.map(x => x.classe),
      s.par_classe.map(x => x.effectif), "#1d2b4f");
    graphique("moyennes", "bar", s.moyenne_par_classe.map(x => x.classe),
      s.moyenne_par_classe.map(x => x.moyenne), "#c4384b",
      { scales: { y: { min: 0, max: 20 } } });
    graphique("sources", "doughnut", ["DB", "JSON"], [s.total_db, s.total_json], ["#1f7a55", "#d99a2b"]);
    graphique("validite", "doughnut", ["Valides", "Invalides"],
      [s.total_valides, s.total_invalides], ["#1d2b4f", "#c4384b"]);
  } catch (e) {
    document.getElementById("message").textContent = "Statistiques indisponibles : " + e.message;
  }
}
charger();
