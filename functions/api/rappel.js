// GET /api/rappel : rappel du matin des demandes encore ouvertes (voir lib/rappel.js).
// Appelé en secours par .github/workflows/rappel.yml : le site l'envoie déjà tout seul à la première visite après 8 h.
// Une seule notification par jour, et la réponse ne contient aucune donnée personnelle :
// un appel extérieur ne peut ni lire les demandes ni spammer.
import { autorise } from "../../lib/demandes.js";
import { garderCleBrevo, rappelDuJour } from "../../lib/rappel.js";

const json = (status, body) => Response.json(body, { status, headers: { "cache-control": "no-store", "x-robots-tag": "noindex" } });

export async function onRequestGet({ request, env, waitUntil }) {
  if (waitUntil) waitUntil(garderCleBrevo(env)); else garderCleBrevo(env);
  // Test manuel : ?force=1 avec le code de suivi en en-tête
  const force = new URL(request.url).searchParams.get("force") === "1" && (await autorise(request, env));
  const r = await rappelDuJour(env, { force });
  return json(r.status, r.body);
}
