"""Module « Séance 3 : Surveillance », du chapitre Programmation sécurisée.

La troisième séance du cours de sécurité avec Python, vue du côté de
celui qui surveille son serveur Web : ce que laisse lire le HTTP en
clair, reconnaître une requête parmi les paquets capturés, repérer les
SYN, compter par source ou en tout, régler un seuil et donner l'alerte.

Les exercices sont de courts scripts Python, comme ceux des séances 1 et
2. Aucun n'écoute ni n'envoie quoi que ce soit : les paquets capturés y
sont écrits en dur, et l'attaque n'apparaît que par les traces qu'elle
laisse. La sortie est recalculée ici en Python pur, sans importer Scapy.

Le décor reste la Torréfaction Orvane et son portail du personnel, sur
le réseau inventé de la séance 2 : on ne reprend ni les données ni les
solutions de l'atelier.
"""

from ..engine import Module, Pattern, _opts, debug_pattern, \
    one_line_per_blank, predict_from, qcm_pattern
from .qcm_docker import _tourner

SERVEUR = "10.20.7.5"


def _ip(n):
    return "10.20.7.%d" % n


def _cas(donnees):
    """Un tirage par jeu de données : la cible d'un élève reste la même."""
    return (("cas", 0, len(donnees) - 1),)


def _vrai(valeur):
    return lambda *_args: valeur


# --------------------------------------------------------------------------
# La première ligne d'une requête
# --------------------------------------------------------------------------

REQUETES = (
    (("GET", "/catalogue"), ("POST", "/connexion"), ("GET", "/aide")),
    (("GET", "/"), ("GET", "/planning"), ("POST", "/conges")),
    (("POST", "/connexion"), ("GET", "/annuaire"), ("GET", "/menu")),
    (("GET", "/stocks"), ("POST", "/commande"), ("GET", "/contact")),
)


def _requete_rows(p, get):
    out = []
    for verbe, chemin in REQUETES[p["cas"]]:
        morceaux = [verbe, chemin, "HTTP/1.1"]
        out.append("%s %s" % (morceaux[get("i")()], morceaux[get("j")()]))
    return out


def _charges(p):
    hote = "Host: portail.orvane.example"
    return "\n".join(
        '    b"%s %s HTTP/1.1\\r\\n%s\\r\\n\\r\\n",' % (verbe, chemin, hote)
        for verbe, chemin in REQUETES[p["cas"]])


def _indices():
    return _opts(("a", "0", _vrai(0)), ("b", "1", _vrai(1)),
                 ("c", "2", _vrai(2)), ("d", "-1", _vrai(-1)))


REQUETE = Pattern(
    key="surv_requete",
    name="La première ligne d'une requête",
    brief="Afficher le verbe et le chemin de chaque requête HTTP capturée.",
    why="Une requête HTTP capturée est du texte ordinaire : aucune clé "
        "n'est nécessaire pour la lire.",
    lesson=(
        "Les données d'un paquet, sa **charge utile**, sont dans la couche "
        "`Raw`. Pour une requête HTTP, c'est du texte.",
        "La première ligne s'écrit `VERBE CHEMIN VERSION` : "
        "`GET /aide HTTP/1.1`.",
        "`split()` la coupe aux espaces. Le premier morceau a l'indice 0.",
    ),
    dims=_cas(REQUETES),
    derive=lambda p: {"charges": _charges(p)},
    tpl="""# Les charges utiles (couche Raw) des requêtes vues sur le port 80
charges = [
@charges@
]
for charge in charges:
    premiere = charge.decode().splitlines()[0]
    morceaux = premiere.split()
    print(morceaux[@i@], morceaux[@j@])""",
    blanks={
        "i": ("Premier morceau affiché", _indices()),
        "j": ("Second morceau affiché", _indices()),
    },
    ref={"i": "a", "j": "b"},
    rows=_requete_rows,
    level=1,
)


# --------------------------------------------------------------------------
# HTTP ou HTTPS
# --------------------------------------------------------------------------

ADRESSES = (
    ("http://portail.orvane.example/connexion",
     "https://portail.orvane.example/connexion",
     "http://intranet.orvane.example/aide"),
    ("https://boutique.orvane.example/panier",
     "http://boutique.orvane.example/panier",
     "https://paie.orvane.example/"),
    ("http://stock.orvane.example/", "https://stock.orvane.example/",
     "http://imprimante.orvane.example/etat"),
    ("https://webmail.orvane.example/", "http://planning.orvane.example/",
     "https://portail.orvane.example/"),
)


def _https_rows(p, get):
    ports = {"http": get("p_http")(), "https": get("p_https")()}
    clair = get("clair")()
    out = []
    for url in ADRESSES[p["cas"]]:
        schema = url.split("://")[0]
        out.append("%s → port %d %s" % (url, ports[schema],
                                        "en clair" if schema == clair
                                        else "chiffré"))
    return out


