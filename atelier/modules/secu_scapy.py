"""Module « Séance 2 : Scapy », du chapitre Programmation sécurisée.

La deuxième séance du cours de sécurité avec Python : construire une
trame couche par couche, scanner les ports d'un serveur (ouvert, fermé
ou filtré), découvrir les machines du réseau avec ARP, usurper une
adresse MAC puis écrire le détecteur qui le repère, et le cadre légal
d'un scan.

Les exercices sont de courts scripts Python qui utilisent Scapy, comme
ceux de la séance 1 :

- des **scripts à compléter**. Aucun n'envoie de trame : les réponses
  du réseau y sont écrites en dur, telles que `sr1` ou `srp` les
  rendraient, si bien que chaque script tourne sans laboratoire. La
  sortie est recalculée ici en Python pur, sans importer Scapy ;
- des **prédictions**, sur les scripts dont la sortie se calcule à la
  main ;
- des **diagnostics** et des **questions de cours**.

Le décor reste la Torréfaction Orvane, sur un réseau inventé
(10.20.7.0/24) : on ne reprend ni les adresses ni les solutions de
l'atelier.
"""

import ipaddress
from datetime import date

from ..engine import Module, Pattern, _opts, debug_pattern, \
    one_line_per_blank, predict_from, qcm_pattern
from .qcm_docker import _tourner


def _ip(n):
    return "10.20.7.%d" % n


def _mac(n):
    return "02:7a:14:00:07:%02x" % n


MOI = 4                 # le poste d'où l'on travaille : 10.20.7.4


def _cas(donnees):
    """Un tirage par jeu de données : la cible d'un élève reste la même."""
    return (("cas", 0, len(donnees) - 1),)


# --------------------------------------------------------------------------
# Les couches d'une trame
# --------------------------------------------------------------------------

# Les quatre constructions proposées, et les couches qu'elles donnent
# sous Ethernet. Chaque menu les propose toutes.
CONSTRUCTIONS = (
    ("IP(dst=serveur) / ICMP()", ("IP", "ICMP")),
    ('IP(dst=serveur) / TCP(dport=22, flags="S")', ("IP", "TCP")),
    ("IP(dst=passerelle) / UDP(dport=53)", ("IP", "UDP")),
    ("ARP(pdst=serveur)", ("ARP",)),
)

# Les trois trames à construire, et la bonne construction de chacune.
TRAMES = (("ping", "a"), ("connexion", "b"), ("question_dns", "c"))


def _couches(couches):
    return lambda: couches


def _constructions():
    return _opts(*[(lettre, texte, _couches(couches))
                   for lettre, (texte, couches)
                   in zip("abcd", CONSTRUCTIONS)])


def _couches_rows(_p, get):
    return ["%s : %s" % (nom, " / ".join(("Ether",) + get(nom)()))
            for nom, _ref in TRAMES]


COUCHES = Pattern(
    key="scapy_couches",
    name="Les couches d'une trame",
    brief="Construire trois trames : un ping vers le serveur, une demande "
          "de connexion à son port SSH, une question DNS à la passerelle.",
    why="Une trame se construit de l'extérieur vers l'intérieur.",
    lesson=(
        "`Ether()` dit de quelle carte à quelle carte, `IP()` de quelle "
        "machine à quelle machine. Vient ensuite ce que l'on transporte.",
        "Un ping est un message **ICMP**. Une demande de connexion passe "
        "par **TCP**, avec le drapeau SYN. Une question DNS part en "
        "**UDP**, vers le port 53.",
        "Le signe `/` pose une couche dans la précédente. "
        "`trame.layers()` les rend dans l'ordre.",
    ),
    derive=None,
    tpl="""from scapy.all import ARP, ICMP, IP, TCP, UDP, Ether

serveur, passerelle = "10.20.7.5", "10.20.7.1"
ping = Ether() / @ping@
connexion = Ether() / @connexion@
question_dns = Ether() / @question_dns@

for nom, trame in (("ping", ping), ("connexion", connexion),
                   ("question_dns", question_dns)):
    print(nom, ":", " / ".join(c.__name__ for c in trame.layers()))""",
    blanks={
        "ping": ("Le ping", _constructions()),
        "connexion": ("La demande de connexion", _constructions()),
        "question_dns": ("La question DNS", _constructions()),
    },
    ref=dict(TRAMES),
    rows=_couches_rows,
    level=1,
)


# --------------------------------------------------------------------------
# Le paquet d'un scan
# --------------------------------------------------------------------------

# La cible et les ports à sonder.
SCANS = (
    (5, (22, 443, 8080)),
    (5, (21, 25, 3306)),
    (1, (53, 443, 8443)),
    (6, (139, 445, 3389)),
)


def _syn_rows(p, get):
    cible, ports = SCANS[p["cas"]]
    dst = _ip(cible) if get("adresse")() else "127.0.0.1"
    drapeau = get("drapeau")()
    out = []
    for port in ports:
        dport = port if get("champ")() else 80
        out.append("%s %d %s" % (dst, dport, drapeau))
    return out


def _vrai(valeur):
    return lambda: valeur


