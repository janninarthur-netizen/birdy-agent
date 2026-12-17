// E-mail de confirmation envoyé au client juste après sa demande (séjour, départ, cours),
// seulement s'il a donné son e-mail. Envoi par Brevo, au nom de contact@birdyagent.com.
//
// Réglage dans Cloudflare : Workers & Pages → birdy-agent → Settings → Variables and Secrets
//   BREVO_API_KEY (type Secret) : clé API Brevo (Brevo → SMTP & API → Clés API).
// Sans cette clé, rien n'est envoyé et le site fonctionne comme avant.
// L'envoi ne bloque jamais la demande : en cas d'erreur, elle est seulement notée dans les journaux.

import { TEL_AGENCE } from "./messages.js";

const EXPEDITEUR = { name: "Birdy Agent", email: "contact@birdyagent.com" };
const SITE = "https://birdyagent.com";
const WA = "https://wa.me/33616213447";
const JOURS = ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"];
const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];

export const emailValide = (e) => /^[^\s@<>"',;]{1,64}@[^\s@<>"',;]+\.[a-z]{2,}$/i.test(String(e || ""));

const h = (s) => String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const preciser = (v) => !v || /préciser|définir/i.test(v);
const pluriel = (n, mot) => n + " " + mot + (n > 1 ? "s" : "");

function dateLongue(iso) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(iso || "")) return iso || "";
  const j = new Date(iso + "T12:00:00Z");
  return JOURS[j.getUTCDay()] + " " + j.getUTCDate() + " " + MOIS[j.getUTCMonth()] + " " + j.getUTCFullYear();
}

// Contenu selon le type de demande : objet, phrase d'accueil, récapitulatif, suite
export function contenu(d) {
  if (d.type === "depart") {
    const g = d.golf || {};
    return {
      objet: "Votre demande de départ est bien reçue · " + g.n,
      intro: "Nous avons bien reçu votre demande de départ. Voici son récapitulatif :",
      lignes: [
        ["Golf", g.n + (g.v ? " (" + g.v + ")" : "")],
        ["Date", dateLongue(d.date)],
        ["Créneau", d.creneau && !/indiff/i.test(d.creneau) ? d.creneau : "Indifférent"],
        ["Joueurs", String(d.joueurs || 1)],
        d.budget ? ["Budget max. par joueur", d.budget + (/€/.test(d.budget) ? "" : " €")] : null,
        d.niveau ? ["Niveau", d.niveau] : null,
        d.note ? ["Précision", d.note] : null,
      ],
      suite: "Un conseiller contacte le golf et vous rappelle pour confirmer l’horaire et le tarif. Rien n’est réservé tant qu’il ne vous l’a pas confirmé.",
    };
  }
  if (d.type === "cours") {
    const ou = d.golf ? d.golf.n + (d.golf.v ? " (" + d.golf.v + ")" : "") : d.lieu;
    return {
      objet: "Votre demande de cours de golf est bien reçue",
      intro: "Nous avons bien reçu votre demande de cours. Voici son récapitulatif :",
      lignes: [
        ["Type de cours", d.type_cours],
        ["Où", ou],
        ["Niveau", d.niveau],
        ["Élèves", String(d.eleves || 1)],
        d.dispos ? ["Disponibilités", d.dispos] : null,
        d.objectif ? ["Objectif", d.objectif] : null,
        d.budget ? ["Budget", d.budget] : null,
        d.note ? ["Précision", d.note] : null,
      ],
      suite: "Un conseiller cherche l’enseignant disponible et vous rappelle pour confirmer l’horaire et le tarif. Rien n’est réservé tant qu’il ne vous l’a pas confirmé.",
    };
  }
  return {
    objet: "Votre demande de séjour golf est bien reçue",
    intro: "Nous avons bien reçu votre demande de séjour golf. Voici son récapitulatif :",
    lignes: [
      ["Destination", preciser(d.destination) ? "À préciser ensemble" : d.destination],
      ["Groupe", preciser(d.groupe) ? "À préciser" : d.groupe],
      ["Période", preciser(d.periode) ? "À préciser" : d.periode],
      preciser(d.budget) ? null : ["Budget par personne", d.budget],
      d.note ? ["Précision", d.note] : null,
    ],
    suite: "Un conseiller vous recontacte pour affiner votre projet, puis vous envoie une proposition sur mesure, gratuite et sans engagement.",
  };
}

