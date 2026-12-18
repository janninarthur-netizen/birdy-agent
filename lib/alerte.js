// E-mail d'alerte envoyé au conseiller à chaque nouvelle demande (en plus de ntfy).
// Envoi par Brevo (BREVO_API_KEY) vers contact@birdyagent.com, qui arrive dans la boîte Gmail.
// « Répondre » écrit directement au client s'il a donné son e-mail.
// N'empêche jamais la demande : une erreur est seulement notée dans les journaux.

import { emailValide } from "./confirmation.js";

const BOITE = { name: "Birdy Agent", email: "contact@birdyagent.com" };
const h = (s) => String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

// a = { titre, texte, actions: [{ label, url }], email (du client), prenom }
export async function envoyerAlerte(env, a) {
  if (!env.BREVO_API_KEY) return false;
  const lignes = String(a.texte || "").split("\n").filter(Boolean);
  const boutons = (a.actions || []).filter((b) => b && b.url).map((b, i) =>
    `<td style="padding:0 8px 8px 0"><a href="${h(b.url)}" style="display:inline-block;padding:12px 20px;border-radius:999px;background:${i === 0 ? "#198754" : "#0E3A31"};color:#FFFFFF;font-size:15px;font-weight:700;text-decoration:none">${h(b.label)}</a></td>`).join("");
  const html = `<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${h(a.titre)}</title></head>
<body style="margin:0;padding:0;background:#EEF5F0;font-family:Arial,Helvetica,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#EEF5F0;padding:20px 12px"><tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#FFFFFF;border-radius:16px;overflow:hidden">
<tr><td style="background:#0E3A31;padding:18px 24px;color:#FFFFFF;font-size:18px;font-weight:700">${h(a.titre)}</td></tr>
<tr><td style="padding:22px 24px">
${lignes.map((l, i) => `<p style="margin:0 0 10px;color:#10261E;font-size:${i === 0 ? 17 : 15}px;line-height:1.45;${i === 0 ? "font-weight:700" : ""}">${h(l)}</p>`).join("")}
<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:14px"><tr>${boutons}</tr></table>
<p style="margin:16px 0 0;color:#5B6E63;font-size:13px;line-height:1.45">${emailValide(a.email) ? "Répondez à cet e-mail pour écrire directement au client." : "Le client n’a pas laissé d’e-mail : appelez-le ou écrivez-lui sur WhatsApp."}</p>
</td></tr></table></td></tr></table></body></html>`;
  try {
    const r = await fetch("https://api.brevo.com/v3/smtp/email", {
      method: "POST",
      headers: { "api-key": env.BREVO_API_KEY, "content-type": "application/json", accept: "application/json" },
      body: JSON.stringify({
        sender: BOITE,
        to: [BOITE],
        replyTo: emailValide(a.email) ? { email: a.email, name: String(a.prenom || "").slice(0, 60) || undefined } : BOITE,
        subject: a.titre,
        htmlContent: html,
        textContent: lignes.join("\n") + "\n\n" + (a.actions || []).map((b) => b.label + " : " + b.url).join("\n"),
        tags: ["alerte"],
      }),
    });
    if (!r.ok) { console.error("Alerte Brevo " + r.status + " " + (await r.text()).slice(0, 200)); return false; }
    return true;
  } catch (e) {
    console.error("Alerte Brevo : " + String(e).slice(0, 200));
    return false;
  }
}