HTTPS = Pattern(
    key="surv_https",
    name="En clair ou chiffré",
    brief="Donner, pour chaque adresse, le port par défaut et dire si le "
          "contenu circule en clair ou chiffré.",
    why="Une lettre dans l'adresse décide si un curieux peut lire ce "
        "que vous envoyez.",
    lesson=(
        "**HTTP** utilise le port **80** : requêtes et réponses circulent "
        "en clair.",
        "**HTTPS**, c'est HTTP dans un tunnel **TLS**, sur le port "
        "**443** : le contenu est chiffré.",
        "Le début de l'adresse, avant `://`, dit lequel des deux est "
        "utilisé.",
    ),
    dims=_cas(ADRESSES),
    derive=lambda p: {"adresses": "\n".join(
        '    "%s",' % url for url in ADRESSES[p["cas"]])},
    tpl="""PORTS = {"http": @p_http@, "https": @p_https@}

adresses = [
@adresses@
]
for url in adresses:
    schema = url.split("://")[0]
    nature = "en clair" if schema == @clair@ else "chiffré"
    print(url, "→ port", PORTS[schema], nature)""",
    blanks={
        "p_http": ("Port de HTTP", _opts(
            ("a", "80", _vrai(80)), ("b", "443", _vrai(443)),
            ("c", "22", _vrai(22)), ("d", "8080", _vrai(8080)))),
        "p_https": ("Port de HTTPS", _opts(
            ("a", "443", _vrai(443)), ("b", "80", _vrai(80)),
            ("c", "22", _vrai(22)), ("d", "8443", _vrai(8443)))),
        "clair": ("Protocole en clair", _opts(
            ("a", '"http"', _vrai("http")),
            ("b", '"https"', _vrai("https")))),
    },
    ref={"p_http": "a", "p_https": "a", "clair": "a"},
    rows=_https_rows,
    level=1,
)


# --------------------------------------------------------------------------
# Reconnaître une requête HTTP
# --------------------------------------------------------------------------

# Les sortes de paquets capturés : données, TCP, port de destination,
# port source. Le nom est celui qu'affiche le script.
SORTES = {
    "requête": (True, True, 80, 51000),
    "réponse": (True, True, 51000, 80),
    "ouverture": (False, True, 80, 51002),
    "dns": (True, False, 53, 53000),
    "autre_port": (True, True, 8080, 51004),
}

ORDRES = (
    ("requête", "réponse", "ouverture", "dns", "autre_port"),
    ("ouverture", "requête", "dns", "réponse", "autre_port"),
    ("réponse", "autre_port", "requête", "ouverture", "dns"),
    ("dns", "ouverture", "réponse", "autre_port", "requête"),
)

CLIENT = _ip(21)


def _paquet_scapy(nom):
    donnees, tcp, dport, sport = SORTES[nom]
    if not tcp:
        return ('IP(src="%s", dst="10.20.7.1") / UDP(sport=%d, dport=%d)'
                ' / Raw(b"orvane")' % (CLIENT, sport, dport))
    sens = ((CLIENT, SERVEUR) if dport != 51000 else (SERVEUR, CLIENT))
    couches = 'IP(src="%s", dst="%s") / TCP(sport=%d, dport=%d' % (
        sens + (sport, dport))
    if not donnees:
        return couches + ', flags="S")'
    charge = "HTTP/1.1 200 OK" if sport == 80 else "GET / HTTP/1.1"
    return couches + ') / Raw(b"%s")' % charge


def _paquets(p, ordres):
    return "\n".join('    ("%s",\n     %s),' % (nom, _paquet_scapy(nom))
                     for nom in ordres[p["cas"]])


def _est_http(nom, donnees, port):
    a_donnees, tcp, dport, sport = SORTES[nom]
    return bool(donnees(a_donnees) and tcp
                and {"dport": dport, "sport": sport}[port] == 80)


def _est_http_rows(p, get):
    return ["%s %s" % (nom, _est_http(nom, get("donnees"), get("port")()))
            for nom in ORDRES[p["cas"]]]


EST_HTTP = Pattern(
    key="surv_est_http",
    name="Reconnaître une requête HTTP",
    brief="Parmi les paquets capturés, ne reconnaître que les requêtes HTTP "
          "envoyées au serveur : des données, en TCP, vers le port 80.",
    why="Le filtre `tcp port 80` laisse passer les requêtes et les "
        "réponses. C'est au script de trier.",
    lesson=(
        "`paquet.haslayer(Raw)` : le paquet porte des données. Un SYN "
        "n'en porte pas.",
        "`dport` est le port de **destination**. Une requête va **vers** "
        "le port 80 ; la réponse du serveur part **du** port 80 "
        "(`sport`).",
        "Les trois conditions sont reliées par `and` : il les faut toutes.",
    ),
    dims=_cas(ORDRES),
    derive=lambda p: {"paquets": _paquets(p, ORDRES)},
    tpl="""from scapy.all import IP, TCP, UDP, Raw

# Les paquets capturés sur le serveur, nommés pour la lecture
paquets = [
@paquets@
]


def est_http(paquet):
    return bool(@donnees@ and paquet.haslayer(TCP)
                and paquet[TCP].@port@ == 80)


for nom, paquet in paquets:
    print(nom, est_http(paquet))""",
    blanks={
        "donnees": ("Première condition", _opts(
            ("a", "paquet.haslayer(Raw)", lambda a_donnees: a_donnees),
            ("b", "paquet.haslayer(IP)", lambda a_donnees: True),
            ("c", "not paquet.haslayer(Raw)",
             lambda a_donnees: not a_donnees),
            ("d", "True", lambda a_donnees: True),
        )),
        "port": ("Port testé", _opts(
            ("a", "dport", _vrai("dport")),
            ("b", "sport", _vrai("sport")),
        )),
    },
    ref={"donnees": "a", "port": "a"},
    rows=_est_http_rows,
    level=2,
)