SYN = Pattern(
    key="scapy_syn",
    name="Le paquet d'un scan",
    brief="Construire, pour chaque port, un paquet IP / TCP vers la cible "
          "avec le seul drapeau SYN, puis afficher sa destination, son port "
          "et ses drapeaux.",
    why="Un scan de ports, c'est un SYN par port, et l'on écoute la "
        "réponse.",
    lesson=(
        "`dst` est l'adresse de destination, `dport` le port de "
        "destination. `src` et `sport` désignent l'expéditeur.",
        "Le drapeau `\"S\"` (SYN) demande l'ouverture d'une connexion. "
        "`\"SA\"` (SYN-ACK) est la réponse d'un port ouvert.",
        "Ce que l'on n'écrit pas, Scapy le remplit : `127.0.0.1` pour "
        "l'adresse, 80 pour le port de destination.",
    ),
    dims=_cas(SCANS),
    derive=lambda p: {"cible": _ip(SCANS[p["cas"]][0]),
                      "ports": repr(list(SCANS[p["cas"]][1]))},
    tpl="""from scapy.all import IP, TCP

cible = "@cible@"
for port in @ports@:
    paquet = IP(@adresse@=cible) / TCP(@champ@=port, flags=@drapeau@)
    print(paquet[IP].dst, paquet[TCP].dport, paquet[TCP].flags)""",
    blanks={
        "adresse": ("Champ de l'adresse", _opts(
            ("a", "dst", _vrai(True)),
            ("b", "src", _vrai(False)),
        )),
        "champ": ("Champ du port", _opts(
            ("a", "dport", _vrai(True)),
            ("b", "sport", _vrai(False)),
        )),
        "drapeau": ("Drapeaux", _opts(
            ("a", '"S"', _vrai("S")),
            ("b", '"SA"', _vrai("SA")),
            ("c", '"A"', _vrai("A")),
            ("d", '"R"', _vrai("R")),
        )),
    },
    ref={"adresse": "a", "champ": "a", "drapeau": "a"},
    rows=_syn_rows,
    level=2,
)


# --------------------------------------------------------------------------
# Lire la réponse d'un port
# --------------------------------------------------------------------------

# Les réponses : SA (SYN-ACK), RA (RST-ACK), None (rien après une
# seconde), ICMP (un pare-feu qui répond « injoignable », sans TCP).
OUVERT, FERME, MUET, ICMP = "SA", "RA", None, "ICMP"
FLAGS = {OUVERT: 0x12, FERME: 0x14}

REPONSES = (
    ((22, OUVERT), (80, OUVERT), (443, FERME), (8080, MUET), (3389, ICMP)),
    ((21, FERME), (25, OUVERT), (110, MUET), (143, ICMP), (993, OUVERT)),
    ((53, OUVERT), (123, MUET), (443, OUVERT), (853, FERME), (8443, ICMP)),
    ((139, ICMP), (445, OUVERT), (3389, FERME), (5900, MUET), (8000, FERME)),
)


def _interpreter(reponse, get):
    if reponse in (MUET, ICMP):
        return "filtré"
    drapeaux = FLAGS[reponse]
    if drapeaux == get("ouvert")():
        return "ouvert"
    if drapeaux == get("ferme")():
        return "fermé"
    return "inattendu"


def _interpreter_rows(p, get):
    return ["port %d %s" % (port, _interpreter(r, get))
            for port, r in REPONSES[p["cas"]]]


def _reponse_scapy(port, reponse, serveur):
    if reponse is MUET:
        return "None"
    if reponse == ICMP:
        return 'IP(src="%s") / ICMP(type=3, code=13)' % _ip(1)
    return 'IP(src="%s") / TCP(sport=%d, flags="%s")' % (serveur, port,
                                                         reponse)


def _reponses(p):
    serveur = _ip(5)
    return {"reponses": "\n".join(
        "    %d: %s," % (port, _reponse_scapy(port, r, serveur))
        for port, r in REPONSES[p["cas"]])}


INTERPRETER = Pattern(
    key="scapy_interpreter",
    name="Lire la réponse d'un port",
    brief="Traduire la réponse de chaque port en un mot : ouvert, fermé ou "
          "filtré.",
    why="Un seul SYN, trois réponses possibles. Tout le scan repose sur "
        "leur lecture.",
    lesson=(
        "**SYN-ACK** (`0x12`) : un service écoute, le port est **ouvert**.",
        "**RST-ACK** (`0x14`) : personne n'écoute, le port est **fermé**. "
        "La machine, elle, existe.",
        "**Rien**, ou une réponse sans couche TCP : un pare-feu se tait, "
        "le port est **filtré**.",
    ),
    dims=_cas(REPONSES),
    derive=_reponses,
    tpl="""from scapy.all import ICMP, IP, TCP

# Les réponses reçues, telles que sr1 les rend (None : rien après 1 s)
reponses = {
@reponses@
}


def interpreter(reponse):
    if reponse is None or not reponse.haslayer(TCP):
        return "filtré"
    drapeaux = reponse[TCP].flags
    if drapeaux == @ouvert@:
        return "ouvert"
    if drapeaux == @ferme@:
        return "fermé"
    return "inattendu"


for port, reponse in reponses.items():
    print("port", port, interpreter(reponse))""",
    blanks={
        "ouvert": ("Drapeaux d'un port ouvert", _opts(
            ("a", "0x12", _vrai(0x12)),
            ("b", "0x02", _vrai(0x02)),
            ("c", "0x10", _vrai(0x10)),
            ("d", "0x14", _vrai(0x14)),
        )),
        "ferme": ("Drapeaux d'un port fermé", _opts(
            ("a", "0x14", _vrai(0x14)),
            ("b", "0x04", _vrai(0x04)),
            ("c", "0x12", _vrai(0x12)),
            ("d", "0x01", _vrai(0x01)),
        )),
    },
    ref={"ouvert": "a", "ferme": "a"},
    rows=_interpreter_rows,
    level=2,
)


# --------------------------------------------------------------------------
# La question ARP à tout le réseau
# --------------------------------------------------------------------------

RESEAUX = ("10.20.7.0/28", "10.20.7.0/29", "10.20.7.32/27", "10.20.7.64/30")

DIFFUSION = "ff:ff:ff:ff:ff:ff"


def _arp_rows(p, get):
    reseau = ipaddress.ip_network(RESEAUX[p["cas"]])
    adresses = [str(a) for a in reseau]
    if not get("champ")():
        adresses = ["0.0.0.0"] * len(adresses)
    return ["destination : %s" % get("diffusion")(),
            "trames : %d" % len(adresses),
            "première question : %s" % adresses[0],
            "dernière question : %s" % adresses[-1]]


