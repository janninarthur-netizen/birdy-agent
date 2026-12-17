#!/usr/bin/env python3
"""Pôle Birdy Golf : annuaire des parcours de France et pages /parcours/.

Source : Recensement des équipements sportifs (Data ES), ministère des Sports, licence ouverte.
    python3 tools/golfs.py          # reconstruit les données et les pages depuis data/sources/
    python3 tools/golfs.py --maj    # télécharge d'abord la dernière version de la source

Produit :
    data/golfs.json        annuaire compact utilisé par le site, Birdy et /api/depart
    data/villes.json       villes de France (≥ 8 000 habitants) pour la recherche par lieu
    parcours/index.html    recherche, carte et demande de départ
    parcours/<ville>.html  pages « golf autour de … » pour Google
"""
import html
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.parse
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
import pages  # noqa: E402

SITE, TEL = pages.SITE, pages.TEL
e = html.escape
SRC = "data/sources/data-es-golfs.json"
TARIFS = "data/tarifs.json"  # tarifs publics relevés sur les sites officiels des golfs
SOURCE_TXT = "Recensement des équipements sportifs (ministère des Sports), licence ouverte"
GESTION = {"Etablissement privé commercial": "Golf privé", "Association(s)": "Golf associatif", "Commune": "Golf public",
           "EPCI": "Golf public", "Etablissement Public": "Golf public", "Privé non commercial": "Golf privé"}
PETITS = {"de", "du", "des", "la", "le", "les", "et", "en", "sur", "aux", "au", "a", "à", "l", "d"}
SIGLES = {"UGOLF", "UCPA", "BLUEGREEN", "PGA", "EPCI", "SNCF", "ASPTT"}

# Pages « golf autour de … » : ville, rayon (km)
VILLES_SEO = [("Paris", 30), ("Lyon", 40), ("Marseille", 40), ("Bordeaux", 40), ("Toulouse", 40), ("Nice", 40), ("Nantes", 40),
              ("Lille", 40), ("Strasbourg", 40), ("Montpellier", 40), ("Rennes", 40), ("Grenoble", 40), ("Aix-en-Provence", 30),
              ("Annecy", 40), ("Biarritz", 30), ("Tours", 40), ("Dijon", 40), ("Reims", 40), ("Rouen", 40), ("Deauville", 40),
              ("Cannes", 30), ("Avignon", 40), ("La Rochelle", 50), ("Clermont-Ferrand", 40), ("Le Touquet-Paris-Plage", 40),
              # Villes moyennes : au moins 4 golfs (dont 2 en 18 trous) dans le rayon, à plus de 15 km d'une autre page ville
              ("Toulon", 40), ("Saint-Étienne", 40), ("Angers", 40), ("Nîmes", 40), ("Metz", 40), ("Orléans", 40), ("Caen", 40),
              ("Mulhouse", 40), ("Nancy", 40), ("Poitiers", 40), ("Béziers", 40), ("Pau", 40), ("Saint-Nazaire", 40), ("Calais", 40),
              ("Colmar", 40), ("Valence", 40), ("Quimper", 40), ("Bourges", 40), ("Montauban", 40), ("Chambéry", 40), ("Lorient", 40),
              ("Vannes", 40), ("Beauvais", 40), ("La Roche-sur-Yon", 40), ("Arles", 40), ("Albi", 40), ("Les Sables-d'Olonne", 40),
              ("Évreux", 40), ("Saint-Malo", 40), ("Belfort", 40), ("Sète", 40), ("Tarbes", 40), ("Saint-Brieuc", 40),
              ("Valenciennes", 40), ("Arras", 40), ("Thionville", 40), ("Bourg-en-Bresse", 40), ("Chartres", 40),
              ("Thonon-les-Bains", 40), ("Annemasse", 30), ("Haguenau", 40), ("Villefranche-sur-Saône", 30), ("Mâcon", 40),
              ("Agen", 40), ("Vienne", 40), ("Compiègne", 40), ("Dreux", 40), ("Cergy", 25), ("Meaux", 30),
              ("Salon-de-Provence", 30), ("Draguignan", 30), ("Le Havre", 40), ("Le Mans", 50), ("Limoges", 50), ("Besançon", 50),
              ("Perpignan", 50), ("Laval", 50), ("Vichy", 50), ("Saintes", 40), ("Dax", 40), ("Bergerac", 40),
              # Lieux de golf recherchés pour eux-mêmes
              ("Versailles", 20), ("Chantilly", 20), ("Fontainebleau", 30), ("Saint-Tropez", 30), ("Saint-Raphaël", 20),
              ("Hyères", 40), ("Arcachon", 40), ("Soorts-Hossegor", 40), ("La Baule-Escoublac", 30), ("Megève", 40),
              ("Divonne-les-Bains", 30)]


def maj_source():
    """Télécharge les parcours 18 et 9 trous (codes 1202 et 1204), page par page."""
    champs = ("equip_numero,inst_numero,inst_nom,equip_nom,equip_type_code,equip_type_name,inst_adresse,inst_cp,new_name,"
              "new_code,dep_code,dep_nom,reg_nom,equip_x,equip_y,equip_url,equip_prop_type,equip_gest_type,equip_saison,"
              "inst_hs_bool,equip_maj_date")
    base = "https://equipements.sports.gouv.fr/api/explore/v2.1/catalog/datasets/data-es/records?"
    out, total = [], None
    while total is None or len(out) < total:
        q = urllib.parse.urlencode({"where": 'equip_type_code in ("1202","1204")', "select": champs, "limit": 100,
                                    "offset": len(out), "order_by": "equip_numero"})
        for _ in range(20):
            r = subprocess.run(["curl", "-s", "-m", "40", base + q], capture_output=True, text=True)
            try:
                d = json.loads(r.stdout)
                break
            except ValueError:
                time.sleep(5)
        else:
            sys.exit("Téléchargement interrompu")
        total = d["total_count"]
        out += d["results"]
    json.dump(out, open(SRC, "w", encoding="utf8"), ensure_ascii=False)
    print(len(out), "équipements téléchargés")


