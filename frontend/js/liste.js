const $ = id => document.getElementById(id);
const CHAMPS = ["numero", "code", "nom", "prenom", "date_naissance", "classe", "matieres"];
let page = 1;
let lignes = [];
let demande = 0; // ignore les réponses arrivées en retard

function message(texte, erreur = false) {
  $("message").textContent = texte;
  $("message").className = erreur ? "erreur" : "";
}

const texteDe = (etu, champ) => champ === "matieres" ? notesEnTexte(etu.matieres) : etu[champ];
const modifiable = etu => etu.source === "DB" && !etu.archive;

function contenu(etu, champ) {
  if (champ !== "matieres") return etu[champ];
  const notes = Object.entries(etu.matieres);
  const pastilles = notes.map(([nom, m]) => el("span", {
    className: "pastille" + (m.moyenne < 10 ? " faible" : ""),
  }, `${nom} ${m.moyenne?.toFixed(1) ?? "-"}`));
  const details = notes.map(([nom, m]) =>
    el("div", {}, `${nom} : devoirs ${m.devoirs.join(", ")} ; examen ${m.examen}`));
  return el("details", {}, el("summary", {}, ...pastilles), ...details);
}

async function charger(nouvellePage = page) {
  const courante = ++demande;
  const params = new URLSearchParams({ page: nouvellePage, limit: $("limit").value });
  for (const id of ["q", "champ", "classe", "source", "validite", "vue"]) params.set(id, $(id).value);
  try {
    const reponse = await api("/etudiants?" + params);
    if (courante !== demande) return;
    const pages = Math.max(1, Math.ceil(reponse.total / reponse.page_size));
    if (nouvellePage > pages) return charger(pages);
    page = nouvellePage;
    lignes = reponse.data;
    afficher(reponse.total, pages);
  } catch (e) {
    message(e.message, true);
  }
}

function afficher(total, pages) {
  const archives = $("vue").value === "archives";
  $("archiver").hidden = $("importer").hidden = archives;
  $("restaurer").hidden = !archives;
  $("tout").checked = false;
  $("lignes").replaceChildren(...lignes.map(ligne));
  if (!lignes.length) {
    $("lignes").append(el("tr", {}, el("td", { colSpan: 11 }, "Aucun étudiant ne correspond.")));
  }

  const bouton = (libelle, cible, inactif) => el("button", {
    textContent: libelle, disabled: inactif, onclick: () => charger(cible),
    className: cible === page && libelle === String(cible) ? "actif" : "",
  });
  const numeros = [...new Set([1, page - 2, page - 1, page, page + 1, page + 2, pages])]
    .filter(n => n >= 1 && n <= pages);
  $("pagination").replaceChildren(
    bouton("Précédent", page - 1, page <= 1),
    ...numeros.flatMap((n, i) => [
      ...(i && n - numeros[i - 1] > 1 ? [el("span", {}, "…")] : []),
      bouton(String(n), n, false),
    ]),
    bouton("Suivant", page + 1, page >= pages),
    el("span", {}, `${total} résultat(s)`));
}

function ligne(etu, index) {
  const coche = el("input", { type: "checkbox", className: "selection", value: index });
  coche.setAttribute("aria-label", "Sélectionner " + etu.numero);
  const tr = el("tr", {},
    el("td", {}, coche),
    el("td", {}, el("span", { className: "source " + etu.source }, etu.source),
      ...(etu.valide ? [] : [el("div", { className: "invalide" }, "Invalide : " + etu.erreurs.join(", "))])));

  for (const champ of CHAMPS) {
    const td = el("td", { className: champ === "matieres" ? "matieres" : "" }, contenu(etu, champ));
    if (modifiable(etu)) {
      td.classList.add("editable");
      td.tabIndex = 0;
      td.ondblclick = () => editerCellule(td, etu, champ);
      td.onkeydown = e => { if (e.key === "Enter" && e.target === td) editerCellule(td, etu, champ); };
    }
    tr.append(td);
  }
  tr.append(el("td", { className: etu.moyenne_generale < 10 && etu.moyenne_generale != null ? "invalide" : "" },
    etu.moyenne_generale == null ? "-" : etu.moyenne_generale.toFixed(2)));

  const derniere = el("td");
  if (modifiable(etu)) {
    const mode = el("input", { type: "checkbox", onchange: () => editerLigne(tr, etu, mode.checked) });
    mode.setAttribute("aria-label", "Mode édition " + etu.numero);
    derniere.append(mode);
  } else if (!etu.valide) {
    derniere.append(el("button", { textContent: "Corriger", onclick: () => ouvrir(etu) }));
  }
  tr.append(derniere);
  return tr;
}

function champSaisie(etu, champ) {
  const saisie = el(champ === "matieres" ? "textarea" : "input", { value: texteDe(etu, champ) });
  saisie.name = champ;
  return saisie;
}

async function enregistrer(etu, modifications) {
  if (Object.keys(modifications).length) {
    await api("/etudiants/" + etu.id, "PATCH", modifications);
    message("Modification enregistrée.");
  }
  await charger();
}