ARP_TOUS = Pattern(
    key="scapy_arp",
    name="La question ARP à tout le réseau",
    brief="Construire une trame envoyée à toutes les cartes du réseau local, "
          "qui demande à qui appartient chaque adresse du réseau.",
    why="Pour savoir qui est là, on demande à tout le monde.",
    lesson=(
        "ARP demande « qui possède cette adresse IP ? ». La réponse est "
        "une adresse MAC. La question porte sur `pdst`.",
        "`ff:ff:ff:ff:ff:ff` est l'adresse de **diffusion** : toutes les "
        "cartes du réseau local reçoivent la trame.",
        "Avec un réseau entier dans `pdst`, Scapy déplie la trame : une "
        "question par adresse, de la première à la dernière.",
    ),
    dims=_cas(RESEAUX),
    derive=lambda p: {"reseau": RESEAUX[p["cas"]]},
    tpl="""from scapy.all import ARP, Ether

reseau = "@reseau@"
trame = Ether(dst=@diffusion@) / ARP(@champ@=reseau)
trames = list(trame)
print("destination :", trame.dst)
print("trames :", len(trames))
print("première question :", trames[0].pdst)
print("dernière question :", trames[-1].pdst)""",
    blanks={
        "diffusion": ("Destination de la trame", _opts(
            ("a", '"%s"' % DIFFUSION, _vrai(DIFFUSION)),
            ("b", '"00:00:00:00:00:00"', _vrai("00:00:00:00:00:00")),
            ("c", '"%s"' % _mac(1), _vrai(_mac(1))),
            ("d", '"%s"' % _mac(MOI), _vrai(_mac(MOI))),
        )),
        "champ": ("Champ de la question", _opts(
            ("a", "pdst", _vrai(True)),
            ("b", "psrc", _vrai(False)),
        )),
    },
    ref={"diffusion": "a", "champ": "a"},
    rows=_arp_rows,
    level=2,
)


# --------------------------------------------------------------------------
# Relever les réponses ARP
# --------------------------------------------------------------------------

# Les postes qui répondent, dans l'ordre d'arrivée.
REPONDANTS = ((1, 5, 6), (1, 5, 9), (1, 6, 12), (1, 5, 6, 8))

CHAMPS_ARP = ("psrc", "pdst", "hwsrc", "hwdst")


def _champ_arp(poste, champ):
    """Valeur d'un champ dans la réponse du poste, adressée à MOI."""
    return {"psrc": _ip(poste), "pdst": _ip(MOI),
            "hwsrc": _mac(poste), "hwdst": _mac(MOI)}[champ]


def _relever_rows(p, get):
    return ["IP %s MAC %s" % (get("ip")(poste), get("mac")(poste))
            for poste in REPONDANTS[p["cas"]]]


def _reponse_arp(poste):
    return ("    (Ether() / ARP(pdst=\"%s\"),\n"
            "     Ether(src=\"%s\", dst=\"%s\")\n"
            "     / ARP(op=2, psrc=\"%s\", hwsrc=\"%s\",\n"
            "           pdst=\"%s\", hwdst=\"%s\"))," % (
                _ip(poste), _mac(poste), _mac(MOI), _ip(poste),
                _mac(poste), _ip(MOI), _mac(MOI)))


def _lecteur(champ):
    return lambda poste: _champ_arp(poste, champ)


def _options_arp(premier):
    ordre = (premier,) + tuple(c for c in CHAMPS_ARP if c != premier)
    return _opts(*[(lettre, champ, _lecteur(champ))
                   for lettre, champ in zip("abcd", ordre)])


RELEVER = Pattern(
    key="scapy_relever",
    name="Relever les réponses ARP",
    brief="Tirer de chaque réponse ARP le couple (adresse IP, adresse MAC) "
          "de la machine qui répond.",
    why="La liste des machines présentes, c'est la liste de ceux qui "
        "répondent.",
    lesson=(
        "`srp` rend des couples (trame envoyée, réponse reçue).",
        "Dans une réponse ARP, `psrc` et `hwsrc` décrivent **celui qui "
        "répond** : son adresse IP et son adresse MAC.",
        "`pdst` et `hwdst` décrivent celui qui a posé la question : "
        "vous.",
    ),
    dims=_cas(REPONDANTS),
    derive=lambda p: {"reponses": "\n".join(
        _reponse_arp(poste) for poste in REPONDANTS[p["cas"]])},
    tpl="""from scapy.all import ARP, Ether

# Les couples (question envoyée, réponse reçue), tels que srp les rend
reponses = [
@reponses@
]

releve = []
for envoye, recu in reponses:
    releve.append((recu.@ip@, recu.@mac@))
for ip, mac in releve:
    print("IP", ip, "MAC", mac)""",
    blanks={
        "ip": ("Adresse IP de la machine", _options_arp("psrc")),
        "mac": ("Adresse MAC de la machine", _options_arp("hwsrc")),
    },
    ref={"ip": "a", "mac": "a"},
    rows=_relever_rows,
    level=2,
)


# --------------------------------------------------------------------------
# Le détecteur
# --------------------------------------------------------------------------

# Chaque relevé : des couples (poste de l'IP, poste de la MAC). Le
# routeur (MAC 1) porte deux adresses, un poste répond deux fois, et un
# pirate a pris la MAC d'un autre.
RELEVES = (
    ((1, 1), (254, 1), (5, 5), (5, 5), (6, 6), (9, 6)),
    ((1, 1), (5, 5), (254, 1), (8, 8), (8, 8), (11, 8)),
    ((1, 1), (6, 6), (6, 6), (254, 1), (5, 5), (12, 5)),
    ((254, 1), (1, 1), (7, 7), (10, 10), (13, 7), (10, 10)),
)

AUTORISEES = (1,)


def _releve(p):
    return [(_ip(i), _mac(m)) for i, m in RELEVES[p["cas"]]]