def joli(nom):
    """« GOLF DE LA COMMANDERIE » -> « Golf de la Commanderie » ; garde les noms déjà bien écrits."""
    nom = re.sub(r"\s+", " ", (nom or "").strip())
    if not nom:
        return nom
    lettres = [c for c in nom if c.isalpha()]
    if lettres and sum(c.isupper() for c in lettres) / len(lettres) < 0.7:
        return nom[0].upper() + nom[1:]
    mots = re.split(r"(\s+|-|'|’)", nom.lower())
    res = []
    for i, m in enumerate(mots):
        if not m or not m.strip() or m in "-'’":
            res.append(m)
        elif m.upper() in SIGLES:
            res.append(m.upper())
        elif i > 0 and m in PETITS:
            res.append(m)
        else:
            res.append(m[0].upper() + m[1:])
    return "".join(res)


def km(a, b, c, d):
    r = math.radians
    x = math.sin(r(c - a) / 2) ** 2 + math.cos(r(a)) * math.cos(r(c)) * math.sin(r(d - b) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(x))


def construire():
    brut = json.load(open(SRC, encoding="utf8"))
    par_inst = {}
    for x in brut:
        if x.get("inst_hs_bool") == "Oui" or not x.get("equip_x"):
            continue
        g = par_inst.setdefault(x["inst_numero"], {"x": x, "t18": 0, "t9": 0, "url": None, "maj": ""})
        g["t18" if x["equip_type_code"] == "1202" else "t9"] += 1
        g["url"] = g["url"] or x.get("equip_url")
        g["maj"] = max(g["maj"], x.get("equip_maj_date") or "")
    golfs, vus = [], {}
    for num, g in par_inst.items():
        x = g["x"]
        nom = joli(x["inst_nom"]) or joli(x["equip_nom"])
        s = pages.slug(nom + " " + x["new_name"])
        if s in vus:
            s += "-" + num[-4:]
        vus[s] = 1
        url = (g["url"] or "").strip()
        if url and not url.startswith("http"):
            url = "https://" + url
        golfs.append({
            "i": num, "s": s, "n": nom, "v": x["new_name"], "cp": x.get("inst_cp") or "", "d": x["dep_code"].zfill(2),
            "dn": x["dep_nom"], "r": x["reg_nom"], "la": round(float(x["equip_y"]), 5), "lo": round(float(x["equip_x"]), 5),
            "t18": g["t18"], "t9": g["t9"], "u": url or None, "a": joli(x.get("inst_adresse") or ""),
            "g": GESTION.get(x.get("equip_gest_type"), "")})
    tarifs = json.load(open(TARIFS, encoding="utf8"))["golfs"]
    for g in golfs:
        t = tarifs.get(g["i"])
        if not t:
            continue
        g["tf"] = {k: v for k, v in {"p": t.get("resume"), "t": t.get("type"), "l": t.get("lignes"), "n": t.get("note"),
                                     "a": t.get("saison"), "s": t.get("source"), "m": t.get("releve")}.items() if v}
        if t.get("site"):
            g["u"] = t["site"]  # adresse officielle vérifiée (celle du recensement est parfois périmée)
    golfs.sort(key=lambda g: (g["r"], g["n"]))
    jour = date.today().isoformat()
    json.dump({"maj": jour, "source": SOURCE_TXT, "golfs": golfs}, open("data/golfs.json", "w", encoding="utf8"),
              ensure_ascii=False, separators=(",", ":"))
    villes = json.load(open("data/sources/villes.json", encoding="utf8"))
    json.dump(villes, open("data/villes.json", "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    return golfs, villes


def trous(g):
    out = []
    if g["t18"]:
        out.append(("18 trous" if g["t18"] == 1 else f"{g['t18']} × 18 trous"))
    if g["t9"]:
        out.append(("9 trous" if g["t9"] == 1 else f"{g['t9']} × 9 trous"))
    return out


def releve(tf):
    """« 2026-11-25 » -> « novembre 2026 »"""
    m = (tf or {}).get("m", "")
    mois = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
    return f"{mois[int(m[5:7]) - 1]} {m[:4]}" if len(m) >= 7 else ""


def badge_tarif(g):
    tf = g.get("tf") or {}
    if tf.get("p"):
        return f'<span class="gt">Green fee {e(tf["p"])}</span>'
    if tf.get("t") == "membres":
        return '<span class="gt gt-m">Réservé aux membres</span>'
    return ""


def suite(tf):
    """Fin de phrase quand le golf ne publie pas de prix."""
    if tf.get("t") == "membres":
        return "Le conseiller vérifie avec le club si un départ est possible, et à quel prix."
    return "Le conseiller vous communique le prix exact pour votre date avant toute réservation."


def bloc_tarif(g):
    """Encadré « Tarifs green fee » de la fiche golf : prix publics relevés sur le site officiel, ou explication."""
    tf = g.get("tf") or {}
    src = (f' <a href="{e(tf["s"])}" target="_blank" rel="noopener nofollow">Source : site officiel du golf</a>, relevé en {releve(tf)}.'
           if tf.get("s") else "")
    if tf.get("l"):
        lignes = "".join(f"<tr><th>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in tf["l"])
        return (f'<div class="gtf"><h2>Tarifs green fee{(" · " + e(tf["a"])) if tf.get("a") else ""}</h2>'
                f'<table class="gtf-t"><tbody>{lignes}</tbody></table>'
                f'<p class="gtf-n">{e(tf.get("n", ""))} Prix publics par joueur, à titre indicatif : le conseiller vous confirme le tarif du jour '
                f'avant toute réservation.{src}</p></div>')
    if tf.get("n"):
        return (f'<div class="gtf"><h2>{"Accès au parcours" if tf.get("t") == "membres" else "Tarifs green fee"}</h2>'
                f'<p class="gtf-n">{e(tf["n"])} {suite(tf)}{src}</p></div>')
    return ""


def faq_prix(g):
    tf = g.get("tf") or {}
    if tf.get("l"):
        det = " ; ".join(f"{a} : {b}" for a, b in tf["l"][:3])
        return (f"D’après le site officiel du golf ({tf.get('a', 'tarifs publics')}, relevé en {releve(tf)}) : {det}. "
                "Le conseiller vous confirme le tarif du jour avant toute réservation.")
    if tf.get("n"):
        return tf["n"] + " " + suite(tf)
    return ("Le tarif dépend du jour, de l’heure et de la saison. Le conseiller se renseigne auprès du golf et vous confirme "
            "le prix exact avant toute réservation.")


def fiche(g, dist=None):
    badges = "".join(f'<span class="gb">{e(t)}</span>' for t in trous(g)) + badge_tarif(g)
    lien = (f'<a class="btn ghost sm" href="{e(g["u"])}" target="_blank" rel="noopener nofollow">Site du golf</a>' if g["u"] else "")
    loin = f'<span class="gd">{dist:.0f} km</span>' if dist is not None else ""
    return (f'<article class="gc"><div class="gc-h"><h3><a href="/parcours/golf/{g["s"]}.html">{e(g["n"])}</a></h3>{loin}</div>'
            f'<p class="gc-v">{e(g["v"])} ({e(g["d"])}) · {e(g["dn"])}</p><div class="gc-b">{badges}'
            f'{"<span class=gg>" + e(g["g"]) + "</span>" if g["g"] else ""}</div>'
            f'<div class="gc-cta"><a class="btn gold sm" href="/parcours/?golf={g["i"]}">Demander un départ</a>{lien}</div></article>')


EXTRA_CSS = '<link rel="stylesheet" href="/parcours/parcours.css">\n<link rel="stylesheet" href="/parcours/pro.css">\n'


def page_app(golfs, maj):
    n18 = sum(1 for g in golfs if g["t18"])
    title = f"Golf en France : réserver un parcours, {len(golfs)} golfs | Birdy Agent"
    desc = (f"Trouvez et réservez votre départ sur l’un des {len(golfs)} golfs de France, dont {n18} avec un parcours 18 trous. "
            "Recherche par ville, demande gratuite.")
    extra = EXTRA_CSS + '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">\n'
    extra += pages.ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": SITE},
        {"@type": "ListItem", "position": 2, "name": "Réserver un parcours", "item": SITE + "parcours/"}]})
    villes = "".join(f'<a href="/parcours/{pages.slug(v)}.html">Golf autour de {e(v)}</a>' for v, _ in VILLES_SEO[:25])
    villes_mini = "".join(f'<a href="/parcours/{pages.slug(v)}.html">{e(v)}</a>' for v, _ in sorted(VILLES_SEO[25:], key=lambda t: pages.slug(t[0])))
    regs = sorted({g["r"] for g in golfs}, key=lambda r: (-sum(1 for g in golfs if g["r"] == r), r))
    regions = "".join(f'<a href="/parcours/region/{pages.slug(r)}.html">{e(r)}<small>{sum(1 for g in golfs if g["r"] == r)} golfs</small></a>' for r in regs)
    faq = [("Comment réserver un parcours de golf avec Birdy Agent ?",
            "Cherchez un golf par ville, département ou région, ou décrivez votre partie à Birdy. Choisissez le parcours, la date, "
            "le créneau et le nombre de joueurs, puis envoyez votre demande de départ. Un conseiller réserve auprès du golf et vous rappelle pour confirmer."),
           ("La réservation est-elle immédiate ?",
            "Pas encore : vous envoyez une demande de départ gratuite. Rien n’est réservé tant que le conseiller ne vous a pas confirmé "
            "l’horaire et le tarif auprès du golf. La réservation en temps réel arrivera avec nos futurs partenaires."),
           ("Combien coûte un green fee en France ?",
            "Le prix dépend du golf, du jour, de l’heure et de la saison. Quand le golf publie ses tarifs, nous les affichons sur sa fiche "
            "et dans la demande de départ ; sinon le conseiller se renseigne. Dans tous les cas, il vous confirme le tarif exact avant "
            "toute réservation. La demande est gratuite."),
           (f"Combien de golfs 18 trous y a-t-il en France ?",
            f"Notre annuaire, issu du recensement officiel des équipements sportifs, compte {len(golfs)} golfs, dont {n18} avec au moins un parcours 18 trous."),
           ("Peut-on réserver pour un groupe ?",
            "Oui, de 1 à 8 joueurs par demande de départ. Pour un séjour golf de groupe avec hôtel, utilisez notre pôle voyages Birdy Travel.")]
    extra += pages.ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in faq]})
    extra += pages.ld({"@context": "https://schema.org", "@type": "Service", "name": "Birdy Golf : demande de départ sur un parcours de golf en France",
                       "serviceType": "Réservation de départs de golf", "areaServed": "FR", "url": SITE + "parcours/",
                       "provider": {"@type": "TravelAgency", "name": "Birdy Agent", "url": SITE, "telephone": "+33616213447"},
                       "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR", "description": "Demande de départ gratuite et sans engagement"}})
    MOSA = [("Bretagne", "/assets/img/p/19896675-960.webp", "Links et parcours face à l’océan"),
            ("Provence-Alpes-Côte d'Azur", "/assets/img/p/14504325-960.webp", "Le golf entre mer et collines"),
            ("Île-de-France", "/assets/img/green-coucher-soleil.webp", "Les parcours autour de Paris"),
            ("Nouvelle-Aquitaine", "/assets/img/p/11662240-960.webp", "Du Pays basque à Bordeaux"),
            ("Auvergne-Rhône-Alpes", "/assets/img/golfeur-bunker.webp", "Lyon, Annecy et les Alpes"),
            ("Corse", "/assets/img/p/31384821-960.webp", "Des parcours spectaculaires")]
    mosaique = "".join(
        f'<a class="gp-tuile" href="/parcours/region/{pages.slug(r)}.html"><img src="{im}" alt="" loading="lazy">'
        f'<span class="gp-tv"></span><span class="gp-tt"><small>{sum(1 for g in golfs if g["r"] == r and g["t18"])} parcours 18 trous</small>'
        f'<b>{e(r)}</b><em>{e(t)}</em><i>Voir les golfs →</i></span></a>' for r, im, t in MOSA)
    chips = "".join(f'<button type="button" data-lieu="{e(l)}">{e(t)}</button>' for t, l in
                    [("Paris", "Paris"), ("Lyon", "Lyon"), ("Bordeaux", "Bordeaux"), ("Côte d’Azur", "Côte d’Azur")])
    out = pages.head(title, desc, "parcours/", SITE + "og.jpg", extra)
    out += f"""<main class="gp">
<section class="hero short gp-hero"><img class="gp-bg" src="/assets/img/green-coucher-soleil.webp" alt="" fetchpriority="high"><div class="veil"></div><div class="in gp-hin"><div class="gp-txt">
  <nav class="crumbs" aria-label="Fil d’Ariane"><a href="/">Accueil</a> › <span>Réserver un parcours</span></nav>
  <p class="tag">Birdy Golf · Réserver un parcours en France</p>
  <h1 class="gp-slogan">Du clic au <em>tee</em>, en un swing.</h1>
  <div class="gp-chat" id="gp-chat">
    <div class="gp-chat-h"><img src="/favicon-96.png" alt="" width="44" height="44"><div><b>Birdy</b><span><i class="gp-dot"></i>Votre concierge golf · répond tout de suite</span></div></div>
    <div class="gp-log" id="gp-say" aria-live="polite"><div class="gm b">Bonjour ! Dites-moi où et quand vous voulez jouer, et à combien : je vous trouve les parcours 18 trous et je transmets votre demande de départ.</div></div>
    <div class="gp-sugg" id="gp-sugg"><button type="button">Samedi matin près de Paris</button><button type="button">Un 18 trous à Bordeaux pour 4</button><button type="button">Jouer près de Nice demain</button></div>
    <form class="gp-ask" id="gp-ask" autocomplete="off">
      <label class="sr" for="gp-q">Votre message à Birdy</label>
      <input id="gp-q" maxlength="400" placeholder="Votre partie, une question golf…">
      <button class="btn gold" type="submit" aria-label="Envoyer">→</button>
    </form>
  </div>
  <div class="gp-chips" id="gp-chips" role="group" aria-label="Recherches rapides"><button type="button" id="gp-moi">◎ Près de moi</button>{chips}</div>
</div>
  <div class="gp-viz" aria-hidden="true"><canvas class="gp-3d" id="gp-3d"></canvas><div class="gp-tip" id="gp-tip" hidden></div></div>
  <p class="gp-cap"><span class="gp-dot"></span>Touchez un golf sur la carte</p>
</div></section>


<section class="gp-regions"><div class="in">
  <p class="gp-k">Explorer par région</p>
  <h2>Où jouer en France ?</h2>
  <div class="gp-mosa">{mosaique}</div>
</div></section>

<section class="band gp-band"><img class="gp-bg2" src="/assets/img/golfeur-bunker.webp" alt="" loading="lazy"><img class="gp-bg3" src="/assets/img/parcours-vue-aerienne.webp" alt="" loading="lazy"><div class="in">
  <div class="gp-app">
  <div class="gp-app-h"><div><p class="gp-k">Birdy Golf</p><h2>Trouvez votre départ</h2></div><p class="gp-app-note">Demande gratuite · un conseiller réserve et confirme l’horaire et le prix</p></div>
  <form class="gp-f" id="gp-f" autocomplete="off">
    <label>Où ?<input name="lieu" id="f-lieu" placeholder="Ville, département ou région" list="f-villes"></label>
    <datalist id="f-villes"></datalist>
    <label>Rayon<select name="rayon"><option value="15">15 km</option><option value="30" selected>30 km</option><option value="50">50 km</option><option value="100">100 km</option></select></label>
    <label>Parcours<select name="trous"><option value="18" selected>18 trous</option><option value="9">9 trous</option><option value="0">Tous</option></select></label>
    <label>Date<input type="date" name="date"></label>
    <label>Créneau<select name="creneau"><option value="">Indifférent</option><option>Matin</option><option>Midi</option><option>Après-midi</option></select></label>
    <label>Joueurs<select name="joueurs"><option>1</option><option selected>2</option><option>3</option><option>4</option><option>5</option><option>6</option><option>7</option><option>8</option></select></label>
    <button class="btn gold" type="submit">Rechercher</button>
  </form>
  <div class="gp-res" id="gp-res">
    <div><p class="gp-count" id="gp-count" aria-live="polite">Indiquez un lieu pour voir les parcours.</p><div class="gp-list gp-grid" id="gp-list"></div>
      <button class="btn ghost gp-plus" id="gp-plus" type="button" hidden>Voir plus de parcours</button></div>
    <div class="gp-map" id="gp-map" aria-label="Carte des parcours"></div>
  </div>
  </div>
  <p class="gp-src">Liste des parcours : {e(SOURCE_TXT)}, mise à jour le {maj}. Un golf manque ou une information est fausse ? Appelez le {TEL}.</p>
</div></section>



<section class="band"><div class="in">
  <h2>Questions fréquentes</h2>
  <div class="faq">{"".join(f"<details><summary>{e(a)}</summary><p>{e(b)}</p></details>" for a, b in faq)}</div>
  <p class="more"><a href="/golf/">Envie d’un séjour golf à l’étranger ? Découvrez Birdy Travel et nos 55 destinations</a></p>
</div></section>

<section class="band tint"><div class="in"><h2>Golfs autour des grandes villes</h2><div class="others plain">{villes}</div>
<h3 class="villes-mini-t">Golfs autour d’autres villes</h3><p class="villes-mini">{villes_mini}</p>
<h2 class="mt">Golfs par région</h2><div class="others">{regions}</div></div></section>
</main>

<dialog class="gp-dlg" id="gp-dlg">
  <form method="dialog" class="gp-x"><button aria-label="Fermer">×</button></form>
  <p class="tag">Demande de départ</p>
  <h2 id="d-nom"></h2><p class="gc-v" id="d-lieu"></p>
  <div class="gp-tarif" id="d-tarif" aria-live="polite"></div>
  <div class="gp-slots" id="d-slots" hidden></div>
  <form id="gp-dep" class="gp-dep">
    <input type="hidden" name="golf">
    <div class="gp-row"><label>Date<input type="date" name="date" required></label>
      <label>Créneau<select name="creneau"><option value="">Indifférent</option><option>Matin</option><option>Midi</option><option>Après-midi</option></select></label>
      <label>Joueurs<select name="joueurs"><option>1</option><option selected>2</option><option>3</option><option>4</option><option>5</option><option>6</option><option>7</option><option>8</option></select></label></div>
    <div class="gp-row"><label id="d-budget">Budget max. / joueur (facultatif)<input name="budget" inputmode="numeric" maxlength="6" placeholder="ex. 80 €"></label>
      <label>Niveau ou index (facultatif)<input name="niveau" maxlength="40" placeholder="ex. index 24"></label></div>
    <div class="gp-row"><label>Prénom<input name="prenom" required maxlength="60" autocomplete="given-name"></label>
      <label>Téléphone<input name="tel" required maxlength="20" inputmode="tel" autocomplete="tel"></label></div>
    <label>E-mail (facultatif)<input name="email" type="email" maxlength="120" autocomplete="email"></label>
    <label>Un détail ? (facultatif)<input name="note" maxlength="300" placeholder="Voiturette, location de clubs, carte verte…"></label>
    <input class="hp" name="site" tabindex="-1" autocomplete="off" aria-hidden="true">
    <label class="gp-ok"><input type="checkbox" name="accord" value="oui" required> J’accepte d’être recontacté au sujet de ma demande (<a href="/mentions-legales">données personnelles</a>).</label>
    <button class="btn gold" type="submit">Envoyer ma demande</button>
    <p class="gp-msg" id="d-msg" aria-live="polite"></p>
  </form>
  <div class="gp-merci" id="d-merci" hidden><h3>Demande envoyée</h3><p>Un conseiller contacte le golf et vous rappelle pour confirmer l’horaire et le tarif. Rien n’est réservé tant qu’il ne vous l’a pas confirmé. Si vous avez indiqué votre e-mail, un récapitulatif vient de vous y être envoyé.</p></div>
</dialog>
<script defer src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script defer src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script defer src="/assets/parcours.js"></script>
<script defer src="/assets/france3d.js"></script>
"""
    out = out.replace('<html lang="fr">', '<html lang="fr" class="pro">', 1)  # thème « pro » (parcours/pro.css)
    return "parcours/index.html", out + pages.foot()