# --------------------------------------------------------------------------
# Lire un champ dans une requête
# --------------------------------------------------------------------------

# La clé cherchée, puis trois contenus capturés : la valeur suivie d'un
# « & », la valeur en fin de ligne, la clé absente.
CHAMPS = (
    ("utilisateur",
     ("POST /connexion HTTP/1.1 utilisateur=lea.morel&langue=fr",
      "GET /connexion?utilisateur=tom.perez HTTP/1.1",
      "GET /aide HTTP/1.1")),
    ("produit",
     ("GET /recherche?produit=moka&tri=prix HTTP/1.1",
      "GET /fiche?produit=arabica HTTP/1.1",
      "GET /panier HTTP/1.1")),
    ("service",
     ("GET /annuaire?service=compta&page=2 HTTP/1.1",
      "GET /annuaire?service=logistique HTTP/1.1",
      "GET /menu HTTP/1.1")),
    ("agence",
     ("GET /planning?agence=lyon&mois=3 HTTP/1.1",
      "GET /stocks?agence=nantes HTTP/1.1",
      "GET /contact HTTP/1.1")),
)


def _extraire(contenu, cle, coupe, fin):
    if cle + "=" not in contenu:
        return None
    reste = contenu.split(cle + "=", 1)[1]
    return fin(coupe(reste))


def _champ_rows(p, get):
    cle, contenus = CHAMPS[p["cas"]]
    return [repr(_extraire(c, cle, get("coupe"), get("fin")))
            for c in contenus]


CHAMP = Pattern(
    key="surv_champ",
    name="Lire un champ dans une requête",
    brief="Tirer d'un contenu capturé la valeur d'un champ « clé=valeur », "
          "en coupant avant le premier « & » et avant la première espace.",
    why="Ce qui passe en clair se lit au passage : un nom, un jeton, un mot "
        "de passe de la même façon.",
    lesson=(
        "Un formulaire envoie ses champs sous la forme "
        "`cle=valeur&autre=valeur`. Sur la première ligne, la version "
        "`HTTP/1.1` suit après une espace.",
        "`contenu.split(cle + \"=\", 1)[1]` donne tout ce qui suit la clé.",
        "`.split(\"&\")[0]` enlève les champs suivants, `.split()[0]` ce "
        "qui vient après une espace.",
    ),
    dims=_cas(CHAMPS),
    derive=lambda p: {"cle": CHAMPS[p["cas"]][0], "contenus": "\n".join(
        '    "%s",' % c for c in CHAMPS[p["cas"]][1])},
    tpl="""def extraire(contenu, cle):
    if cle + "=" not in contenu:
        return None
    reste = contenu.split(cle + "=", 1)[1]
    return reste@coupe@@fin@


contenus = [
@contenus@
]
for contenu in contenus:
    print(repr(extraire(contenu, "@cle@")))""",
    blanks={
        "coupe": ("Première coupe", _opts(
            ("a", '.split("&")[0]', lambda s: s.split("&")[0]),
            ("b", '.split("&")[-1]', lambda s: s.split("&")[-1]),
            ("c", '.split("=")[0]', lambda s: s.split("=")[0]),
            ("d", ".strip()", lambda s: s.strip()),
        )),
        "fin": ("Seconde coupe", _opts(
            ("a", ".split()[0]", lambda s: s.split()[0]),
            ("b", ".split()[-1]", lambda s: s.split()[-1]),
            ("c", ".strip()", lambda s: s.strip()),
            ("d", ".upper()", lambda s: s.upper()),
        )),
    },
    ref={"coupe": "a", "fin": "a"},
    rows=_champ_rows,
    level=2,
)


# --------------------------------------------------------------------------
# Repérer un SYN
# --------------------------------------------------------------------------

# Le nom affiché, et les drapeaux du paquet.
DRAPEAUX = {"ouverture": "S", "acceptation": "SA", "accusé": "A",
            "refus": "RA", "fin": "FA"}

SUITES = (
    ("ouverture", "acceptation", "accusé", "fin", "ouverture"),
    ("acceptation", "ouverture", "refus", "accusé", "fin"),
    ("accusé", "ouverture", "ouverture", "acceptation", "refus"),
    ("fin", "refus", "ouverture", "acceptation", "accusé"),
)

_VALEURS = {"S": 0x02, "SA": 0x12, "A": 0x10, "RA": 0x14, "FA": 0x11}


def _est_syn_rows(p, get):
    test = get("test")
    return ["%s %s" % (nom, test(DRAPEAUX[nom])) for nom in SUITES[p["cas"]]]