def _detecteur_rows(p, get):
    ajouter, alerte = get("ajouter"), get("alerte")
    autorisees = {_mac(m) for m in AUTORISEES}
    ip_par_mac = {}
    for ip, mac in _releve(p):
        if mac not in ip_par_mac:
            ip_par_mac[mac] = []
        if ajouter(ip, mac, ip_par_mac, autorisees):
            ip_par_mac[mac].append(ip)
    out = []
    for mac, ips in ip_par_mac.items():
        if alerte(mac, ips, autorisees):
            out.append("ALERTE : %s utilisée par %s" % (mac, ", ".join(ips)))
        else:
            out.append("normal : %s %s" % (mac, ", ".join(ips)))
    return out


DETECTEUR = Pattern(
    key="scapy_detecteur",
    name="Le détecteur de MAC usurpée",
    brief="Ranger les adresses IP par adresse MAC, puis donner l'alerte pour "
          "une MAC qui porte plusieurs IP, sauf si elle est autorisée.",
    why="Une MAC usurpée laisse une trace : une seule carte pour deux "
        "adresses.",
    lesson=(
        "Une machine peut répondre **deux fois** à la même question : une "
        "IP déjà notée ne compte pas une seconde fois.",
        "Un routeur porte souvent plusieurs adresses IP. C'est normal : "
        "on tient une liste de MAC **autorisées**.",
        "Le détecteur signale deux postes sur une même carte. Il ne peut "
        "pas désigner le vrai.",
    ),
    dims=_cas(RELEVES),
    derive=lambda p: {
        "releve": "\n".join('    ("%s", "%s"),' % c for c in _releve(p)),
        "autorisees": repr({_mac(m) for m in AUTORISEES}),
    },
    tpl="""# Le relevé de la découverte ARP : (adresse IP, adresse MAC)
releve = [
@releve@
]
autorisees = @autorisees@   # le routeur, qui porte deux adresses

ip_par_mac = {}
for ip, mac in releve:
    if mac not in ip_par_mac:
        ip_par_mac[mac] = []
    if @ajouter@:
        ip_par_mac[mac].append(ip)

for mac, ips in ip_par_mac.items():
    if @alerte@:
        print("ALERTE :", mac, "utilisée par", ", ".join(ips))
    else:
        print("normal :", mac, ", ".join(ips))""",
    blanks={
        "ajouter": ("Condition pour ajouter l'IP", _opts(
            ("a", "ip not in ip_par_mac[mac]",
             lambda ip, mac, table, _a: ip not in table[mac]),
            ("b", "True", lambda ip, mac, table, _a: True),
            ("c", "ip in ip_par_mac[mac]",
             lambda ip, mac, table, _a: ip in table[mac]),
            ("d", "mac not in autorisees",
             lambda ip, mac, table, a: mac not in a),
        )),
        "alerte": ("Condition de l'alerte", _opts(
            ("a", "len(ips) > 1 and mac not in autorisees",
             lambda mac, ips, a: len(ips) > 1 and mac not in a),
            ("b", "len(ips) > 1", lambda mac, ips, a: len(ips) > 1),
            ("c", "len(ips) >= 1 and mac not in autorisees",
             lambda mac, ips, a: len(ips) >= 1 and mac not in a),
            ("d", "len(ips) > 1 or mac not in autorisees",
             lambda mac, ips, a: len(ips) > 1 or mac not in a),
        )),
    },
    ref={"ajouter": "a", "alerte": "a"},
    rows=_detecteur_rows,
    level=3,
)


# --------------------------------------------------------------------------
# Le périmètre d'un scan
# --------------------------------------------------------------------------

# L'accord écrit : un réseau, une date de début et une date de fin. Puis
# les scans demandés : (adresse, jour). Un scan hors du réseau, un avant
# le début, un le dernier jour, un après la fin, un en plein milieu.
ACCORDS = (
    ("10.20.7.0/28", date(2027, 3, 8), date(2027, 3, 12),
     (("10.20.7.5", date(2027, 3, 10)), ("10.20.7.20", date(2027, 3, 10)),
      ("10.20.7.6", date(2027, 3, 5)), ("10.20.7.1", date(2027, 3, 12)),
      ("10.20.7.9", date(2027, 3, 15)))),
    ("10.20.7.32/27", date(2027, 4, 1), date(2027, 4, 9),
     (("10.20.7.40", date(2027, 4, 9)), ("10.20.7.70", date(2027, 4, 3)),
      ("10.20.7.33", date(2027, 4, 5)), ("10.20.7.50", date(2027, 3, 30)),
      ("10.20.7.62", date(2027, 4, 12)))),
    ("10.20.7.0/29", date(2027, 5, 17), date(2027, 5, 21),
     (("10.20.7.9", date(2027, 5, 18)), ("10.20.7.2", date(2027, 5, 21)),
      ("10.20.7.5", date(2027, 5, 19)), ("10.20.7.6", date(2027, 5, 24)),
      ("10.20.7.3", date(2027, 5, 14)))),
    ("10.20.7.64/28", date(2027, 6, 7), date(2027, 6, 11),
     (("10.20.7.70", date(2027, 6, 4)), ("10.20.7.66", date(2027, 6, 11)),
      ("10.20.7.90", date(2027, 6, 8)), ("10.20.7.75", date(2027, 6, 9)),
      ("10.20.7.79", date(2027, 6, 14)))),
)


def _perimetre_rows(p, get):
    reseau, debut, fin, demandes = ACCORDS[p["cas"]]
    reseau = ipaddress.ip_network(reseau)
    out = []
    for ip, jour in demandes:
        dedans = ipaddress.ip_address(ip) in reseau
        ok = get("dans")(dedans) and get("quand")(debut, jour, fin)
        out.append("%s %s %s" % (ip, jour.isoformat(),
                                 "autorisé" if ok else "refusé"))
    return out


def _date(jour):
    return "date(%d, %d, %d)" % (jour.year, jour.month, jour.day)


def _accord(p):
    reseau, debut, fin, demandes = ACCORDS[p["cas"]]
    return {"reseau": reseau, "debut": _date(debut), "fin": _date(fin),
            "demandes": "\n".join('    ("%s", %s),' % (ip, _date(jour))
                                  for ip, jour in demandes)}