def prix_ville(proches):
    connus = [g for _, g in proches if (g.get("tf") or {}).get("p")]
    if not connus:
        return ("Le prix dépend du golf, du jour, de l’heure et de la saison. Le conseiller se renseigne auprès du golf "
                "et vous confirme le tarif exact avant toute réservation.")
    det = " ; ".join(f"{g['n']} : {g['tf']['p']}" for g in connus)
    return (f"Tarifs publics d’un 18 trous, relevés sur les sites officiels des golfs ({releve(connus[0]['tf'])}) : {det}. "
            "Pour les autres golfs, et pour le tarif du jour, le conseiller vous confirme le prix avant toute réservation.")


def page_ville(nom, rayon, golfs, villes, maj):
    v = next(x for x in villes if x[0] == nom)
    proches = sorted(((km(v[1], v[2], g["la"], g["lo"]), g) for g in golfs), key=lambda t: t[0])
    proches = [(d, g) for d, g in proches if d <= rayon]
    n18 = sum(1 for _, g in proches if g["t18"])
    s = pages.slug(nom)
    path = f"parcours/{s}.html"
    title = f"Golf autour de {nom} : {n18} parcours 18 trous | Birdy Agent"
    if len(title) > 65:
        title = f"Golf autour de {nom} : {n18} parcours 18 trous"
    desc = (f"Les {len(proches)} golfs à moins de {rayon} km de {nom}, dont {n18} avec un parcours 18 trous : distance, adresse, "
            "site web. Demande de départ gratuite, confirmée par un conseiller Birdy Agent.")
    if len(desc) > 160:
        desc = (f"{len(proches)} golfs à moins de {rayon} km de {nom}, dont {n18} en 18 trous : distance, adresse, site web. "
                "Demande de départ gratuite.")
    if len(desc) > 160:
        desc = f"{len(proches)} golfs à moins de {rayon} km de {nom} : distance, adresse, site web. Demande de départ gratuite."
    faq = [(f"Combien y a-t-il de golfs 18 trous autour de {nom} ?",
            f"Nous recensons {n18} golfs avec au moins un parcours 18 trous à moins de {rayon} km de {nom}, "
            f"et {len(proches)} golfs en comptant les parcours 9 trous (source : {SOURCE_TXT})."),
           (f"Combien coûte un green fee autour de {nom} ?", prix_ville(proches)),
           ("Comment réserver un départ ?",
            f"Choisissez un golf, la date, le créneau et le nombre de joueurs, puis envoyez votre demande. Un conseiller réserve "
            f"auprès du golf et vous rappelle pour confirmer. Vous pouvez aussi appeler le {TEL}.")]
    extra = EXTRA_CSS + pages.ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": SITE},
        {"@type": "ListItem", "position": 2, "name": "Réserver un parcours", "item": SITE + "parcours/"},
        {"@type": "ListItem", "position": 3, "name": f"Golf autour de {nom}", "item": SITE + path}]})
    extra += pages.ld({"@context": "https://schema.org", "@type": "ItemList", "name": f"Golfs autour de {nom}",
                       "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {
                           "@type": "GolfCourse", "name": g["n"],
                           "address": {"@type": "PostalAddress", "streetAddress": g["a"], "postalCode": g["cp"],
                                       "addressLocality": g["v"], "addressCountry": "FR"},
                           "geo": {"@type": "GeoCoordinates", "latitude": g["la"], "longitude": g["lo"]},
                           **({"url": g["u"]} if g["u"] else {})}} for i, (_, g) in enumerate(proches[:30])]})
    extra += pages.ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in faq]})
    cartes = "".join(fiche(g, d) for d, g in proches)
    # Les 12 pages ville les plus proches (une liste de 100 villes noierait les liens utiles)
    coords = {}
    for x in villes:
        coords.setdefault(x[0], x)
    voisines = sorted((x for x, _ in VILLES_SEO if x != nom), key=lambda x: km(v[1], v[2], coords[x][1], coords[x][2]))[:12]
    autres = "".join(f'<a href="/parcours/{pages.slug(x)}.html">Golf autour de {e(x)}</a>' for x in voisines)
    q = urllib.parse.urlencode({"lieu": nom, "rayon": rayon})
    out = pages.head(title, desc, path, SITE + "og.jpg", extra)
    out += f"""<main class="gp">
<section class="hero short gp-hero"><img class="gp-bg" src="/assets/img/green-coucher-soleil.webp" alt="" fetchpriority="high"><div class="veil"></div><div class="in">
  <nav class="crumbs" aria-label="Fil d’Ariane"><a href="/">Accueil</a> › <a href="/parcours/">Réserver un parcours</a> › <span>{e(nom)}</span></nav>
  <p class="tag">Birdy Golf</p>
  <h1>Golf autour de {e(nom)}</h1>
  <p class="lead">{len(proches)} golfs à moins de {rayon} km de {e(nom)}, dont {n18} avec un parcours 18 trous. Choisissez votre parcours : un conseiller réserve votre départ.</p>
  <div class="cta"><a class="btn gold" href="/parcours/?{q}">Voir sur la carte et réserver</a></div>
</div></section>
<section class="band"><div class="in">
  <p class="gp-info">Pas encore de réservation instantanée : vous envoyez une <b>demande de départ</b> gratuite, un conseiller réserve auprès du golf et vous confirme l’horaire et le prix.</p>
  <div class="gp-list static">{cartes}</div>
  <p class="gp-src">Source : {e(SOURCE_TXT)}, mise à jour le {maj}.</p>
</div></section>
<section class="band tint"><div class="in">
  <h2>Questions fréquentes</h2>
  <div class="faq">{"".join(f"<details><summary>{e(a)}</summary><p>{e(b)}</p></details>" for a, b in faq)}</div>
</div></section>
<section class="band"><div class="in"><h2>Golfs autour d’autres villes</h2><div class="others plain">{autres}</div>
<p class="more"><a href="/golf/">Envie de partir à l’étranger ? Nos 55 destinations de voyages golf</a></p></div></section>
</main>
"""
    return path, out + pages.foot()


