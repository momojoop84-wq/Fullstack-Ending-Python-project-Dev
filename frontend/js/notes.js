// Format texte des notes : Math[11|13:6] #Francais[8|17:12]
function notesEnTexte(matieres) {
  return Object.entries(matieres)
    .map(([nom, m]) => `${nom}[${m.devoirs.join("|")}:${m.examen}]`).join(" #");
}

function texteEnNotes(texte) {
  const nombre = valeur => {
    const n = Number(valeur.trim().replace(",", "."));
    if (valeur.trim() === "" || !(n >= 0 && n <= 20)) {
      throw new Error(`Note incorrecte « ${valeur} » : de 0 à 20`);
    }
    return n;
  };
  const matieres = {};
  for (const bloc of texte.split("#").map(b => b.trim()).filter(Boolean)) {
    const m = bloc.match(/^([^\[\]]+)\[([^\]:]+):([^\]:]+)\]$/);
    if (!m) throw new Error(`Format attendu : Math[12|14:15], reçu « ${bloc} »`);
    const nom = m[1].trim();
    if (matieres[nom]) throw new Error(`Matière en double : ${nom}`);
    matieres[nom] = { devoirs: m[2].split("|").map(nombre), examen: nombre(m[3]) };
  }
  if (!Object.keys(matieres).length) throw new Error("Saisissez au moins une matière");
  return matieres;
}

// Validation côté navigateur, mêmes règles que le serveur
const REGLES = {
  numero: [/^[\p{L}\p{N}]{1,50}$/u, "Numéro : lettres et chiffres uniquement"],
  code: [/^[A-Z]{3}[0-9]{3}$/, "Code : 3 majuscules puis 3 chiffres"],
  nom: [/^\p{L}.{1,99}$/u, "Nom : au moins 2 caractères"],
  prenom: [/^\p{L}.{2,99}$/u, "Prénom : au moins 3 caractères"],
  date_naissance: [/^\d{1,2}\/\d{1,2}\/\d{4}$/, "Date : JJ/MM/AAAA"],
  classe: [/^[3-6]\s?[A-Da-d]$/, "Classe : de 3A à 6D"],
};

function verifier(champ, valeur) {
  if (champ === "matieres") return texteEnNotes(valeur);
  const [motif, message] = REGLES[champ];
  if (!motif.test(valeur.trim())) throw new Error(message);
  return valeur.trim();
}