EST_SYN = Pattern(
    key="surv_est_syn",
    name="Repérer un SYN",
    brief="Dire, pour chaque paquet TCP, s'il ouvre une connexion : le seul "
          "drapeau SYN, sans ACK.",
    why="Une inondation se compte en SYN. Encore faut-il ne compter "
        "qu'eux.",
    lesson=(
        "Le client ouvre par **SYN** (`\"S\"`), le serveur accepte par "
        "**SYN-ACK** (`\"SA\"`), le client confirme par **ACK** "
        "(`\"A\"`).",
        "`paquet[TCP].flags == \"S\"` ne retient que le SYN seul.",
        "Un SYN-ACK porte aussi le drapeau S : le compter ferait doubler "
        "chaque visite.",
    ),
    dims=_cas(SUITES),
    derive=lambda p: {"paquets": "\n".join(
        '    ("%s", IP(dst="%s") / TCP(flags="%s")),' % (
            nom, SERVEUR, DRAPEAUX[nom]) for nom in SUITES[p["cas"]])},
    tpl="""from scapy.all import IP, TCP

paquets = [
@paquets@
]


def est_syn(paquet):
    return paquet[TCP].flags @test@


for nom, paquet in paquets:
    print(nom, est_syn(paquet))""",
    blanks={
        "test": ("Test des drapeaux", _opts(
            ("a", '== "S"', lambda f: f == "S"),
            ("b", '== "SA"', lambda f: f == "SA"),
            ("c", '!= "A"', lambda f: f != "A"),
            ("d", '!= "SA"', lambda f: f != "SA"),
        )),
    },
    ref={"test": "a"},
    rows=_est_syn_rows,
    level=2,
)


# --------------------------------------------------------------------------
# Compter par source, ou en tout
# --------------------------------------------------------------------------

# Les SYN d'une fenêtre d'écoute : des visiteurs qui reviennent, puis une
# rafale où chaque adresse source ne sert qu'une fois.
FENETRES = (
    ((21, 21, 21, 22, 22), tuple(range(100, 112))),
    ((30, 30, 31, 31, 31, 31), tuple(range(140, 149))),
    ((23, 24, 24, 24, 24, 24), tuple(range(60, 74))),
    ((40, 40, 40, 41), tuple(range(200, 210))),
)


def _sources(p):
    visiteurs, rafale = FENETRES[p["cas"]]
    return [_ip(n) for n in visiteurs + rafale]


def _stats(p):
    sources = _sources(p)
    par_source = {s: sources.count(s) for s in sources}
    return {"sources": len(sources), "differentes": len(par_source),
            "max": max(par_source.values()), "min": min(par_source.values()),
            "total": sum(par_source.values())}


def _stat(nom):
    return lambda stats: stats[nom]


def _compter_rows(p, get):
    stats = _stats(p)
    return ["sources différentes : %d" % get("nb")(stats),
            "la plus active : %d" % get("plus")(stats),
            "total : %d" % get("total")(stats)]


COMPTER = Pattern(
    key="surv_compter",
    name="Compter par source, ou en tout",
    brief="Pour une fenêtre d'écoute, afficher le nombre de sources "
          "différentes, le nombre de SYN de la plus active, et le total.",
    why="Quand chaque SYN arrive d'une adresse nouvelle, aucune source ne "
        "ressort : seul le total se voit.",
    lesson=(
        "`Counter(sources)` compte les SYN de chaque adresse : "
        "`{adresse: nombre}`.",
        "`len(par_source)` est le nombre d'adresses différentes, "
        "`max(par_source.values())` le plus gros compte d'une seule.",
        "`sum(par_source.values())` additionne tout : c'est le total de "
        "la fenêtre.",
    ),
    dims=_cas(FENETRES),
    derive=lambda p: {"sources": repr(_sources(p))},
    tpl="""from collections import Counter

# Les adresses source des SYN reçus pendant la fenêtre d'écoute
sources = @sources@

par_source = Counter(sources)
print("sources différentes :", @nb@)
print("la plus active :", @plus@)
print("total :", @total@)""",
    blanks={
        "nb": ("Sources différentes", _opts(
            ("a", "len(par_source)", _stat("differentes")),
            ("b", "len(sources)", _stat("sources")),
            ("c", "max(par_source.values())", _stat("max")),
            ("d", "min(par_source.values())", _stat("min")),
        )),
        "plus": ("La plus active", _opts(
            ("a", "max(par_source.values())", _stat("max")),
            ("b", "min(par_source.values())", _stat("min")),
            ("c", "len(par_source)", _stat("differentes")),
            ("d", "sum(par_source.values())", _stat("total")),
        )),
        "total": ("Le total", _opts(
            ("a", "sum(par_source.values())", _stat("total")),
            ("b", "len(par_source)", _stat("differentes")),
            ("c", "max(par_source.values())", _stat("max")),
            ("d", "min(par_source.values())", _stat("min")),
        )),
    },
    ref={"nb": "a", "plus": "a", "total": "a"},
    rows=_compter_rows,
    level=3,
)


# --------------------------------------------------------------------------
# Donner l'alerte
# --------------------------------------------------------------------------

# Le seuil, puis des fenêtres (heure, total de SYN) : une sous le seuil,
# une pile au seuil, une au-dessus.
ALERTES = (
    (100, (("08:00", 37), ("08:20", 100), ("08:40", 412), ("09:00", 64))),
    (80, (("14:00", 80), ("14:20", 12), ("14:40", 305), ("15:00", 79))),
    (120, (("10:00", 119), ("10:20", 121), ("10:40", 120), ("11:00", 8))),
    (50, (("17:00", 51), ("17:20", 50), ("17:40", 23), ("18:00", 640))),
)


def _alerte_rows(p, get):
    seuil, fenetres = ALERTES[p["cas"]]
    out = []
    for heure, total in fenetres:
        if get("comparaison")(total, seuil):
            message = get("message")(total, seuil)
        else:
            message = ""
        out.append("%s %s" % (heure, repr(message)))
    return out