def ecrire(p, h):
    """Écrit une page du pôle Birdy Golf avec le thème « pro » (parcours/pro.css)."""
    if 'class="pro"' not in h[:300]:
        h = h.replace('<html lang="fr">', '<html lang="fr" class="pro">', 1)
    open(p, "w", encoding="utf8").write(h)


def ariane(liens):
    """liens : [(nom, chemin)] ; le dernier n'a pas de lien."""
    html_ = " › ".join(f'<a href="/{c}">{e(n)}</a>' for n, c in liens[:-1]) + f" › <span>{e(liens[-1][0])}</span>"
    ld = pages.ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + c} for i, (n, c) in enumerate(liens)]})
    return html_, ld


def chemin_dep(g):
    return f"parcours/departement/{pages.slug(g['dn'])}.html"


def chemin_reg(r):
    return f"parcours/region/{pages.slug(r)}.html"


def page_golf(g, golfs, villes, maj):
    path = f"parcours/golf/{g['s']}.html"
    tr = trous(g)
    trtxt = " et ".join(tr) if tr else "parcours"
    proches = sorted(((km(g["la"], g["lo"], x["la"], x["lo"]), x) for x in golfs if x is not g), key=lambda t: t[0])[:6]
    grandes = [v for v in villes if v[4] >= 40000 and v[0] != g["v"]]
    vd, vv = min(((km(g["la"], g["lo"], v[1], v[2]), v) for v in grandes), key=lambda t: t[0])
    situ = f"à {max(vd, 1):.0f} km de {vv[0]}"
    quoi = "green fee et réservation" if (g.get("tf") or {}).get("p") else "réserver un départ"
    title = f"{g['n']} ({g['v']}) : {quoi} | Birdy Agent"
    if len(title) > 65:
        title = f"{g['n']} ({g['v']}) : {quoi}"
    if len(title) > 65:
        title = f"{g['n']} ({g['v']}) : réserver un départ"
    if len(title) > 65:
        title = f"{g['n']} : réserver un départ"
    if len(title) > 65:
        title = g['n']
    desc = (f"{g['n']}, golf {('de ' + trtxt) if tr else ''} à {g['v']} ({g['d']}), {situ}. Adresse, itinéraire, golfs à proximité. "
            "Demande de départ gratuite, confirmée par un conseiller Birdy Agent.").replace("  ", " ")
    if len(desc) > 160:
        desc = f"{g['n']} à {g['v']} ({g['d']}) : {trtxt}. Adresse, itinéraire, golfs proches. Demande de départ gratuite."
    if len(desc) > 160:
        desc = desc[:157].rsplit(" ", 1)[0] + "…"
    fil, ld_fil = ariane([("Accueil", ""), ("Réserver un parcours", "parcours/"), (g["r"], chemin_reg(g["r"])),
                          (f"{g['dn']} ({g['d']})", chemin_dep(g)), (g["n"], path)])
    faq = [(f"Comment réserver un départ au {g['n']} ?",
            "Indiquez la date, le créneau et le nombre de joueurs dans votre demande de départ. Un conseiller Birdy Agent réserve "
            f"auprès du golf et vous rappelle pour confirmer l’horaire. Vous pouvez aussi appeler le {TEL}."),
           (f"Combien coûte un green fee au {g['n']} ?", faq_prix(g)),
           (f"Combien de trous compte le {g['n']} ?",
            f"D’après le recensement officiel des équipements sportifs, le {g['n']} propose : {trtxt}.")]
    gc = {"@context": "https://schema.org", "@type": "GolfCourse", "name": g["n"], "url": SITE + path,
          "address": {"@type": "PostalAddress", "streetAddress": g["a"], "postalCode": g["cp"], "addressLocality": g["v"],
                      "addressRegion": g["r"], "addressCountry": "FR"},
          "geo": {"@type": "GeoCoordinates", "latitude": g["la"], "longitude": g["lo"]}}
    if g["u"]:
        gc["sameAs"] = g["u"]
    extra = EXTRA_CSS + ld_fil + pages.ld(gc) + pages.ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in faq]})
    itin = f"https://www.google.com/maps/dir/?api=1&destination={g['la']},{g['lo']}"
    infos = [("Adresse", ", ".join(x for x in [g["a"], f"{g['cp']} {g['v']}".strip()] if x)), ("Parcours", trtxt),
             ("Type", g["g"] or "Golf"), ("Situation", f"{g['v']}, {situ}, {g['dn']} ({g['d']}), {g['r']}")]
    if (g.get("tf") or {}).get("p"):
        infos.insert(2, ("Green fee 18 trous", g["tf"]["p"] + " (tarif public)"))
    lignes = "".join(f"<dt>{e(a)}</dt><dd>{e(b)}</dd>" for a, b in infos if b)
    site = f'<a class="btn ghost sm" href="{e(g["u"])}" target="_blank" rel="noopener nofollow">Site du golf</a>' if g["u"] else ""
    voisins = "".join(fiche(x, d) for d, x in proches)
    coords = {}
    for x in villes:
        coords.setdefault(x[0], x)
    dv, vp = min((km(g["la"], g["lo"], coords[x][1], coords[x][2]) - r, x) for x, r in VILLES_SEO)
    lien_ville = f' · <a href="/parcours/{pages.slug(vp)}.html">Golf autour de {e(vp)}</a>' if dv <= 0 else ""
    out = pages.head(title, desc, path, SITE + "og.jpg", extra)
    out += f"""<main class="gp">
<section class="hero short gp-hero"><img class="gp-bg" src="/assets/img/green-coucher-soleil.webp" alt="" fetchpriority="high"><div class="veil"></div><div class="in">
  <nav class="crumbs" aria-label="Fil d’Ariane">{fil}</nav>
  <p class="tag">Golf · {e(g['v'])} ({e(g['d'])})</p>
  <h1>{e(g['n'])}</h1>
  <p class="lead">{e(trtxt[0].upper() + trtxt[1:])} à {e(g['v'])}, {e(situ)}. Envoyez votre demande de départ : un conseiller réserve auprès du golf et vous confirme l’horaire et le prix.</p>
  <div class="cta"><a class="btn gold" href="/parcours/?golf={g['i']}">Demander un départ</a></div>
</div></section>
<section class="band"><div class="in grid">
  <div class="txt">
    <h2>Informations pratiques</h2>
    <dl class="gi">{lignes}</dl>
    <div class="gc-cta"><a class="btn ghost sm" href="{itin}" target="_blank" rel="noopener nofollow">Itinéraire</a>{site}</div>
    {bloc_tarif(g)}
    <p class="gp-src">Source : {e(SOURCE_TXT)}, mise à jour le {maj}. Une information est fausse ? Appelez le {TEL}.</p>
  </div>
  <aside class="box">
    <h2>Jouer ici</h2>
    <p>Demande de départ gratuite et sans engagement. Rien n’est réservé avant la confirmation du conseiller.</p>
    <a class="btn gold" href="/parcours/?golf={g['i']}">Demander un départ</a>
    <p class="call">Ou appelez-nous<br><b>{TEL}</b></p>
  </aside>
</div></section>
<section class="band tint"><div class="in">
  <h2>Questions fréquentes</h2>
  <div class="faq">{"".join(f"<details><summary>{e(a)}</summary><p>{e(b)}</p></details>" for a, b in faq)}</div>
</div></section>
<section class="band"><div class="in">
  <h2>Golfs à proximité</h2>
  <div class="gp-list static">{voisins}</div>
  <p class="more"><a href="/{chemin_dep(g)}">Tous les golfs : {e(g['dn'])} ({e(g['d'])})</a>{lien_ville}</p>
</div></section>
</main>
"""
    return path, out + pages.foot()