export function rendu(d) {
  const c = contenu(d);
  const lignes = c.lignes.filter((l) => l && l[1]);
  const bonjour = "Bonjour " + (d.prenom || "") + ",";
  const contact = "Une question, une précision ? Répondez simplement à cet e-mail, ou appelez-nous au " + TEL_AGENCE.replace(/ /g, "\u00a0") + " (téléphone et WhatsApp).";

  const texte = [bonjour, "", c.intro, "", ...lignes.map((l) => "- " + l[0] + " : " + l[1]), "", c.suite, "", contact, "", "À très vite,", "Birdy Agent – Le golf sur mesure", SITE].join("\n");

  const rangs = lignes.map((l) =>
    '<tr><td style="padding:8px 12px 8px 0;color:#5B6E63;font-size:14px;vertical-align:top;white-space:nowrap">' + h(l[0]) +
    '</td><td style="padding:8px 0;color:#14281F;font-size:15px;font-weight:600">' + h(l[1]) + "</td></tr>").join("");

  const html = `<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${h(c.objet)}</title></head>
<body style="margin:0;padding:0;background:#EEF5F0;font-family:Arial,Helvetica,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#EEF5F0;padding:24px 12px"><tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#FBFBF8;border-radius:16px;overflow:hidden">
<tr><td style="background:#0F5132;padding:24px 28px" align="left">
<table role="presentation" cellpadding="0" cellspacing="0"><tr>
<td style="padding-right:14px"><img src="${SITE}/favicon-192.png" width="52" height="52" alt="Birdy Agent" style="display:block;border-radius:50%"></td>
<td><div style="color:#F7F4EC;font-size:18px;font-weight:700;letter-spacing:2px">BIRDY AGENT</div><div style="color:#CFE3D7;font-size:13px;margin-top:4px">Le golf sur mesure</div></td>
</tr></table></td></tr>
<tr><td style="padding:28px">
<p style="margin:0 0 14px;color:#14281F;font-size:16px">${h(bonjour)}</p>
<p style="margin:0 0 16px;color:#14281F;font-size:15px;line-height:1.5">${h(c.intro)}</p>
<table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;border-top:1px solid #DCE8E0;border-bottom:1px solid #DCE8E0;margin-bottom:18px">${rangs}</table>
<p style="margin:0 0 18px;color:#14281F;font-size:15px;line-height:1.5">${h(c.suite)}</p>
<p style="margin:0 0 22px;color:#44584D;font-size:14px;line-height:1.5">${h(contact)}</p>
<table role="presentation" cellpadding="0" cellspacing="0"><tr><td style="background:#198754;border-radius:999px"><a href="${WA}" style="display:inline-block;padding:12px 22px;color:#FFFFFF;font-size:15px;font-weight:700;text-decoration:none">Nous écrire sur WhatsApp</a></td></tr></table>
<p style="margin:24px 0 0;color:#14281F;font-size:15px">À très vite,<br><b>Birdy Agent</b></p>
</td></tr>
<tr><td style="background:#EAF4EE;padding:16px 28px;color:#5B6E63;font-size:12px;line-height:1.5">
Vous recevez cet e-mail parce que vous avez fait une demande sur <a href="${SITE}" style="color:#0F5132">birdyagent.com</a>. Aucun autre e-mail ne vous sera envoyé sans votre accord.
</td></tr>
</table></td></tr></table></body></html>`;

  return { objet: c.objet, html, texte };
}

// Envoie la confirmation ; renvoie true si Brevo l'a acceptée
export async function envoyerConfirmation(env, d) {
  if (!env.BREVO_API_KEY || !emailValide(d.email)) return false;
  try {
    const m = rendu(d);
    const r = await fetch("https://api.brevo.com/v3/smtp/email", {
      method: "POST",
      headers: { "api-key": env.BREVO_API_KEY, "content-type": "application/json", accept: "application/json" },
      body: JSON.stringify({
        sender: EXPEDITEUR,
        replyTo: EXPEDITEUR,
        to: [{ email: d.email, name: String(d.prenom || "").slice(0, 60) || undefined }],
        subject: m.objet,
        htmlContent: m.html,
        textContent: m.texte,
        tags: ["confirmation", d.type || "voyage"],
      }),
    });
    if (!r.ok) { console.error("Brevo " + r.status + " " + (await r.text()).slice(0, 200)); return false; }
    return true;
  } catch (e) {
    console.error("Brevo : " + String(e).slice(0, 200));
    return false;
  }
}