ALERTE = Pattern(
    key="surv_alerte",
    name="Donner l'alerte",
    brief="Renvoyer un message d'alerte, avec le total et le seuil, quand le "
          "total de SYN d'une fenêtre dépasse strictement le seuil ; sinon "
          "une chaîne vide.",
    why="Une alerte doit dire ce qui se passe, et se taire quand tout "
        "est normal.",
    lesson=(
        "« Dépasser strictement » s'écrit `>` : un total égal au seuil ne "
        "déclenche rien.",
        "La fonction renvoie toujours une **chaîne** : un message qui dit "
        "ce qui se passe, ou `\"\"` quand tout va bien.",
        "`repr` affiche la chaîne entre apostrophes : la chaîne vide "
        "devient visible.",
    ),
    dims=_cas(ALERTES),
    derive=lambda p: {"seuil": ALERTES[p["cas"]][0],
                      "fenetres": "\n".join(
                          '    ("%s", %d),' % f
                          for f in ALERTES[p["cas"]][1])},
    tpl="""SEUIL = @seuil@


def alerte(total, seuil=SEUIL):
    if total @comparaison@ seuil:
        return @message@
    return ""


# Le total de SYN de chaque fenêtre d'écoute de 20 s
fenetres = [
@fenetres@
]
for heure, total in fenetres:
    print(heure, repr(alerte(total)))""",
    blanks={
        "comparaison": ("Comparaison au seuil", _opts(
            ("a", ">", lambda t, s: t > s),
            ("b", ">=", lambda t, s: t >= s),
            ("c", "<", lambda t, s: t < s),
            ("d", "==", lambda t, s: t == s),
        )),
        "message": ("Message renvoyé", _opts(
            ("a", 'f"ALERTE : {total} SYN (seuil {seuil})"',
             lambda t, s: "ALERTE : %d SYN (seuil %d)" % (t, s)),
            ("b", '"ALERTE"', lambda t, s: "ALERTE"),
            ("c", 'f"ALERTE : {seuil} SYN"',
             lambda t, s: "ALERTE : %d SYN" % s),
            ("d", 'f"{total} SYN"', lambda t, s: "%d SYN" % t),
        )),
    },
    ref={"comparaison": "a", "message": "a"},
    rows=_alerte_rows,
    level=3,
)


# --------------------------------------------------------------------------
# Régler le seuil
# --------------------------------------------------------------------------

# Des totaux de SYN par fenêtre de 20 s : des journées calmes, des
# attaques relevées, et les seuils à essayer. Certains totaux tombent
# pile sur un seuil.
REGLAGES = (
    ((12, 30, 45, 60, 38), (90, 250, 60, 400), (40, 60, 90)),
    ((8, 25, 50, 33, 70), (70, 140, 300, 95), (50, 70, 95)),
    ((20, 44, 15, 80, 61), (80, 120, 500, 100), (60, 80, 100)),
    ((10, 35, 55, 28, 41), (55, 180, 75, 900), (41, 55, 75)),
)


def _seuil_rows(p, get):
    calmes, attaques = REGLAGES[p["cas"]][:2]
    listes = {"calmes": calmes, "attaques": attaques}
    cmp = get("cmp")
    fausses_dans = listes[get("fausses")()]
    ratees_dans = listes[get("ratees")()]
    out = []
    for seuil in REGLAGES[p["cas"]][2]:
        fausses = sum(1 for n in fausses_dans if cmp(n, seuil))
        ratees = sum(1 for n in ratees_dans if not cmp(n, seuil))
        out.append("seuil %d : %d fausses alertes, %d attaques ratées"
                   % (seuil, fausses, ratees))
    return out


SEUIL = Pattern(
    key="surv_seuil",
    name="Régler le seuil",
    brief="Pour chaque seuil essayé, compter les fausses alertes sur les "
          "journées calmes et les attaques qui passeraient sous le seuil.",
    why="Chaque seuil a son prix : des alertes inutiles d'un côté, des "
        "attaques manquées de l'autre.",
    lesson=(
        "Une **fausse alerte**, c'est une fenêtre **calme** qui dépasse le "
        "seuil.",
        "Une **attaque ratée**, c'est une fenêtre d'**attaque** qui ne le "
        "dépasse pas.",
        "L'alerte part quand le total dépasse **strictement** le seuil : "
        "`n > seuil`.",
    ),
    dims=_cas(REGLAGES),
    derive=lambda p: {"calmes": repr(list(REGLAGES[p["cas"]][0])),
                      "attaques": repr(list(REGLAGES[p["cas"]][1])),
                      "seuils": repr(list(REGLAGES[p["cas"]][2]))},
    tpl="""# Totaux de SYN par fenêtre de 20 s
calmes = @calmes@     # des journées ordinaires
attaques = @attaques@   # des attaques relevées

for seuil in @seuils@:
    fausses = sum(1 for n in @fausses@ if n @cmp@ seuil)
    ratees = sum(1 for n in @ratees@ if not n @cmp@ seuil)
    print("seuil", seuil, ":", fausses, "fausses alertes,", ratees,
          "attaques ratées")""",
    blanks={
        "fausses": ("Fenêtres des fausses alertes", _opts(
            ("a", "calmes", _vrai("calmes")),
            ("b", "attaques", _vrai("attaques")),
        )),
        "ratees": ("Fenêtres des attaques ratées", _opts(
            ("a", "attaques", _vrai("attaques")),
            ("b", "calmes", _vrai("calmes")),
        )),
        "cmp": ("Comparaison (aux deux lignes)", _opts(
            ("a", ">", lambda n, s: n > s),
            ("b", ">=", lambda n, s: n >= s),
            ("c", "<", lambda n, s: n < s),
            ("d", "<=", lambda n, s: n <= s),
        )),
    },
    ref={"fausses": "a", "ratees": "a", "cmp": "a"},
    rows=_seuil_rows,
    level=4,
)


