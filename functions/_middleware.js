// Adresse officielle : https://birdyagent.com
// L'ancienne adresse (birdy-agent.pages.dev) et www.birdyagent.com redirigent définitivement vers elle,
// pour que les anciens liens, QR codes et résultats Google continuent de marcher.
// Les appels /api/ ne sont jamais redirigés (une redirection transformerait un envoi de formulaire en simple lecture).
//
// En passant, la première visite après 8 h (heure de Paris) déclenche le rappel du matin (lib/rappel.js),
// en arrière-plan : la page n'attend jamais ce travail.
import { rappelEnPassant } from "../lib/rappel.js";

const OFFICIEL = "birdyagent.com";
const ANCIENS = ["birdy-agent.pages.dev", "www.birdyagent.com"];

export async function onRequest({ request, env, next, waitUntil }) {
  const url = new URL(request.url);
  if (!url.pathname.startsWith("/api/")) rappelEnPassant(env, waitUntil);
  if (ANCIENS.includes(url.hostname) && !url.pathname.startsWith("/api/")) {
    url.hostname = OFFICIEL;
    url.protocol = "https:";
    return Response.redirect(url.toString(), 301);
  }
  return next();
}