PERIMETRE = Pattern(
    key="scapy_perimetre",
    name="Le périmètre d'un scan",
    brief="Avant chaque scan, vérifier que l'adresse est dans le périmètre "
          "de l'accord écrit, et le jour entre la date de début et la date "
          "de fin comprises.",
    why="Sans accord écrit, le scan le plus simple devient une intrusion "
        "punie par la loi.",
    lesson=(
        "Avant le premier paquet : un **accord écrit** du propriétaire, un "
        "**périmètre** (les adresses permises, et elles seules) et des "
        "**dates**.",
        "`ipaddress.ip_address(ip) in reseau` vaut `True` si l'adresse "
        "appartient au réseau.",
        "`debut <= jour <= fin` compte le premier et le dernier jour.",
    ),
    dims=_cas(ACCORDS),
    derive=_accord,
    tpl="""import ipaddress
from datetime import date

# L'accord écrit du client
reseau = ipaddress.ip_network("@reseau@")
debut, fin = @debut@, @fin@

demandes = [
@demandes@
]
for ip, jour in demandes:
    dedans = ipaddress.ip_address(ip) in reseau
    autorise = @dans@ and @quand@
    print(ip, jour, "autorisé" if autorise else "refusé")""",
    blanks={
        "dans": ("Test du périmètre", _opts(
            ("a", "dedans", lambda dedans: dedans),
            ("b", "not dedans", lambda dedans: not dedans),
        )),
        "quand": ("Test des dates", _opts(
            ("a", "debut <= jour <= fin",
             lambda debut, jour, fin: debut <= jour <= fin),
            ("b", "debut < jour < fin",
             lambda debut, jour, fin: debut < jour < fin),
            ("c", "jour <= fin", lambda debut, jour, fin: jour <= fin),
            ("d", "debut <= jour", lambda debut, jour, fin: debut <= jour),
        )),
    },
    ref={"dans": "a", "quand": "a"},
    rows=_perimetre_rows,
    level=3,
)


# --------------------------------------------------------------------------
# L'empoisonnement ARP
# --------------------------------------------------------------------------

# Les trames ARP d'une capture : (op, poste de psrc, poste de hwsrc,
# poste de pdst, poste de hwdst ou 0). Une victime demande la
# passerelle, la vraie répond, le pirate aussi.
CAPTURES = (
    ((1, 6, 6, 1, 0), (2, 1, 1, 6, 6), (2, 1, 9, 6, 6), (2, 9, 9, 5, 5)),
    ((1, 5, 5, 1, 0), (2, 1, 1, 5, 5), (2, 8, 8, 5, 5), (2, 1, 8, 5, 5)),
    ((1, 7, 7, 1, 0), (2, 1, 12, 7, 7), (2, 1, 1, 7, 7), (2, 12, 12, 6, 6)),
    ((1, 6, 6, 5, 0), (2, 5, 5, 6, 6), (2, 5, 11, 6, 6), (2, 11, 11, 1, 1)),
)


def _champs_capture(trame):
    op, psrc, hwsrc, pdst, hwdst = trame
    return {"op": op, "psrc": _ip(psrc), "hwsrc": _mac(hwsrc),
            "pdst": _ip(pdst),
            "hwdst": _mac(hwdst) if hwdst else "00:00:00:00:00:00"}


def _empoisonnement_rows(p, get):
    filtre, cle = get("filtre"), get("cle")
    macs_par_ip = {}
    for trame in CAPTURES[p["cas"]]:
        champs = _champs_capture(trame)
        if filtre(champs):
            macs_par_ip.setdefault(cle(champs), set()).add(champs["hwsrc"])
    out = []
    for ip, macs in macs_par_ip.items():
        if len(macs) > 1:
            out.append("ALERTE : %s annoncée par %s"
                       % (ip, ", ".join(sorted(macs))))
        else:
            out.append("%s : %s" % (ip, ", ".join(macs)))
    return out


def _trame_scapy(trame):
    champs = _champs_capture(trame)
    if champs["op"] == 1:
        return '    ARP(op=1, psrc="%s", hwsrc="%s", pdst="%s"),' % (
            champs["psrc"], champs["hwsrc"], champs["pdst"])
    return ('    ARP(op=2, psrc="%s", hwsrc="%s",\n'
            '        pdst="%s", hwdst="%s"),' % (
                champs["psrc"], champs["hwsrc"], champs["pdst"],
                champs["hwdst"]))


def _capture(p):
    return {"paquets": "\n".join(_trame_scapy(t) for t in CAPTURES[p["cas"]])}


def _lire(champ):
    return lambda champs: champs[champ]