# --------------------------------------------------------------------------
# Prédictions
# --------------------------------------------------------------------------

PREDIRE_LECON = (
    "Ne devinez pas : appliquez le script **ligne à ligne**, comme le "
    "ferait Python.",
    "Les espaces comptent. Une ligne décalée d'un espace est fausse.",
    "Les espaces en fin de ligne, eux, sont ignorés.",
)

PREDIRE_EST_HTTP = predict_from(
    EST_HTTP,
    key="surv_predire_est_http",
    name="Prédire : reconnaître une requête HTTP",
    why="Des données, en TCP, vers le port 80 : les trois à la fois.",
    level=2,
    output_format=("<nom> True|False", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_COMPTER = predict_from(
    COMPTER,
    key="surv_predire_compter",
    name="Prédire : compter par source, ou en tout",
    why="Compter à la main ce que voit le détecteur.",
    level=3,
    output_format=("sources différentes : X", "la plus active : X",
                   "total : X"),
    lesson=PREDIRE_LECON,
)

PREDIRE_ALERTE = predict_from(
    ALERTE,
    key="surv_predire_alerte",
    name="Prédire : donner l'alerte",
    why="Au seuil pile, rien ne part.",
    level=3,
    output_format=("<heure> '<message>'", "<heure> ''", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_SEUIL = predict_from(
    SEUIL,
    key="surv_predire_seuil",
    name="Prédire : régler le seuil",
    why="Peser les fausses alertes contre les attaques ratées.",
    level=4,
    output_format=("seuil X : X fausses alertes, X attaques ratées", "…"),
    lesson=PREDIRE_LECON,
)


# --------------------------------------------------------------------------
# Diagnostics
# --------------------------------------------------------------------------

BUG_SPORT = debug_pattern(
    key="surv_bug_sport",
    name="Bug : ne garder que les requêtes",
    but="reconnaître les requêtes HTTP envoyées au serveur, et elles seules",
    defaut="le test porte sur sport (le port source) au lieu de dport : "
           "les réponses du serveur passent, les requêtes non",
    sujet="Ce script",
    dims=_cas(ORDRES),
    derive=lambda p: {"paquets": _paquets(p, ORDRES)},
    tpl="""from scapy.all import IP, TCP, UDP, Raw

# Les paquets capturés sur le serveur, nommés pour la lecture
paquets = [
@paquets@
]


def est_http(paquet):
    return bool(paquet.haslayer(Raw) and paquet.haslayer(TCP)
                and paquet[TCP].sport == 80)


for nom, paquet in paquets:
    print(nom, est_http(paquet))""",
    attendu=lambda p: ["%s %s" % (n, _est_http(n, lambda d: d, "dport"))
                       for n in ORDRES[p["cas"]]],
    obtenu=lambda p: ["%s %s" % (n, _est_http(n, lambda d: d, "sport"))
                      for n in ORDRES[p["cas"]]],
    diagnostics=(
        ("a", "Le test porte sur le port source, `sport`, au lieu du port "
              "de destination, `dport`.",
         "Exact. Une requête va **vers** le port 80 du serveur. La réponse "
         "part **du** port 80 : c'est elle qui passe le test de `sport`."),
        ("b", "Il faut retirer `haslayer(Raw)` : une requête n'a pas de "
              "couche Raw.",
         "Non : le texte d'une requête HTTP est justement dans la couche "
         "Raw. Sans ce test, l'ouverture de connexion passerait."),
        ("c", "Il faut `or` et non `and` entre les conditions.",
         "Non : avec `or`, presque tout passerait, la question DNS "
         "comprise. Il faut les trois conditions à la fois."),
        ("d", "Le serveur devrait écouter sur le port 443.",
         "Non : le portail est en HTTP, donc sur le port 80. C'est "
         "d'ailleurs pour cela qu'on le lit en clair."),
    ),
    bonne="a",
    level=2,
)


BUG_COUPE = debug_pattern(
    key="surv_bug_coupe",
    name="Bug : la valeur d'un champ",
    but="tirer d'un contenu capturé la valeur d'un champ « clé=valeur »",
    defaut="la valeur n'est coupée qu'au « & » : en fin de ligne, la "
           "version HTTP reste collée derrière",
    sujet="Ce script",
    dims=_cas(CHAMPS),
    derive=lambda p: {"cle": CHAMPS[p["cas"]][0], "contenus": "\n".join(
        '    "%s",' % c for c in CHAMPS[p["cas"]][1])},
    tpl="""def extraire(contenu, cle):
    if cle + "=" not in contenu:
        return None
    reste = contenu.split(cle + "=", 1)[1]
    return reste.split("&")[0]


contenus = [
@contenus@
]
for contenu in contenus:
    print(repr(extraire(contenu, "@cle@")))""",
    attendu=lambda p: [repr(_extraire(c, CHAMPS[p["cas"]][0],
                                      lambda s: s.split("&")[0],
                                      lambda s: s.split()[0]))
                       for c in CHAMPS[p["cas"]][1]],
    obtenu=lambda p: [repr(_extraire(c, CHAMPS[p["cas"]][0],
                                     lambda s: s.split("&")[0],
                                     lambda s: s))
                      for c in CHAMPS[p["cas"]][1]],
    diagnostics=(
        ("a", "La valeur n'est coupée qu'au « & » : quand elle finit la "
              "ligne, ce qui suit l'espace reste collé.",
         "Exact. Dans `?cle=valeur HTTP/1.1`, il n'y a pas de « & » : il "
         "faut aussi couper à la première espace, avec `.split()[0]`."),
        ("b", "`split(cle + \"=\", 1)` coupe au mauvais endroit : il faut "
              "retirer le 1.",
         "Non : le 1 limite la coupe à la première occurrence, et c'est "
         "voulu. Le début de la valeur est juste, c'est sa fin qui ne "
         "l'est pas."),
        ("c", "La clé absente devrait renvoyer une chaîne vide.",
         "Non : `None` dit bien « pas trouvé », et la troisième ligne est "
         "la même dans les deux sorties."),
        ("d", "Il faut décoder le contenu en UTF-8 avant de le couper.",
         "Non : les contenus sont déjà des chaînes de caractères. Le "
         "problème est la coupe de fin."),
    ),
    bonne="a",
    level=3,
)


# Une fenêtre d'inondation : le seuil, le nombre d'adresses source
# différentes, et le nombre de SYN envoyés par chacune.
RAFALES = ((100, 150, 1), (80, 45, 2), (120, 130, 1), (60, 35, 2))


def _rafale(p):
    seuil, adresses, chacune = RAFALES[p["cas"]]
    return seuil, adresses * chacune, adresses


BUG_PAR_SOURCE = debug_pattern(
    key="surv_bug_par_source",
    name="Bug : le détecteur muet",
    but="donner l'alerte quand le total de SYN d'une fenêtre dépasse le "
        "seuil",
    defaut="le seuil est appliqué à chaque adresse source, et non au "
           "total : une rafale aux adresses toutes différentes passe",
    sujet="Ce script",
    dims=_cas(RAFALES),
    derive=lambda p: {"seuil": RAFALES[p["cas"]][0],
                      "adresses": RAFALES[p["cas"]][1],
                      "chacune": RAFALES[p["cas"]][2]},
    tpl="""from collections import Counter

SEUIL = @seuil@

# La fenêtre d'écoute : @adresses@ adresses source, @chacune@ SYN chacune
sources = ["198.51.100.%d" % n for n in range(1, @adresses@ + 1)] * @chacune@

par_source = Counter(sources)
alerte = any(n > SEUIL for n in par_source.values())
print(len(sources), "SYN reçus de", len(par_source), "adresses")
print("ALERTE" if alerte else "trafic normal")""",
    attendu=lambda p: ["%d SYN reçus de %d adresses" % _rafale(p)[1:],
                       "ALERTE"],
    obtenu=lambda p: ["%d SYN reçus de %d adresses" % _rafale(p)[1:],
                      "trafic normal"],
    diagnostics=(
        ("a", "Le seuil est comparé au compte de chaque adresse, et non au "
              "total de la fenêtre.",
         "Exact. Chaque adresse n'envoie qu'un ou deux SYN : aucune ne "
         "dépasse le seuil. Le total, lui, le dépasse largement. Il faut "
         "comparer `len(sources)`, ou la somme des comptes."),
        ("b", "`any` doit être remplacé par `all`.",
         "Non : avec `all`, il faudrait que toutes les adresses dépassent "
         "le seuil. C'est encore moins probable."),
        ("c", "Le seuil est trop haut : il faut le baisser.",
         "Non : le total dépasse déjà le seuil. Baisser le seuil sous 2 "
         "ferait crier le détecteur à chaque visiteur."),
        ("d", "`Counter` compte mal les adresses qui reviennent.",
         "Non : `Counter` compte juste, la première ligne le montre. "
         "C'est ce qu'on compare au seuil qui est faux."),
    ),
    bonne="a",
    level=3,
)


# Un moment chargé mais normal : le seuil, et le nombre de visites. Le
# serveur répond à chacune par un SYN-ACK, capturé lui aussi.
AFFLUENCES = ((50, 40), (80, 60), (100, 70), (30, 25))


def _affluence(p, doublees):
    seuil, visites = AFFLUENCES[p["cas"]]
    total = visites * 2 if doublees else visites
    return ["SYN comptés : %d" % total,
            "ALERTE" if total > seuil else "trafic normal"]


BUG_DRAPEAUX = debug_pattern(
    key="surv_bug_drapeaux",
    name="Bug : le détecteur qui double",
    but="compter les ouvertures de connexion d'une fenêtre et donner "
        "l'alerte au-delà du seuil",
    defaut="flags & 0x02 retient aussi les SYN-ACK du serveur : chaque "
           "visite compte deux fois",
    sujet="Ce script",
    dims=_cas(AFFLUENCES),
    derive=lambda p: {"seuil": AFFLUENCES[p["cas"]][0],
                      "visites": AFFLUENCES[p["cas"]][1],
                      "serveur": SERVEUR},
    tpl="""from scapy.all import IP, TCP

SEUIL = @seuil@
serveur = "@serveur@"

# Une fenêtre chargée mais normale : chaque visite, et la réponse du serveur
visites = [IP(src="10.20.7.%d" % (20 + n), dst=serveur)
           / TCP(dport=80, flags="S") for n in range(@visites@)]
reponses = [IP(src=serveur, dst="10.20.7.%d" % (20 + n))
            / TCP(sport=80, flags="SA") for n in range(@visites@)]
paquets = visites + reponses


def est_syn(paquet):
    return bool(paquet[TCP].flags & 0x02)


total = sum(1 for p in paquets if est_syn(p))
print("SYN comptés :", total)
print("ALERTE" if total > SEUIL else "trafic normal")""",
    attendu=lambda p: _affluence(p, False),
    obtenu=lambda p: _affluence(p, True),
    diagnostics=(
        ("a", "`flags & 0x02` retient tout paquet qui porte le drapeau "
              "SYN, les SYN-ACK du serveur compris.",
         "Exact. Un SYN-ACK vaut `0x12` : il contient le bit `0x02`. "
         "Chaque visite compte deux fois. `flags == \"S\"` ne garde que "
         "le SYN seul."),
        ("b", "Le seuil est trop bas pour un moment chargé.",
         "Non : le vrai nombre de visites reste sous le seuil. C'est le "
         "compte qui est faux, pas le seuil."),
        ("c", "Il faut compter les adresses différentes, pas les paquets.",
         "Non : le serveur n'a qu'une adresse, mais ses réponses sont "
         "quand même comptées. Le problème est le test des drapeaux."),
        ("d", "`range(n)` produit un paquet de trop.",
         "Non : `range(n)` va de 0 à n − 1, soit n paquets. Le compte "
         "double exactement, il n'a pas un de trop."),
    ),
    bonne="a",
    level=4,
)


# --------------------------------------------------------------------------
# Questions de cours
# --------------------------------------------------------------------------

# Chaque entrée : énoncé, propositions, rang de la bonne, niveau,
# explication. La bonne est écrite en premier, puis déplacée par
# `_tourner`.
QUESTIONS = (
    ("Le portail du personnel tourne en HTTP, sans HTTPS. Qui peut lire "
     "un mot de passe saisi dans son formulaire ?",
     ("Quiconque capture le trafic entre le poste et le serveur",
      "Personne : le navigateur le hache avant l'envoi",
      "Seulement l'administrateur du serveur",
      "Personne, tant que le port 80 est ouvert"),
     0, 1,
     "En HTTP, la requête voyage telle quelle : il suffit de la capturer "
     "pour la lire. HTTPS la chiffre avec TLS."),

    ("Dans Scapy, où se trouve le texte d'une requête HTTP capturée ?",
     ("Dans la couche Raw, la charge utile du paquet",
      "Dans les drapeaux de la couche TCP",
      "Dans l'adresse source de la couche IP",
      "Dans l'adresse MAC de la couche Ether"),
     0, 2,
     "IP et TCP transportent ; les données transportées forment la "
     "charge utile, que Scapy range dans la couche `Raw`."),

    ("Pendant une inondation de SYN, chaque paquet porte une adresse "
     "source différente. Pourquoi bloquer l'adresse la plus active ne "
     "sert-il à rien ?",
     ("Aucune adresse ne ressort : la suivante est déjà nouvelle",
      "Le pare-feu ne sait pas bloquer une adresse IP",
      "Les adresses source sont chiffrées",
      "Le serveur ne voit pas les adresses source"),
     0, 3,
     "Une source falsifiée ne sert qu'une fois. Seul le total de SYN "
     "trahit l'attaque : c'est lui que l'on compare au seuil."),

    ("Qu'est-ce qui rend le serveur injoignable pendant une inondation de "
     "SYN ?",
     ("Sa file de connexions à moitié ouvertes, qu'il garde en attendant "
      "un ACK qui ne vient pas",
      "Le débit du réseau, saturé par la taille des paquets",
      "Son disque, rempli par les journaux",
      "Son mot de passe, changé par l'attaquant"),
     0, 4,
     "Chaque SYN réserve une place dans la file du serveur. Sans ACK, la "
     "place reste prise un moment : la file se remplit, et les vrais "
     "visiteurs n'entrent plus."),
)


def _question(rang, question, choices, answer, level, explanation):
    choices, answer = _tourner(choices, answer, rang)
    return qcm_pattern("surv_q%02d" % rang, rang, question, choices, answer,
                       level, explanation)


QCM = tuple(_question(number + 1, *entree)
            for number, entree in enumerate(QUESTIONS))


PATTERNS = one_line_per_blank((COMPTER,)) + (
    REQUETE, HTTPS, EST_HTTP, CHAMP, EST_SYN, ALERTE, SEUIL,
    PREDIRE_EST_HTTP, PREDIRE_COMPTER, PREDIRE_ALERTE, PREDIRE_SEUIL,
    BUG_SPORT, BUG_COUPE, BUG_PAR_SOURCE, BUG_DRAPEAUX) + QCM

MODULE = Module(
    key="secu_surveillance",
    title="Séance 3 : Surveillance",
    level=3,
    summary="Surveiller son serveur Web avec Python et Scapy : ce que "
            "laisse lire le HTTP en clair, reconnaître une requête, lire un "
            "champ, repérer les SYN, compter par source ou en tout, régler "
            "un seuil et donner l'alerte.",
    keys=tuple(p.key for p in PATTERNS),
)
