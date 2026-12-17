// Adresse officielle : https://birdyagent.com
// L'ancienne adresse (birdy-agent.pages.dev) et www.birdyagent.com redirigent définitivement vers elle,
// pour que les anciens liens, QR codes et résultats Google continuent de marcher.
// Les appels /api/ ne sont jamais redirigés (une redirection transformerait un envoi de formulaire en simple lecture).
const OFFICIEL = "birdyagent.com";
const ANCIENS = ["birdy-agent.pages.dev", "www.birdyagent.com"];

export async function onRequest({ request, next }) {
  const url = new URL(request.url);
  if (ANCIENS.includes(url.hostname) && !url.pathname.startsWith("/api/")) {
    url.hostname = OFFICIEL;
    url.protocol = "https:";
    return Response.redirect(url.toString(), 301);
  }
  return next();
}