EMPOISONNEMENT = Pattern(
    key="scapy_empoisonnement",
    name="L'empoisonnement ARP",
    brief="Dans une capture, ranger les adresses MAC par adresse IP "
          "annoncée, et donner l'alerte pour une IP annoncée par plusieurs "
          "MAC.",
    why="Le pirate garde sa MAC, mais répond à la place d'un autre : une "
        "IP pour deux MAC.",
    lesson=(
        "ARP ne contrôle rien : n'importe quelle carte peut répondre "
        "pour n'importe quelle adresse.",
        "Seules les **réponses** (`op` vaut 2) annoncent quelque chose. "
        "Une question (`op` vaut 1) ne fait que demander.",
        "L'adresse annoncée est `psrc`, la carte qui l'annonce `hwsrc`.",
    ),
    dims=_cas(CAPTURES),
    derive=_capture,
    tpl="""from scapy.all import ARP

# Les trames ARP de la capture, dans l'ordre d'arrivée
paquets = [
@paquets@
]

macs_par_ip = {}
for p in paquets:
    if @filtre@:
        macs_par_ip.setdefault(p.@cle@, set()).add(p.hwsrc)

for ip, macs in macs_par_ip.items():
    if len(macs) > 1:
        print("ALERTE :", ip, "annoncée par", ", ".join(sorted(macs)))
    else:
        print(ip, ":", ", ".join(macs))""",
    blanks={
        "filtre": ("Trames retenues", _opts(
            ("a", "p.op == 2", lambda c: c["op"] == 2),
            ("b", "p.op == 1", lambda c: c["op"] == 1),
            ("c", "True", lambda c: True),
            ("d", "p.op != 2", lambda c: c["op"] != 2),
        )),
        "cle": ("Adresse rangée", _opts(
            ("a", "psrc", _lire("psrc")),
            ("b", "pdst", _lire("pdst")),
            ("c", "hwdst", _lire("hwdst")),
            ("d", "hwsrc", _lire("hwsrc")),
        )),
    },
    ref={"filtre": "a", "cle": "a"},
    rows=_empoisonnement_rows,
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

PREDIRE_INTERPRETER = predict_from(
    INTERPRETER,
    key="scapy_predire_interpreter",
    name="Prédire : lire la réponse d'un port",
    why="Ouvert, fermé ou filtré, d'après la seule réponse.",
    level=2,
    output_format=("port <numéro> ouvert|fermé|filtré", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_PERIMETRE = predict_from(
    PERIMETRE,
    key="scapy_predire_perimetre",
    name="Prédire : le périmètre d'un scan",
    why="Une adresse hors du réseau, un jour hors des dates : refusé.",
    level=3,
    output_format=("<adresse> <AAAA-MM-JJ> autorisé|refusé", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_DETECTEUR = predict_from(
    DETECTEUR,
    key="scapy_predire_detecteur",
    name="Prédire : le détecteur de MAC usurpée",
    why="Un doublon qui n'en est pas un, un routeur autorisé, un vrai "
        "pirate.",
    level=3,
    output_format=("normal : <mac> <ip>[, <ip>]",
                   "ALERTE : <mac> utilisée par <ip>, <ip>", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_EMPOISONNEMENT = predict_from(
    EMPOISONNEMENT,
    key="scapy_predire_empoisonnement",
    name="Prédire : l'empoisonnement ARP",
    why="Lire une capture comme le ferait le détecteur.",
    level=4,
    output_format=("<ip> : <mac>",
                   "ALERTE : <ip> annoncée par <mac>, <mac>", "…"),
    lesson=PREDIRE_LECON,
)


# --------------------------------------------------------------------------
# Diagnostics
# --------------------------------------------------------------------------

# Le serveur qui répond au ping.
PINGS = (5, 6, 1, 8)

PING_TPL = """from scapy.all import ICMP, IP, Ether

moi, serveur = "@moi_mac@", "@mac@"
# La trame envoyée, puis la réponse que srp1 a rendue
ping = (Ether(src=moi, dst=serveur)
        / IP(src="@moi_ip@", dst="@ip@") / ICMP())
reponse = (Ether(src=serveur, dst=moi)
           / IP(src="@ip@", dst="@moi_ip@") / ICMP(type=0))

print("MAC de la machine qui répond :", ping[Ether].src)
print("adresse IP qui répond :", ping[IP].src)
print("type ICMP :", ping[ICMP].type)"""


BUG_PING = debug_pattern(
    key="scapy_bug_ping",
    name="Bug : lire la réponse à un ping",
    but="afficher l'adresse MAC, l'adresse IP et le type ICMP de la machine "
        "qui répond au ping",
    defaut="le script lit la trame envoyée (ping) au lieu de la réponse",
    sujet="Ce script",
    dims=_cas(PINGS),
    derive=lambda p: {"moi_mac": _mac(MOI), "moi_ip": _ip(MOI),
                      "mac": _mac(PINGS[p["cas"]]),
                      "ip": _ip(PINGS[p["cas"]])},
    tpl=PING_TPL,
    attendu=lambda p: [
        "MAC de la machine qui répond : %s" % _mac(PINGS[p["cas"]]),
        "adresse IP qui répond : %s" % _ip(PINGS[p["cas"]]),
        "type ICMP : 0"],
    obtenu=lambda p: [
        "MAC de la machine qui répond : %s" % _mac(MOI),
        "adresse IP qui répond : %s" % _ip(MOI),
        "type ICMP : 8"],
    diagnostics=(
        ("a", "Le script lit la trame envoyée, `ping`, au lieu de la "
              "réponse, `reponse`.",
         "Exact. Dans la trame envoyée, l'expéditeur, c'est vous : votre "
         "MAC, votre IP, et le type 8 (echo-request). La réponse porte "
         "l'adresse du serveur et le type 0 (echo-reply)."),
        ("b", "Il faut lire `dst` et non `src`.",
         "Non : dans la trame envoyée, `dst` donnerait bien le serveur, "
         "mais le type ICMP resterait 8. C'est la trame lue qui est "
         "fausse, pas le champ."),
        ("c", "Le serveur a répondu avec la MAC du poste : ARP s'est "
              "trompé.",
         "Non : la réponse porte bien `src=serveur`. Le script ne la lit "
         "simplement jamais."),
        ("d", "`ICMP()` doit recevoir `type=0` dans la trame envoyée.",
         "Non : un ping part avec le type 8 (echo-request), et c'est "
         "juste. Le type 0 est celui de la réponse."),
    ),
    bonne="a",
    level=2,
)


# Le port qui ne répond rien, puis les autres réponses.
SILENCES = (
    ((22, OUVERT), (443, FERME), (8080, MUET)),
    ((25, MUET), (80, OUVERT), (110, FERME)),
    ((53, OUVERT), (123, MUET), (853, FERME)),
    ((139, FERME), (445, OUVERT), (5900, MUET)),
)


def _silence(p, muet):
    return ["port %d %s" % (port, {OUVERT: "ouvert", FERME: "fermé",
                                   MUET: muet}[r])
            for port, r in SILENCES[p["cas"]]]


BUG_SILENCE = debug_pattern(
    key="scapy_bug_silence",
    name="Bug : traduire les réponses d'un scan",
    but="dire, pour chaque port, s'il est ouvert, fermé ou filtré",
    defaut="l'absence de réponse est traduite par « fermé » au lieu de "
           "« filtré »",
    sujet="Ce script",
    dims=_cas(SILENCES),
    derive=lambda p: {"reponses": "\n".join(
        "    %d: %s," % (port, _reponse_scapy(port, r, _ip(5)))
        for port, r in SILENCES[p["cas"]])},
    tpl="""from scapy.all import IP, TCP

# Les réponses reçues, telles que sr1 les rend (None : rien après 1 s)
reponses = {
@reponses@
}


def interpreter(reponse):
    if reponse is None:
        return "fermé"
    if not reponse.haslayer(TCP):
        return "filtré"
    drapeaux = reponse[TCP].flags
    if drapeaux == 0x12:
        return "ouvert"
    if drapeaux == 0x14:
        return "fermé"
    return "inattendu"


for port, reponse in reponses.items():
    print("port", port, interpreter(reponse))""",
    attendu=lambda p: _silence(p, "filtré"),
    obtenu=lambda p: _silence(p, "fermé"),
    diagnostics=(
        ("a", "Un port qui ne répond rien est traduit par « fermé » : il "
              "est filtré.",
         "Exact. Un port fermé répond, par un RST-ACK : aucun service "
         "n'écoute. Un port filtré ne répond pas du tout : un pare-feu "
         "jette la demande sans rien dire."),
        ("b", "Les drapeaux d'un port fermé sont `0x04`, pas `0x14`.",
         "Non : la réponse d'un port fermé est RST-ACK, soit `0x14`. Et "
         "le port fermé est déjà bien lu ; c'est un autre qui ne l'est "
         "pas."),
        ("c", "`haslayer(TCP)` plante quand la réponse vaut `None`.",
         "Non : le test `reponse is None` passe avant, et le script va "
         "jusqu'au bout. Le problème est ce qu'il renvoie."),
        ("d", "Il faut attendre plus d'une seconde la réponse.",
         "Non : attendre plus longtemps ne change rien à un pare-feu qui "
         "se tait. Le script doit lire le silence comme « filtré »."),
    ),
    bonne="a",
    level=3,
)


# Un relevé sans usurpation : un poste répond deux fois, le routeur
# est autorisé. Puis le poste qui répond deux fois.
DOUBLONS = (
    ((1, 1), (5, 5), (5, 5), (6, 6)),
    ((1, 1), (6, 6), (8, 8), (8, 8)),
    ((5, 5), (5, 5), (1, 1), (7, 7)),
    ((1, 1), (1, 1), (6, 6), (9, 9)),
)


def _doublons(p):
    return [(_ip(i), _mac(m)) for i, m in DOUBLONS[p["cas"]]]


def _doublon_obtenu(p):
    vus = {}
    for ip, mac in _doublons(p):
        vus.setdefault(mac, []).append(ip)
    return ["ALERTE : %s utilisée par %s" % (mac, ", ".join(ips))
            for mac, ips in vus.items() if len(ips) > 1]


BUG_DOUBLON = debug_pattern(
    key="scapy_bug_doublon",
    name="Bug : le détecteur qui crie pour rien",
    but="donner l'alerte seulement pour une MAC qui porte plusieurs "
        "adresses IP",
    defaut="une IP déjà notée est ajoutée une seconde fois : un poste qui "
           "répond deux fois déclenche une fausse alerte",
    sujet="Ce script",
    dims=_cas(DOUBLONS),
    derive=lambda p: {"releve": "\n".join(
        '    ("%s", "%s"),' % c for c in _doublons(p))},
    tpl="""# Le relevé de la découverte ARP : (adresse IP, adresse MAC)
releve = [
@releve@
]

ip_par_mac = {}
for ip, mac in releve:
    if mac not in ip_par_mac:
        ip_par_mac[mac] = []
    ip_par_mac[mac].append(ip)

alertes = 0
for mac, ips in ip_par_mac.items():
    if len(ips) > 1:
        print("ALERTE :", mac, "utilisée par", ", ".join(ips))
        alertes += 1
if alertes == 0:
    print("Aucune MAC en double.")""",
    attendu=lambda p: ["Aucune MAC en double."],
    obtenu=_doublon_obtenu,
    diagnostics=(
        ("a", "Une IP déjà notée est ajoutée une seconde fois : un poste "
              "qui répond deux fois semble porter deux adresses.",
         "Exact. La liste contient deux fois la même IP, et `len(ips)` "
         "vaut 2. Il faut tester `ip not in ip_par_mac[mac]` avant "
         "d'ajouter."),
        ("b", "Le poste a vraiment deux adresses : l'alerte est juste.",
         "Non : lisez la ligne d'alerte. Les deux adresses sont "
         "identiques. Une seule carte, une seule IP, qui a répondu deux "
         "fois."),
        ("c", "Il faut `len(ips) > 2` : deux réponses sont normales.",
         "Non : un pirate qui prend la MAC d'un autre ne donne que deux "
         "IP. Avec `> 2`, il passerait inaperçu."),
        ("d", "Il manque la liste des MAC autorisées.",
         "Non : elle sert pour un routeur à plusieurs adresses. Ici, il "
         "n'y a qu'une adresse, comptée deux fois."),
    ),
    bonne="a",
    level=3,
)


# Une capture : la passerelle et le pirate répondent à la même victime,
# un serveur aussi. (poste victime, poste pirate, poste du serveur)
DISPUTES = ((6, 9, 5), (5, 8, 6), (7, 12, 5), (8, 11, 6))


def _dispute(p):
    victime, pirate, serveur = DISPUTES[p["cas"]]
    return [(2, 1, 1, victime, victime), (2, 1, pirate, victime, victime),
            (2, serveur, serveur, victime, victime)]


def _dispute_rows(p, cle):
    macs_par_ip = {}
    for trame in _dispute(p):
        champs = _champs_capture(trame)
        macs_par_ip.setdefault(champs[cle], set()).add(champs["hwsrc"])
    out = []
    for ip, macs in macs_par_ip.items():
        if len(macs) > 1:
            out.append("ALERTE : %s annoncée par %s"
                       % (ip, ", ".join(sorted(macs))))
        else:
            out.append("%s : %s" % (ip, ", ".join(macs)))
    return out


BUG_DISPUTE = debug_pattern(
    key="scapy_bug_dispute",
    name="Bug : l'adresse disputée",
    but="trouver l'adresse IP annoncée par plusieurs cartes dans une "
        "capture de réponses ARP",
    defaut="les MAC sont rangées par pdst (l'adresse de celui qui a "
           "demandé) au lieu de psrc (l'adresse annoncée)",
    sujet="Ce script",
    dims=_cas(DISPUTES),
    derive=lambda p: {"paquets": "\n".join(_trame_scapy(t)
                                           for t in _dispute(p))},
    tpl="""from scapy.all import ARP

# Les réponses ARP de la capture, dans l'ordre d'arrivée
paquets = [
@paquets@
]

macs_par_ip = {}
for p in paquets:
    macs_par_ip.setdefault(p.pdst, set()).add(p.hwsrc)

for ip, macs in macs_par_ip.items():
    if len(macs) > 1:
        print("ALERTE :", ip, "annoncée par", ", ".join(sorted(macs)))
    else:
        print(ip, ":", ", ".join(macs))""",
    attendu=lambda p: _dispute_rows(p, "psrc"),
    obtenu=lambda p: _dispute_rows(p, "pdst"),
    diagnostics=(
        ("a", "Les MAC sont rangées sous `pdst`, l'adresse de celui qui a "
              "demandé, au lieu de `psrc`, l'adresse annoncée.",
         "Exact. Toutes les réponses vont à la même victime : rangées "
         "sous `pdst`, elles s'entassent sous son adresse. L'adresse que "
         "chacun prétend avoir, c'est `psrc`."),
        ("b", "Il faut ranger `hwdst` et non `hwsrc`.",
         "Non : `hwdst` est la carte de la victime, la même pour toutes "
         "les réponses. La carte qui annonce, c'est bien `hwsrc`."),
        ("c", "Il faut d'abord ne garder que les réponses, `op == 2`.",
         "Non : la capture ne contient ici que des réponses. Le filtre ne "
         "changerait rien à la sortie."),
        ("d", "Un ensemble ne garde pas l'ordre : il faut une liste.",
         "Non : l'ordre n'importe pas, et `sorted` le fixe à "
         "l'affichage. Un ensemble évite justement de compter deux fois "
         "la même carte."),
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
    ("Sur le réseau local, quelle adresse dit à quelle carte remettre la "
     "trame ?",
     ("L'adresse MAC",
      "L'adresse IP",
      "Le numéro de port",
      "Le nom de la machine"),
     0, 1,
     "L'adresse IP dit vers quelle machine aller, l'adresse MAC à quelle "
     "carte remettre la trame sur le réseau local. ARP fait le lien entre "
     "les deux."),

    ("Pourquoi un pare-feu préfère-t-il souvent ne rien répondre plutôt "
     "que refuser par un RST ?",
     ("Le silence ne confirme pas que la machine existe, et le scan perd "
      "du temps",
      "Un RST ouvrirait le port au pirate",
      "Le RST est réservé aux ports ouverts",
      "Ne rien répondre chiffre la connexion"),
     0, 2,
     "Un port fermé répond : la machine existe. Un port filtré se tait : "
     "le pirate ne sait rien, et attend à chaque port."),

    ("Pourquoi la découverte ARP ne trouve-t-elle que les machines de son "
     "propre réseau ?",
     ("Un routeur ne transmet pas les trames de diffusion ARP",
      "ARP ne connaît que les adresses MAC commençant par 02",
      "Les autres réseaux ont un pare-feu qui bloque ARP",
      "Scapy limite la recherche à 256 adresses"),
     0, 3,
     "La question ARP part à `ff:ff:ff:ff:ff:ff` : toutes les cartes du "
     "réseau local, et elles seules. Le routeur ne la fait pas suivre."),

    ("Votre détecteur signale une MAC qui porte deux adresses IP. Que "
     "pouvez-vous en conclure ?",
     ("Deux postes utilisent la même carte, sans savoir lequel ment",
      "Le poste à la plus grande adresse IP est le pirate",
      "Le poste à la plus petite adresse IP est le pirate",
      "L'adresse MAC prouve l'identité du vrai poste"),
     0, 4,
     "Deux postes partagent une carte, et rien dans le relevé ne dit "
     "lequel est légitime. Il faut regarder ailleurs : le port du "
     "commutateur de chaque poste, ou l'inventaire. Une adresse MAC se "
     "change en quelques commandes : elle ne prouve rien."),
)


def _question(rang, question, choices, answer, level, explanation):
    choices, answer = _tourner(choices, answer, rang)
    return qcm_pattern("scapy_q%02d" % rang, rang, question, choices, answer,
                       level, explanation)


QCM = tuple(_question(number + 1, *entree)
            for number, entree in enumerate(QUESTIONS))


PATTERNS = one_line_per_blank((COUCHES,)) + (
    SYN, INTERPRETER, ARP_TOUS, RELEVER, DETECTEUR, PERIMETRE,
    EMPOISONNEMENT,
    PREDIRE_INTERPRETER, PREDIRE_PERIMETRE, PREDIRE_DETECTEUR,
    PREDIRE_EMPOISONNEMENT,
    BUG_PING, BUG_SILENCE, BUG_DOUBLON, BUG_DISPUTE) + QCM

MODULE = Module(
    key="secu_scapy",
    title="Séance 2 : Scapy",
    level=2,
    summary="Construire des trames réseau avec Scapy : couches, scan de "
            "ports (ouvert, fermé ou filtré), découverte ARP, MAC usurpée "
            "et son détecteur, empoisonnement ARP, et le périmètre d'un "
            "scan autorisé.",
    keys=tuple(p.key for p in PATTERNS),
)
