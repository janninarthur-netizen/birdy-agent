// Rappel du matin : récapitulatif des demandes encore ouvertes, envoyé une fois par jour sur le téléphone du conseiller (ntfy).
//
// Deux déclencheurs, le premier arrivé gagne :
//  1. functions/_middleware.js, à la première visite du site après 8 h (heure de Paris) : robots de Google
//     et visiteurs passent tous les jours, le rappel part donc le matin sans dépendre d'un service extérieur ;
//  2. GET /api/rappel, appelé par .github/workflows/rappel.yml, en secours (GitHub lance ses tâches
//     programmées avec plusieurs heures de retard, parfois pas du tout).
// La clé KV « rappel:AAAA-MM-JJ » garantit une seule notification par jour.
import { lister, lire } from "./demandes.js";

// Créneau d'envoi, en heures de Paris : rien avant 8 h, rien à partir de 20 h
export const CRENEAU = { debut: 8, fin: 20 };

const OUVERTS = ["nouveau", "a_rappeler", "en_cours"];
const LIB = { nouveau: "nouvelle", a_rappeler: "à rappeler", en_cours: "en cours" };
const SUIVI = "https://birdyagent.com/suivi/";

// Formats préparés une seule fois par instance : la vérification tourne à chaque visite du site
const FORMAT_JOUR = new Intl.DateTimeFormat("fr-CA", { timeZone: "Europe/Paris" }); // AAAA-MM-JJ
const FORMAT_HEURE = new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Paris", hour: "2-digit", hourCycle: "h23" });

export function jourParis(decalage = 0) {
  return FORMAT_JOUR.format(new Date(Date.now() + decalage * 864e5));
}

export function heureParis() {
  return Number(FORMAT_HEURE.formatToParts(new Date(Date.now())).find((p) => p.type === "hour").value);
}

export const dansLeCreneau = (h = heureParis()) => h >= CRENEAU.debut && h < CRENEAU.fin;

// Brevo désactive une clé API restée 90 jours sans servir : un appel de lecture léger,
// fait au moins une fois par jour, la garde active même sans demande reçue.
export function garderCleBrevo(env) {
  if (!env.BREVO_API_KEY) return Promise.resolve();
  return fetch("https://api.brevo.com/v3/smtp/statistics/aggregatedReport?days=1", {
    headers: { "api-key": env.BREVO_API_KEY, accept: "application/json" },
  }).then((r) => { if (!r.ok) console.log("brevo keep-alive", r.status); }, (e) => console.log("brevo keep-alive", String(e)));
}