function editerCellule(td, etu, champ) {
  if (td.querySelector("input, textarea")) return;
  const saisie = champSaisie(etu, champ);
  const annuler = () => { td.replaceChildren(contenu(etu, champ)); };
  saisie.onkeydown = async e => {
    if (e.key === "Escape") { e.stopPropagation(); annuler(); td.focus(); }
    if (e.key !== "Enter" || e.shiftKey) return;
    e.preventDefault();
    e.stopPropagation();
    try {
      const inchange = saisie.value === texteDe(etu, champ);
      await enregistrer(etu, inchange ? {} : { [champ]: verifier(champ, saisie.value) });
    } catch (err) {
      message(err.message, true);
    }
  };
  td.replaceChildren(saisie);
  saisie.focus();
}

function editerLigne(tr, etu, actif) {
  const cellules = [...tr.children].slice(2, 2 + CHAMPS.length);
  const derniere = tr.lastElementChild;
  if (!actif) {
    cellules.forEach((td, i) => { td.replaceChildren(contenu(etu, CHAMPS[i])); });
    derniere.querySelector("button")?.remove();
    return;
  }
  cellules.forEach((td, i) => td.replaceChildren(champSaisie(etu, CHAMPS[i])));
  derniere.append(el("button", {
    textContent: "Enregistrer",
    onclick: async () => {
      try {
        const modifications = {};
        cellules.forEach((td, i) => {
          const champ = CHAMPS[i], valeur = td.firstChild.value;
          if (valeur !== texteDe(etu, champ)) modifications[champ] = verifier(champ, valeur);
        });
        await enregistrer(etu, modifications);
      } catch (err) {
        message(err.message, true);
      }
    },
  }));
}

const selection = () => [...document.querySelectorAll(".selection:checked")].map(c => lignes[c.value]);

async function actionGroupee(filtre, chemin, corps, confirmation, bilan) {
  const choisis = selection().filter(filtre);
  if (!choisis.length) return message("Cochez au moins une ligne concernée par cette action.", true);
  if (confirmation && !confirm(`${confirmation} ${choisis.length} étudiant(s) ?`)) return;
  try {
    const resultat = await api(chemin, "POST", corps(choisis));
    message(bilan(resultat));
    await charger();
  } catch (e) {
    message(e.message, true);
  }
}

$("importer").onclick = () => actionGroupee(
  e => e.source === "JSON" && e.valide, "/etudiants/importer", c => ({ refs: c.map(e => e.ref) }),
  null, r => `${r.importes} importé(s), ${r.doublons} doublon(s), ${r.erreurs} erreur(s).`);
$("archiver").onclick = () => actionGroupee(
  e => e.source === "DB", "/etudiants/archiver", c => ({ ids: c.map(e => e.id) }),
  "Archiver", r => `${r.nombre} étudiant(s) archivé(s).`);
$("restaurer").onclick = () => actionGroupee(
  e => e.source === "DB", "/etudiants/restaurer", c => ({ ids: c.map(e => e.id) }),
  null, r => `${r.nombre} étudiant(s) restauré(s).`);
$("tout").onchange = () => document.querySelectorAll(".selection")
  .forEach(c => { c.checked = $("tout").checked; });

// Ajout, et correction d'une ligne invalide (formulaire prérempli)
function ouvrir(etu) {
  $("formulaire").reset();
  $("erreur-formulaire").textContent = "";
  if (etu) CHAMPS.forEach(c => { $("formulaire").elements[c].value = texteDe(etu, c); });
  $("dialogue").showModal();
}
$("ajouter").onclick = () => ouvrir();
$("fermer").onclick = () => $("dialogue").close();
$("formulaire").onsubmit = async e => {
  e.preventDefault();
  try {
    const corps = {};
    CHAMPS.forEach(c => { corps[c] = verifier(c, $("formulaire").elements[c].value); });
    await api("/etudiants", "POST", corps);
    $("dialogue").close();
    message("Étudiant ajouté.");
    await charger();
    chargerClasses();
  } catch (err) {
    $("erreur-formulaire").textContent = err.message;
  }
};

async function chargerClasses() {
  try {
    const choisie = $("classe").value;
    const classes = await api("/classes");
    $("classe").replaceChildren(el("option", { value: "" }, "Toutes les classes"),
      ...classes.map(c => el("option", {}, c)));
    $("classe").value = choisie;
  } catch (e) {
    message(e.message, true);
  }
}

let attente;
$("q").oninput = () => { clearTimeout(attente); attente = setTimeout(() => charger(1), 300); };
for (const id of ["champ", "classe", "source", "validite", "vue", "limit"]) {
  $(id).onchange = () => { message(""); charger(1); };
}

chargerClasses();
charger(1);
function majBoutons() {
  const choisis = selection();
  $("importer").disabled = !choisis.some(e => e.source === "JSON" && e.valide);
  $("archiver").disabled = !choisis.some(e => e.source === "DB");
  $("restaurer").disabled = !choisis.some(e => e.source === "DB");
}
document.querySelector("table").addEventListener("change", majBoutons);
new MutationObserver(majBoutons).observe($("lignes"), { childList: true });
majBoutons();

$("reinitialiser").onclick = () => {
  clearTimeout(attente);
  const defauts = { q: "", champ: "tous", classe: "", source: "", validite: "valide", vue: "actifs" };
  Object.entries(defauts).forEach(([id, valeur]) => { $(id).value = valeur; });
  message("");
  charger(1);
};

let effacement;
new MutationObserver(() => {
  clearTimeout(effacement);
  if ($("message").className !== "erreur") {
    effacement = setTimeout(() => { $("message").textContent = ""; }, 4000);
  }
}).observe($("message"), { childList: true });