def page_zone(titre_zone, path, liste, fil_liens, sous, maj, intro_lieu):
    n18 = sum(1 for g in liste if g["t18"])
    title = f"Golf {titre_zone} : {len(liste)} golfs, {n18} parcours 18 trous | Birdy Agent"
    if len(title) > 65:
        title = f"Golf {titre_zone} : {n18} parcours 18 trous | Birdy Agent"
    if len(title) > 65:
        title = f"Golf {titre_zone} : {n18} parcours 18 trous"
    desc = (f"Les {len(liste)} golfs {intro_lieu}, dont {n18} avec un parcours 18 trous : adresse, nombre de trous, site web. "
            "Demande de départ gratuite, confirmée par un conseiller Birdy Agent.")
    if len(desc) > 160:
        desc = f"{len(liste)} golfs {intro_lieu}, dont {n18} en 18 trous : adresse, nombre de trous, site web. Demande de départ gratuite."
    if len(desc) > 160:
        desc = f"{len(liste)} golfs {intro_lieu} : adresse, nombre de trous, site web. Demande de départ gratuite."
    fil, ld_fil = ariane(fil_liens)
    liste = sorted(liste, key=lambda g: (-min(g["t18"], 1), g["n"]))
    extra = EXTRA_CSS + ld_fil + pages.ld({"@context": "https://schema.org", "@type": "ItemList", "name": f"Golfs {intro_lieu}",
        "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": SITE + f"parcours/golf/{g['s']}.html", "name": g["n"]}
                            for i, g in enumerate(liste)]})
    sous_html = f'<h2>Par département</h2><div class="others">{sous}</div>' if sous else ""
    faq = [(f"Combien y a-t-il de golfs {intro_lieu} ?",
            f"Nous recensons {len(liste)} golfs {intro_lieu}, dont {n18} avec au moins un parcours 18 trous (source : {SOURCE_TXT})."),
           (f"Comment réserver un départ sur un golf {intro_lieu} ?",
            "Choisissez un golf dans la liste, puis indiquez la date, le créneau et le nombre de joueurs. Un conseiller Birdy Agent "
            f"réserve auprès du golf et vous rappelle pour confirmer l’horaire et le tarif. Vous pouvez aussi appeler le {TEL}."),
           ("La demande de départ est-elle payante ?", "Non, la demande est gratuite et sans engagement. Rien n’est réservé avant la confirmation du conseiller.")]
    extra += pages.ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in faq]})
    faq_html = "".join(f"<details><summary>{e(a)}</summary><p>{e(b)}</p></details>" for a, b in faq)
    out = pages.head(title, desc, path, SITE + "og.jpg", extra)
    out += f"""<main class="gp">
<section class="hero short gp-hero"><img class="gp-bg" src="/assets/img/green-coucher-soleil.webp" alt="" fetchpriority="high"><div class="veil"></div><div class="in">
  <nav class="crumbs" aria-label="Fil d’Ariane">{fil}</nav>
  <p class="tag">Birdy Golf</p>
  <h1>Golf · {e(titre_zone)}</h1>
  <p class="lead">{len(liste)} golfs {e(intro_lieu)}, dont {n18} avec un parcours 18 trous. Choisissez votre parcours : un conseiller réserve votre départ.</p>
</div></section>
<section class="band"><div class="in">
  {sous_html}
  <h2 class="mt">Tous les golfs</h2>
  <div class="gp-list static">{"".join(fiche(g) for g in liste)}</div>
  <p class="gp-src">Source : {e(SOURCE_TXT)}, mise à jour le {maj}.</p>
</div></section>
<section class="band tint"><div class="in"><h2>Questions fréquentes</h2><div class="faq">{faq_html}</div></div></section>
</main>
"""
    return path, out + pages.foot()