// Envoie le rappel du jour s'il n'est pas déjà parti. Renvoie { status, body } ; body ne contient aucune donnée personnelle.
// force : test manuel depuis /api/rappel?force=1 (code de suivi exigé par l'appelant), ignore le créneau et la clé du jour.
export async function rappelDuJour(env, { force = false } = {}) {
  if (!env.DEMANDES || !env.NTFY_TOPIC) return { status: 503, body: { erreur: "non_configure" } };
  const aujourdhui = jourParis(), demain = jourParis(1);
  const cleJour = "rappel:" + aujourdhui;
  if (!force && (await env.DEMANDES.get(cleJour))) return { status: 200, body: { ok: true, deja: true } };
  const heure = heureParis();
  if (!force && !dansLeCreneau(heure)) return { status: 200, body: { ok: true, hors_creneau: true, heure } };
  const marquer = () => env.DEMANDES.put(cleJour, "1", { expirationTtl: 3 * 864e2 });

  const toutes = await lister(env, 500);
  const ouvertes = toutes.filter((d) => OUVERTS.includes(d.statut));
  if (!ouvertes.length) { await marquer(); return { status: 200, body: { ok: true, ouvertes: 0 } }; }

  // Détail : ancienneté et départs imminents (lecture des fiches ouvertes uniquement)
  const fiches = (await Promise.all(ouvertes.slice(0, 40).map((d) => lire(env, d.id)))).filter(Boolean);
  const vieilles = fiches.filter((d) => d.statut === "nouveau" && Date.now() - Date.parse(d.cree) > 864e5);
  const urgents = fiches.filter((d) => d.type === "depart" && (d.date === aujourdhui || d.date === demain));
  const compte = OUVERTS.map((s) => [s, ouvertes.filter((d) => d.statut === s).length]).filter(([, n]) => n)
    .map(([s, n]) => n + " " + LIB[s] + (n > 1 && s === "nouveau" ? "s" : ""));

  const lignes = [compte.join(" · ")];
  if (urgents.length) lignes.push("⚠ Départ aujourd’hui ou demain : " + urgents.map((d) => d.prenom + " (" + d.golf.n + ", " + (d.date === aujourdhui ? "aujourd’hui" : "demain") + ")").join(", "));
  if (vieilles.length) lignes.push("En attente depuis plus de 24 h : " + vieilles.map((d) => d.prenom).join(", "));
  const plusAncienne = fiches.reduce((a, d) => (!a || d.cree < a.cree ? d : a), null);
  if (plusAncienne) lignes.push("La plus ancienne : " + plusAncienne.prenom + " · " + (plusAncienne.titre || plusAncienne.type));

  const msg = {
    topic: env.NTFY_TOPIC,
    icon: "https://birdyagent.com/favicon-192.png",
    title: "Bonjour ! " + ouvertes.length + " demande" + (ouvertes.length > 1 ? "s" : "") + " à traiter",
    message: lignes.join("\n"), tags: ["sunrise", "golf"], priority: urgents.length ? 4 : 3,
    click: SUIVI,
    actions: [{ action: "view", label: "Ouvrir le suivi", url: SUIVI }],
  };
  // ntfy limite les envois par serveur (et ceux de Cloudflare sont partagés) : on réessaie,
  // et la journée n'est marquée « faite » qu'une fois la notification vraiment partie.
  let statut = 0;
  for (let essai = 0; essai < 4; essai++) {
    if (essai) await new Promise((ok) => setTimeout(ok, 2500 * essai));
    try {
      const r = await fetch("https://ntfy.sh/", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(msg) });
      statut = r.status;
      if (r.ok) { await marquer(); return { status: 200, body: { ok: true, ouvertes: ouvertes.length, essais: essai + 1 } }; }
      console.error("ntfy rappel " + r.status + " " + (await r.text()).slice(0, 160));
    } catch (e) { statut = -1; console.error("ntfy rappel " + String(e).slice(0, 160)); }
  }
  return { status: 502, body: { ok: false, ouvertes: ouvertes.length, ntfy: statut } };
}

// Déclencheur « en passant », appelé par le middleware à chaque visite : ne bloque jamais la page,
// ne lève jamais d'erreur, et coûte au plus une lecture KV toutes les 10 minutes par instance.
let faitLe = "";      // jour où cette instance a vu le rappel parti (ou rien à envoyer)
let dernierEssai = 0; // dernier essai de cette instance (ms)
const PAUSE = 10 * 60e3;

export function rappelEnPassant(env, waitUntil) {
  try {
    if (!env || !env.DEMANDES || !env.NTFY_TOPIC || typeof waitUntil !== "function") return false;
    const jour = jourParis();
    if (faitLe === jour || Date.now() - dernierEssai < PAUSE || !dansLeCreneau()) return false;
    dernierEssai = Date.now();
    waitUntil(rappelDuJour(env).then((r) => {
      if (r.body.deja || (r.body.ok && !r.body.hors_creneau)) faitLe = jour;
      if (r.body.ok && !r.body.deja && !r.body.hors_creneau) return garderCleBrevo(env);
    }).catch((e) => console.error("rappel en passant " + String(e).slice(0, 160))));
    return true;
  } catch (e) {
    console.error("rappel en passant " + String(e).slice(0, 160));
    return false;
  }
}

// Pour les tests uniquement : remet la mémoire de l'instance à zéro
export function _oublier() { faitLe = ""; dernierEssai = 0; }
