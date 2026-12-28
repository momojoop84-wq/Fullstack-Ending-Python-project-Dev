// Fonctions partagées. Même origine quand FastAPI sert les pages.
const API = location.port === "8000" ? "" : "http://127.0.0.1:8000";

async function api(chemin, methode = "GET", corps) {
  const reponse = await fetch(API + chemin, {
    method: methode,
    headers: corps ? { "Content-Type": "application/json" } : {},
    body: corps ? JSON.stringify(corps) : undefined,
  });
  const donnees = await reponse.json().catch(() => ({}));
  if (!reponse.ok) {
    const d = donnees.detail;
    throw new Error(Array.isArray(d)
      ? d.map(e => e.msg.replace("Value error, ", "") + " (" + e.loc.slice(1).join(" ") + ")").join(" ; ")
      : d || "Erreur " + reponse.status);
  }
  return donnees;
}

// Crée un élément sans jamais interpréter les données comme du HTML
function el(balise, props = {}, ...enfants) {
  const element = Object.assign(document.createElement(balise), props);
  element.append(...enfants);
  return element;
}