if __name__ == "__main__":
    if "--maj" in sys.argv:
        maj_source()
    golfs, villes = construire()
    maj = date.today().strftime("%d/%m/%Y")
    os.makedirs("parcours", exist_ok=True)
    p, h = page_app(golfs, maj)
    ecrire(p, h)
    for nom, rayon in VILLES_SEO:
        p, h = page_ville(nom, rayon, golfs, villes, maj)
        ecrire(p, h)
    for d in ("parcours/golf", "parcours/departement", "parcours/region"):
        os.makedirs(d, exist_ok=True)
    for g in golfs:
        p, h = page_golf(g, golfs, villes, maj)
        ecrire(p, h)
    deps = {}
    for g in golfs:
        deps.setdefault(g["d"], []).append(g)
    for code, liste in deps.items():
        g0 = liste[0]
        p, h = page_zone(f"{g0['dn']} ({code})", chemin_dep(g0), liste,
                         [("Accueil", ""), ("Réserver un parcours", "parcours/"), (g0["r"], chemin_reg(g0["r"])), (f"{g0['dn']} ({code})", chemin_dep(g0))],
                         "", maj, f"du département {g0['dn']} ({code})")
        ecrire(p, h)
    for r in sorted({g["r"] for g in golfs}):
        liste = [g for g in golfs if g["r"] == r]
        ds = sorted({(g["dn"], g["d"]) for g in liste})
        sous = "".join(f'<a href="/{chemin_dep({"dn": dn})}">{e(dn)} ({e(c)})<small>{len(deps[c])} golfs</small></a>' for dn, c in ds) if len(ds) > 1 else ""
        p, h = page_zone(r, chemin_reg(r), liste, [("Accueil", ""), ("Réserver un parcours", "parcours/"), (r, chemin_reg(r))], sous, maj, f"de la région {r}")
        ecrire(p, h)
    print(len(golfs), "pages golf ;", len(deps), "départements ;")
    print(len(golfs), "golfs ;", sum(1 for g in golfs if g["t18"]), "avec un 18 trous ;", len(VILLES_SEO), "pages ville")
