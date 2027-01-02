"""Module « Séance 4 : Chiffrement », du chapitre Programmation sécurisée.

La quatrième séance du cours de sécurité avec Python : chiffrer un
fichier avec Fernet, lire ce qu'un jeton laisse voir, repérer une
modification, retrouver une clé restée dans l'historique git, ranger la
clé hors du code, comparer Fernet et SecretBox, protéger un coffre par
un mot de passe, et ce que change le chiffrement après un vol (RGPD).

Les exercices sont de courts scripts Python, comme ceux des séances
précédentes. Le chiffrement tire un IV au hasard à chaque appel : un
script qui afficherait un jeton neuf ne donnerait jamais deux fois la
même sortie. Les scripts ouvrent donc des **jetons fabriqués à
l'avance**, écrits en dur, ou n'affichent d'un jeton neuf que sa
longueur et son verdict. La clé de ces jetons n'est écrite nulle part :
le script la lit dans la variable `FERNET_KEY`, comme à l'atelier. La
sortie est recalculée ici en Python pur, sans importer cryptography.

Le décor reste la Torréfaction Orvane : clients, messages et clés sont
inventés, et l'on ne reprend ni les données ni les solutions de
l'atelier.
"""

import base64
import hashlib
import math
from datetime import datetime, timezone

from ..engine import Module, Pattern, _opts, debug_pattern, predict_from, \
    qcm_pattern
from .qcm_docker import _tourner


def _cas(donnees):
    """Un tirage par jeu de données : la cible d'un élève reste la même."""
    return (("cas", 0, len(donnees) - 1),)


def _vrai(valeur):
    return lambda *_args: valeur


# --------------------------------------------------------------------------
# Les jetons fabriqués à l'avance
# --------------------------------------------------------------------------

# Pour chaque tirage : deux messages chiffrés avec la clé du secret
# FERNET_KEY (« commande » et « livraison »), le premier abîmé d'un
# caractère (« abîmé »), et un message chiffré avec une autre clé
# (« autre clé »). Générés une fois pour toutes ; la clé n'est pas ici.
JETONS = (
    {
        "commande": (
            "gAAAAABrjnUYc-KXeknAHliSqgp59N9qe1PN_2jv6sDhp2PWDd2i2lM4",
            "BxuzEa_XY80A4kgtyL1nRP634Cd8x91OeDG_b5l3NA95NijAG4xtdWQk",
            "arKh_jA=",
        ),
        "livraison": (
            "gAAAAABrOQXpMGqjFij3qKSkoK0xgyi45j4xCHrzT2EOFPidv8tXbytv",
            "Oz2BQbix6jnvwzdRvLli4pAc0xXUbkdkt3eUAE9qckvNe-vTbrfpeR6S",
            "q2x2PVs=",
        ),
        "abîmé": (
            "gAAAAABrjnUYc-KXeknAHliSqgp59N9qe1PN_2jv6sDhp2PWDd2i2lM4",
            "BxuzBa_XY80A4kgtyL1nRP634Cd8x91OeDG_b5l3NA95NijAG4xtdWQk",
            "arKh_jA=",
        ),
        "autre clé": (
            "gAAAAABrOQXp9ZYqOhy5Vw9cwbiO4EnOYMY10VVrqmcB_dDc2w8R-JNd",
            "XxVoZ0O24OeBvt5oPhBDST38-1wEfQ_cvxTCKhe5uA==",
        ),
    },
    {
        "commande": (
            "gAAAAABrv6c8C7pSZxRdaoaCprmoJlfGZ3LNWxyqDqmr3OyaZWQRYNBH",
            "hbi15wIcUn8qHizn68cKRTrYk5ICbDbmavRpiX9zBQJyG2riMJa-MsvA",
            "qWzj2Nw=",
        ),
        "livraison": (
            "gAAAAABrOQXpy94mQNqc7qWF3eNZoEe5-mSMK_TSY6-vQetQ8fXl67X6",
            "EAkjauefFfO5ZlCToztwHKi0KVH_iRq2irVldZpDog==",
        ),
        "abîmé": (
            "gAAAAABrv6c8C7pSZxRdaoaCprmoJlfGZ3LNWxyqDqmr3OyaZWQRYNBH",
            "hbi1BwIcUn8qHizn68cKRTrYk5ICbDbmavRpiX9zBQJyG2riMJa-MsvA",
            "qWzj2Nw=",
        ),
        "autre clé": (
            "gAAAAABrOQXpnABnoEvz1ouHAKKciIzo0pLQkEP-T7_W2lkFkr3v4kcw",
            "oJUad22YM2LVGg2r7VyEfSoRAjDJ7A92t8Ic2CtGcA==",
        ),
    },
    {
        "commande": (
            "gAAAAABr791sud15mZtILO6hya1uQwzNf_D45m3kEStoAZiU2gsHQVRB",
            "TqxeMvg9h7-zmuXSik0XM8qZk4D_cyoLCBbXibQLaA==",
        ),
        "livraison": (
            "gAAAAABrOQXp6cjt3q3pSeBipcOb-Eps7gaKOuJj4iZpbpXagsssHDgP",
            "2lGsH4ZUACvUuX8T5pfzHdE8hceua38tRFaKYOTrZUBEw74CC5GSvdwT",
            "EDayt9A=",
        ),
        "abîmé": (
            "gAAAAABr791sud15mZtILO6hya1uQwzNf_D45m3kEStoAZiU2gsHQVRB",
            "TqxeBvg9h7-zmuXSik0XM8qZk4D_cyoLCBbXibQLaA==",
        ),
        "autre clé": (
            "gAAAAABrOQXpkp9Sdp3I9dhGHVrFixf55bFSmgQUgB-S9tyxq_9rj0bU",
            "XjJH2Ct7Qwi_KnWG5GB5R7xMJWEx1pNU5v9nbr-oNQ==",
        ),
    },
    {
        "commande": (
            "gAAAAABsAIg4u-3FEYgeZ2_WrAO26RXBc32llgNTApJX2V4JydsiwYTg",
            "BRw176WUU9PWnEOrsSr5Vxz38-LXPDBh7pgaizsG2PtcaMpsLINRma4V",
            "Y7Dj72s=",
        ),
        "livraison": (
            "gAAAAABrOQXpXyzy1cAOCeDILTFkPsFXwNXDO1pZBsW5RQIgl2yEVpW0",
            "DDqyVWp5UiHAinuMuDI4DU8GT9A3B_rlAIlMr6pNwQ==",
        ),
        "abîmé": (
            "gAAAAABsAIg4u-3FEYgeZ2_WrAO26RXBc32llgNTApJX2V4JydsiwYTg",
            "BRw1B6WUU9PWnEOrsSr5Vxz38-LXPDBh7pgaizsG2PtcaMpsLINRma4V",
            "Y7Dj72s=",
        ),
        "autre clé": (
            "gAAAAABrOQXpOVSTEbU5gtXZuXWovZ3o9BUskoZZ4rh8XjNgDeGLK1KZ",
            "itmXyqyJaRFv343DVLDuQKugJTO7XDAF8gWppvklHQ==",
        ),
    },
)

MESSAGES = (
    {"commande": 'Quai 4, mardi 6 h',
     "livraison": 'Sacs de moka : 12'},
    {"commande": 'Réserve : allée 7',
     "livraison": 'Livraison jeudi'},
    {"commande": 'Serre nord, 8 h',
     "livraison": 'Tarif pro : -15 %'},
    {"commande": 'Colis pour Brest',
     "livraison": 'Remise : 40 €'},
)


def _jeton(cas, nom):
    return "".join(JETONS[cas][nom])


# --------------------------------------------------------------------------
# Du texte aux octets
# --------------------------------------------------------------------------

MESSAGES_TEXTE = (
    ("Réunion à 9 h", "Quai n°4", "Café crème"),
    ("Dépôt été", "Arôme noisette", "Livré"),
    ("Thé vert", "Colis déjà parti", "Sac n°12"),
    ("Dégustation", "Torréfié à cœur", "Prêt"),
)


def _encoder_rows(p, get):
    conversion = get("conversion")
    return ["%d caractères, %d octets" % (len(m), conversion(m))
            for m in MESSAGES_TEXTE[p["cas"]]]


ENCODER = Pattern(
    key="chif_encoder",
    name="Du texte aux octets",
    brief="Convertir chaque message en octets UTF-8, comme le demande "
          "encrypt, puis comparer le nombre de caractères et d'octets.",
    why="Fernet chiffre des octets, pas du texte. La conversion se fait "
        "avant.",
    lesson=(
        "`encrypt` attend des **octets** (`bytes`). "
        "`message.encode(\"utf-8\")` les fabrique, `decode` fait le "
        "chemin inverse.",
        "En UTF-8, une lettre sans accent prend un octet ; `é`, `à`, `°` "
        "en prennent deux, `œ` aussi.",
        "`encode(\"ascii\", \"ignore\")` jette en silence ce qu'il ne sait "
        "pas écrire : le message n'est plus le même.",
    ),
    dims=_cas(MESSAGES_TEXTE),
    derive=lambda p: {"messages": repr(list(MESSAGES_TEXTE[p["cas"]]))},
    tpl="""for message in @messages@:
    donnees = @conversion@
    print(len(message), "caractères,", len(donnees), "octets")""",
    blanks={
        "conversion": ("Conversion en octets", _opts(
            ("a", 'message.encode("utf-8")',
             lambda m: len(m.encode("utf-8"))),
            ("b", 'message.encode("utf-16")',
             lambda m: len(m.encode("utf-16"))),
            ("c", 'message.encode("ascii", "ignore")',
             lambda m: len(m.encode("ascii", "ignore"))),
            ("d", "list(message)", lambda m: len(m)),
        )),
    },
    ref={"conversion": "a"},
    rows=_encoder_rows,
    level=1,
)


# --------------------------------------------------------------------------
# Ce qu'un jeton laisse voir
# --------------------------------------------------------------------------

def _tranche(texte):
    """`[1:9]` -> slice(1, 9), `[-1:]` -> slice(-1, None)."""
    debut, fin = texte.strip("[]").split(":")
    return slice(int(debut) if debut else None, int(fin) if fin else None)


def _octets(p):
    return base64.urlsafe_b64decode(_jeton(p["cas"], "commande"))


def _jeton_rows(p, get):
    octets = _octets(p)
    instant = int.from_bytes(octets[_tranche(get("horodatage")())], "big")
    return ["version : %s" % octets[_tranche(get("version")())].hex(),
            "date : %s" % datetime.fromtimestamp(instant, timezone.utc),
            "iv : %d octets" % len(octets[_tranche(get("iv")())]),
            "contenu : %d octets" % len(octets[25:-32])]


def _tranches(*textes):
    return _opts(*[(lettre, texte, _vrai(texte))
                   for lettre, texte in zip("abcd", textes)])


JETON = Pattern(
    key="chif_jeton",
    name="Ce qu'un jeton laisse voir",
    brief="Découper un jeton Fernet sans la clé : afficher sa version, la "
          "date du chiffrement, la taille de l'IV et celle du contenu.",
    why="Le message est illisible, mais l'heure à laquelle il a été "
        "chiffré ne l'est pas.",
    lesson=(
        "Un jeton Fernet, une fois décodé de la base64, s'enchaîne ainsi : "
        "la **version** (1 octet, `80`), l'**horodatage** (8 octets), "
        "l'**IV** (16 octets), le **contenu** chiffré, puis le **sceau** "
        "HMAC (32 octets).",
        "`octets[1:9]` prend les octets d'indice 1 à 8 : l'horodatage, en "
        "secondes depuis 1970.",
        "Seul le contenu est chiffré. Version, date et IV se lisent sans "
        "la clé.",
    ),
    dims=_cas((0, 1, 2, 3)),
    derive=lambda p: {"jeton": _jeton(p["cas"], "commande")},
    tpl="""import base64
from datetime import datetime, timezone

# Un jeton Fernet, lu sans la clé
jeton = b"@jeton@"

octets = base64.urlsafe_b64decode(jeton)
print("version :", octets@version@.hex())
instant = int.from_bytes(octets@horodatage@, "big")
print("date :", datetime.fromtimestamp(instant, timezone.utc))
print("iv :", len(octets@iv@), "octets")
print("contenu :", len(octets[25:-32]), "octets")""",
    blanks={
        "version": ("Tranche de la version",
                    _tranches("[:1]", "[:2]", "[1:2]", "[-1:]")),
        "horodatage": ("Tranche de l'horodatage",
                       _tranches("[1:9]", "[1:5]", "[1:8]", "[0:1]")),
        "iv": ("Tranche de l'IV",
               _tranches("[9:25]", "[9:17]", "[:9]", "[9:]")),
    },
    ref={"version": "a", "horodatage": "a", "iv": "a"},
    rows=_jeton_rows,
    level=2,
)


# --------------------------------------------------------------------------
# Ouvrir les jetons
# --------------------------------------------------------------------------

OUVERTS = ("commande", "abîmé", "autre clé")


def _ouvre(cas, nom):
    """Le message en clair si Fernet ouvre le jeton, None s'il le refuse."""
    return MESSAGES[cas].get(nom)


class _Refus(Exception):
    """`decrypt` a levé InvalidToken."""


def _dechiffre(clair, _jeton_txt):
    if clair is None:
        raise _Refus()
    return clair


def _ouvrir_rows(p, get):
    if not get("variable")():
        return ["La clé est absente de ce terminal."]
    ok, ko = get("ok"), get("ko")
    out = []
    for nom in OUVERTS:
        try:
            valeur = ok(_ouvre(p["cas"], nom), _jeton(p["cas"], nom))
        except _Refus:
            valeur = ko()
        out.append("%s : %s" % (nom, valeur))
    return out


def _jetons_dico(p, noms):
    return "\n".join('    "%s": b"%s",' % (nom, _jeton(p["cas"], nom))
                     for nom in noms)


OUVRIR = Pattern(
    key="chif_ouvrir",
    name="Ouvrir les jetons",
    brief="Lire la clé dans le secret FERNET_KEY, puis ouvrir chaque jeton : "
          "renvoyer le message, ou « refusé » si Fernet le rejette.",
    why="Un jeton s'ouvre en entier avec la bonne clé, ou pas du tout.",
    lesson=(
        "GitHub dépose le secret dans une variable d'environnement : "
        "`os.environ.get(\"FERNET_KEY\")`. Le nom doit être exact.",
        "`coffre.decrypt(jeton)` rend les octets du message, "
        "`.decode()` le texte.",
        "Un jeton abîmé, ou chiffré avec une autre clé, lève "
        "`InvalidToken` : on l'attrape dans `except`.",
    ),
    dims=_cas((0, 1, 2, 3)),
    derive=lambda p: {"jetons": _jetons_dico(p, OUVERTS)},
    tpl="""import os

from cryptography.fernet import Fernet, InvalidToken

cle = os.environ.get(@variable@)   # la clé, rangée dans un secret GitHub
jetons = {
@jetons@
}


def ouvrir(coffre, jeton):
    try:
        return @ok@
    except InvalidToken:
        return @ko@


if cle is None:
    print("La clé est absente de ce terminal.")
else:
    coffre = Fernet(cle)
    for nom, jeton in jetons.items():
        print(nom, ":", ouvrir(coffre, jeton))""",
    blanks={
        "variable": ("Nom de la variable", _opts(
            ("a", '"FERNET_KEY"', _vrai(True)),
            ("b", '"CLE"', _vrai(False)),
            ("c", '"fernet_key"', _vrai(False)),
            ("d", '"SECRET_KEY"', _vrai(False)),
        )),
        "ok": ("Quand le jeton s'ouvre", _opts(
            ("a", "coffre.decrypt(jeton).decode()", _dechiffre),
            ("b", "True", lambda _c, _j: True),
            ("c", '"ouvert"', lambda _c, _j: "ouvert"),
            ("d", "jeton.decode()[:12]", lambda _c, j: j[:12]),
        )),
        "ko": ("Quand Fernet refuse", _opts(
            ("a", '"refusé"', _vrai("refusé")),
            ("b", "None", _vrai(None)),
            ("c", "False", _vrai(False)),
            ("d", '"illisible"', _vrai("illisible")),
        )),
    },
    ref={"variable": "a", "ok": "a", "ko": "a"},
    rows=_ouvrir_rows,
    level=2,
)


# --------------------------------------------------------------------------
# La clé restée dans l'historique
# --------------------------------------------------------------------------

def _fausse_cle(graine):
    """Une clé Fernet inventée : 32 octets en base64, 44 caractères."""
    return base64.urlsafe_b64encode(
        hashlib.sha256(graine.encode()).digest()).decode()


# Le fichier, l'auteur du commit qui retire la clé, et son message.
HISTORIQUES = (
    ("sauvegarde.py", "Camille", "Je retire la clé du code"),
    ("export.py", "Noé", "Clé déplacée dans un secret"),
    ("coffre.py", "Inès", "Nettoyage avant publication"),
    ("archivage.py", "Malo", "Plus de clé en dur"),
)


def _historique(p):
    fichier, auteur, message = HISTORIQUES[p["cas"]]
    cle = _fausse_cle("historique %d" % p["cas"])
    return [
        "commit 4f1c2e9",
        "Auteur : %s" % auteur,
        "    %s" % message,
        "--- a/%s" % fichier,
        "+++ b/%s" % fichier,
        " from cryptography.fernet import Fernet",
        "-CLE = \"%s\"" % cle,
        "+CLE = os.environ[\"FERNET_KEY\"]",
        "commit 0b7d3a1",
        "Auteur : %s" % auteur,
        "    Première version",
        "+from cryptography.fernet import Fernet",
        "+CLE = \"%s\"" % cle,
    ]


def _historique_rows(p, get):
    signe, motif = get("signe")(), get("motif")()
    return ["%d %s" % (numero, ligne)
            for numero, ligne in enumerate(_historique(p), 1)
            if ligne.startswith(signe) and motif in ligne]


HISTORIQUE = Pattern(
    key="chif_historique",
    name="La clé restée dans l'historique",
    brief="Dans la sortie de git log -p, afficher la ligne retirée qui "
          "contenait la clé, avec son numéro.",
    why="Retirer une clé du code ne la retire pas de l'historique.",
    lesson=(
        "Dans `git log -p`, une ligne qui commence par `-` a été "
        "**retirée**, une ligne qui commence par `+` a été **ajoutée**.",
        "La ligne retirée reste lisible par tous ceux qui ont le dépôt, "
        "ou une copie.",
        "Dès qu'elle a été lisible, même un instant, la clé doit être "
        "**remplacée**.",
    ),
    dims=_cas(HISTORIQUES),
    derive=lambda p: {"historique": "\n".join(_historique(p))},
    tpl="""# La sortie de git log -p, telle que le terminal l'affiche
historique = \"\"\"\\
@historique@
\"\"\"

for numero, ligne in enumerate(historique.splitlines(), 1):
    if ligne.startswith(@signe@) and @motif@ in ligne:
        print(numero, ligne)""",
    blanks={
        "signe": ("Début de la ligne", _opts(
            ("a", '"-"', _vrai("-")),
            ("b", '"+"', _vrai("+")),
            ("c", '" "', _vrai(" ")),
            ("d", '"commit"', _vrai("commit")),
        )),
        "motif": ("Ce que la ligne contient", _opts(
            ("a", "'CLE = \"'", _vrai('CLE = "')),
            ("b", '"os.environ"', _vrai("os.environ")),
            ("c", '"Fernet"', _vrai("Fernet")),
            ("d", '"FERNET_KEY"', _vrai("FERNET_KEY")),
        )),
    },
    ref={"signe": "a", "motif": "a"},
    rows=_historique_rows,
    level=2,
)


# --------------------------------------------------------------------------
# Une clé écrite dans le code
# --------------------------------------------------------------------------

# Chaque jeu : des fichiers du dépôt. Un seul contient une vraie clé
# Fernet (44 caractères, finit par « = ») ; les autres tendent des
# pièges : une empreinte de 44 caractères sans « = », un « == » de
# comparaison, une adresse longue.
def _fichiers(p):
    cle = _fausse_cle("code %d" % p["cas"])
    empreinte = hashlib.sha256(("empreinte %d" % p["cas"]).encode()) \
        .hexdigest()[:44]
    noms = (("sauvegarde.py", "config.py", "README.md"),
            ("export.py", "reglages.py", "NOTES.md"),
            ("coffre.py", "parametres.py", "LISEZMOI.md"),
            ("archivage.py", "options.py", "AIDE.md"))[p["cas"]]
    return (
        (noms[0], 'CLE = "%s"' % cle),
        (noms[1], 'EMPREINTE = "%s"' % empreinte),
        (noms[2], "si reponse == attendu : voir "
                  "https://docs.orvane.example/coffre/installation"),
    )


def _mots(texte):
    return texte.replace('"', " ").split()


def _cle_code_rows(p, get):
    test = get("test")
    out = []
    for nom, texte in _fichiers(p):
        for mot in _mots(texte):
            if test(mot):
                out.append("%s : %s…" % (nom, mot[:8]))
    return out or ["aucune clé trouvée"]


CLE_CODE = Pattern(
    key="chif_cle_code",
    name="Une clé écrite dans le code",
    brief="Chercher, dans chaque fichier du dépôt, un mot qui a la forme "
          "d'une clé Fernet : 44 caractères, terminés par « = ».",
    why="Le code part sur GitHub. Une clé qui s'y trouve est une clé "
        "publiée.",
    lesson=(
        "Une clé Fernet, c'est 32 octets écrits en base64 : **44 "
        "caractères**, dont le dernier est `=`.",
        "Un seul critère ne suffit pas : une empreinte peut faire 44 "
        "caractères, et `==` finit aussi par `=`.",
        "On n'affiche que le début du mot trouvé : le rapport ne doit pas "
        "publier la clé à son tour.",
    ),
    dims=_cas((0, 1, 2, 3)),
    derive=lambda p: {"fichiers": "\n".join(
        "    %r: %r," % f for f in _fichiers(p))},
    tpl="""# Le contenu de quelques fichiers du dépôt
fichiers = {
@fichiers@
}

trouve = False
for nom, texte in fichiers.items():
    for mot in texte.replace('"', " ").split():
        if @test@:
            print(nom, ":", mot[:8] + "…")
            trouve = True
if not trouve:
    print("aucune clé trouvée")""",
    blanks={
        "test": ("Forme d'une clé", _opts(
            ("a", 'len(mot) == 44 and mot.endswith("=")',
             lambda m: len(m) == 44 and m.endswith("=")),
            ("b", "len(mot) == 44", lambda m: len(m) == 44),
            ("c", 'mot.endswith("=")', lambda m: m.endswith("=")),
            ("d", "len(mot) > 20", lambda m: len(m) > 20),
        )),
    },
    ref={"test": "a"},
    rows=_cle_code_rows,
    level=3,
)


# --------------------------------------------------------------------------
# Après un vol : ce que dit le RGPD
# --------------------------------------------------------------------------

# (incident, données chiffrées, clé restée à l'abri, risque élevé pour
# les personnes)
INCIDENTS = (
    (("disque de sauvegarde", True, True, True),
     ("clé USB du commercial", True, False, True),
     ("portable de l'accueil", False, False, True),
     ("carnet de commandes", False, False, False)),
    (("serveur de test", True, False, False),
     ("tablette de livraison", True, True, True),
     ("classeur du stand", False, False, True),
     ("copie de la paie", True, True, False)),
    (("sauvegarde du soir", False, False, False),
     ("disque externe", True, False, True),
     ("téléphone du chef", True, True, True),
     ("export des clients", False, False, True)),
    (("archive des factures", True, True, True),
     ("poste du comptable", False, False, True),
     ("clé USB du salon", True, False, True),
     ("liste des fournisseurs", False, False, False)),
)


def _rgpd_rows(p, get):
    incomprehensible, personnes = get("incomprehensible"), get("personnes")
    out = []
    for nom, chiffre, a_l_abri, risque in INCIDENTS[p["cas"]]:
        illisible = incomprehensible(chiffre, a_l_abri)
        mesures = ["registre"]
        if not illisible:
            mesures.append("CNIL")
        if personnes(risque, illisible):
            mesures.append("personnes")
        out.append("%s : %s" % (nom, ", ".join(mesures)))
    return out


RGPD = Pattern(
    key="chif_rgpd",
    name="Après un vol : ce que dit le RGPD",
    brief="Pour chaque incident, dire qui prévenir : le registre toujours, "
          "la CNIL si les données volées sont lisibles, les personnes si en "
          "plus le risque est élevé.",
    why="Après un vol, les obligations dépendent de ce que le voleur peut "
        "lire.",
    lesson=(
        "Tout incident se note dans un **registre** (article 33).",
        "Des données bien chiffrées, dont la clé est restée à l'abri, sont "
        "**incompréhensibles** pour le voleur. Si la clé était avec elles, "
        "c'est comme si elles étaient en clair.",
        "Lisibles : on prévient la **CNIL**, si possible sous 72 heures. "
        "Lisibles **et** à risque élevé : on prévient aussi les "
        "**personnes** (article 34).",
    ),
    dims=_cas(INCIDENTS),
    derive=lambda p: {"incidents": "\n".join(
        "    (%r, %s, %s, %s)," % i for i in INCIDENTS[p["cas"]])},
    tpl="""# (incident, données chiffrées, clé restée à l'abri, risque élevé)
incidents = [
@incidents@
]

for nom, chiffre, cle_a_l_abri, risque_eleve in incidents:
    incomprehensible = @incomprehensible@
    mesures = ["registre"]
    if not incomprehensible:
        mesures.append("CNIL")
    if @personnes@:
        mesures.append("personnes")
    print(nom, ":", ", ".join(mesures))""",
    blanks={
        "incomprehensible": ("Données incompréhensibles", _opts(
            ("a", "chiffre and cle_a_l_abri", lambda c, a: c and a),
            ("b", "chiffre", lambda c, a: c),
            ("c", "chiffre or cle_a_l_abri", lambda c, a: c or a),
            ("d", "not chiffre", lambda c, a: not c),
        )),
        "personnes": ("Prévenir les personnes", _opts(
            ("a", "risque_eleve and not incomprehensible",
             lambda r, i: r and not i),
            ("b", "risque_eleve", lambda r, i: r),
            ("c", "not incomprehensible", lambda r, i: not i),
            ("d", "risque_eleve or not incomprehensible",
             lambda r, i: r or not i),
        )),
    },
    ref={"incomprehensible": "a", "personnes": "a"},
    rows=_rgpd_rows,
    level=3,
)


# --------------------------------------------------------------------------
# Fernet ou SecretBox : la taille
# --------------------------------------------------------------------------

TAILLES = ((5, 16, 43), (1, 15, 40), (10, 31, 64), (0, 20, 48))


def _taille_fernet(n, entete=25, sceau=32):
    return 4 * math.ceil((entete + 16 * (n // 16 + 1) + sceau) / 3)


def _tailles_rows(p, get):
    entete, sceau, ajout = get("entete")(), get("sceau")(), get("ajout")()
    return ["%d octets : Fernet %d / %d, SecretBox %d / %d" % (
        n, _taille_fernet(n, entete, sceau), _taille_fernet(n),
        n + ajout, n + 40) for n in TAILLES[p["cas"]]]


def _nombres(*valeurs):
    return _opts(*[(lettre, str(v), _vrai(v))
                   for lettre, v in zip("abcd", valeurs)])


TAILLE = Pattern(
    key="chif_tailles",
    name="Fernet ou SecretBox : la taille",
    brief="Calculer la taille d'un message chiffré avec Fernet et avec "
          "SecretBox, et la comparer à celle que rendent les bibliothèques.",
    why="Chaque octet ajouté a une raison : savoir lesquels, c'est savoir "
        "ce que contient un message chiffré.",
    lesson=(
        "Fernet ajoute 1 octet de version, 8 de date, 16 d'IV, complète "
        "le contenu par blocs de 16, ajoute un sceau de 32 octets, puis "
        "écrit le tout en base64 : 4 caractères pour 3 octets.",
        "SecretBox ajoute 24 octets de **nonce** (l'équivalent de l'IV) "
        "et 16 de sceau : 40 octets en tout, sans base64.",
        "Chaque ligne affiche le calcul, puis la vraie taille : les deux "
        "doivent être égales.",
    ),
    dims=_cas(TAILLES),
    derive=lambda p: {"tailles": repr(list(TAILLES[p["cas"]]))},
    tpl="""import math

from cryptography.fernet import Fernet
from nacl.secret import SecretBox
from nacl.utils import random


def taille_fernet(n):
    # en-tête, contenu par blocs de 16, sceau ; le tout en base64
    return 4 * math.ceil((@entete@ + 16 * (n // 16 + 1) + @sceau@) / 3)


def taille_secretbox(n):
    return n + @ajout@


fernet = Fernet(Fernet.generate_key())
boite = SecretBox(random(SecretBox.KEY_SIZE))
for n in @tailles@:
    donnees = b"x" * n
    print(n, "octets : Fernet", taille_fernet(n), "/",
          len(fernet.encrypt(donnees)), end=", ")
    print("SecretBox", taille_secretbox(n), "/",
          len(boite.encrypt(donnees)))""",
    blanks={
        "entete": ("En-tête de Fernet (octets)", _nombres(25, 9, 1, 49)),
        "sceau": ("Sceau de Fernet (octets)", _nombres(32, 16, 0, 64)),
        "ajout": ("Ajout de SecretBox (octets)", _nombres(40, 24, 16, 56)),
    },
    ref={"entete": "a", "sceau": "a", "ajout": "a"},
    rows=_tailles_rows,
    level=3,
)


# --------------------------------------------------------------------------
# Un mot de passe comme clé
# --------------------------------------------------------------------------

# Le message protégé, le mot de passe, et celui qu'essaie un curieux.
COFFRES = (
    ("Code du coffre : 7302", "grain-moulin-jute-lundi",
     "grain-moulin-jute-mardi"),
    ("Stock de réserve : allée 9", "arabica-quai-brume-sept",
     "arabica-quai-brume-huit"),
    ("Livraison secrète jeudi", "torref-lilas-tasse-nord",
     "torref-lilas-tasse-sud"),
    ("Prix négocié : 14 €", "moka-sac-pluie-orange",
     "moka-sac-pluie-citron"),
)


def _deriver_rows(p, get):
    message, _mdp, _autre = COFFRES[p["cas"]]
    n = len(message.encode())
    paquet = get("paquet")()
    coupe = get("coupe")()
    taille = {"sel+jeton": 16 + _taille_fernet(n),
              "jeton": _taille_fernet(n),
              "jeton+sel": _taille_fernet(n) + 16,
              "sel+clair": 16 + n}[paquet]
    s_ouvre = paquet == "sel+jeton" and coupe == 16
    return ["taille du paquet : %d" % taille,
            "bon mot de passe : %s" % (message if s_ouvre else "refusé"),
            "mauvais mot de passe : refusé"]


DERIVER = Pattern(
    key="chif_deriver",
    name="Un mot de passe comme clé",
    brief="Protéger un message par un mot de passe : tirer un sel, en "
          "dériver une clé, ranger le sel devant le jeton, puis rouvrir le "
          "paquet.",
    why="Un mot de passe n'est pas une clé. Une fonction lente et un sel "
        "en font une.",
    lesson=(
        "PBKDF2 transforme un mot de passe et un **sel** en 32 octets ; "
        "600 000 tours le rendent lent pour l'attaquant.",
        "Le sel n'est pas secret, mais il faut le garder : sans lui, "
        "impossible de refaire la même clé. On le range **devant** le "
        "jeton.",
        "Pour rouvrir, on coupe le paquet à la taille du sel : le début "
        "est le sel, la suite est le jeton.",
    ),
    dims=_cas(COFFRES),
    derive=lambda p: dict(zip(("message", "mdp", "autre"), COFFRES[p["cas"]])),
    tpl="""import base64
import os

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

TAILLE_SEL = 16


def deriver(mdp, sel):
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sel,
                     iterations=600_000)
    return base64.urlsafe_b64encode(kdf.derive(mdp.encode()))


def proteger(donnees, mdp):
    sel = os.urandom(TAILLE_SEL)
    return @paquet@


def ouvrir(paquet, mdp):
    sel, jeton = paquet[:@coupe@], paquet[@coupe@:]
    try:
        return Fernet(deriver(mdp, sel)).decrypt(jeton).decode()
    except InvalidToken:
        return "refusé"


paquet = proteger("@message@".encode(), "@mdp@")
print("taille du paquet :", len(paquet))
print("bon mot de passe :", ouvrir(paquet, "@mdp@"))
print("mauvais mot de passe :", ouvrir(paquet, "@autre@"))""",
    blanks={
        "paquet": ("Le paquet rangé", _opts(
            ("a", "sel + Fernet(deriver(mdp, sel)).encrypt(donnees)",
             _vrai("sel+jeton")),
            ("b", "Fernet(deriver(mdp, sel)).encrypt(donnees)",
             _vrai("jeton")),
            ("c", "Fernet(deriver(mdp, sel)).encrypt(donnees) + sel",
             _vrai("jeton+sel")),
            ("d", "sel + donnees", _vrai("sel+clair")),
        )),
        "coupe": ("Où couper le paquet", _opts(
            ("a", "TAILLE_SEL", _vrai(16)),
            ("b", "8", _vrai(8)),
            ("c", "32", _vrai(32)),
            ("d", "44", _vrai(44)),
        )),
    },
    ref={"paquet": "a", "coupe": "a"},
    rows=_deriver_rows,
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

PREDIRE_ENCODER = predict_from(
    ENCODER,
    key="chif_predire_encoder",
    name="Prédire : du texte aux octets",
    why="Compter les octets d'un texte accentué, à la main.",
    level=2,
    output_format=("X caractères, X octets", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_HISTORIQUE = predict_from(
    HISTORIQUE,
    key="chif_predire_historique",
    name="Prédire : la clé restée dans l'historique",
    why="Retrouver, dans l'historique, la ligne que l'on croyait effacée.",
    level=2,
    output_format=("<numéro> <ligne>",),
    lesson=PREDIRE_LECON,
)

PREDIRE_RGPD = predict_from(
    RGPD,
    key="chif_predire_rgpd",
    name="Prédire : après un vol",
    why="La clé restée sur le disque change tout.",
    level=3,
    output_format=("<incident> : registre[, CNIL][, personnes]", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_TAILLES = predict_from(
    TAILLE,
    key="chif_predire_tailles",
    name="Prédire : Fernet ou SecretBox",
    why="Calculer, octet par octet, ce qu'ajoute chaque bibliothèque.",
    level=4,
    output_format=("X octets : Fernet X / X, SecretBox X / X", "…"),
    lesson=(
        "Fernet : 1 + 8 + 16 octets d'en-tête, puis le contenu arrondi au "
        "multiple de 16 **supérieur** (16 octets pile en donnent 32), "
        "puis 32 octets de sceau. Base64 : 4 caractères par groupe de 3 "
        "octets, le dernier groupe complété.",
        "SecretBox : le message, plus 40 octets.",
        "Les deux nombres de chaque paire sont égaux : le calcul et la "
        "vraie taille.",
    ),
)


# --------------------------------------------------------------------------
# Diagnostics
# --------------------------------------------------------------------------

LIVRES = ("commande", "livraison")


def _messages(p):
    return ["%s : %s" % (nom, MESSAGES[p["cas"]][nom]) for nom in LIVRES]


BUG_RETURN = debug_pattern(
    key="chif_bug_return",
    name="Bug : rouvrir les messages",
    but="déchiffrer chaque jeton avec la clé du secret et afficher le "
        "message",
    defaut="dechiffrer appelle decrypt mais ne renvoie rien : la fonction "
           "rend None",
    sujet="Ce script",
    dims=_cas((0, 1, 2, 3)),
    derive=lambda p: {"jetons": _jetons_dico(p, LIVRES)},
    tpl="""import os

from cryptography.fernet import Fernet

coffre = Fernet(os.environ["FERNET_KEY"])
jetons = {
@jetons@
}


def dechiffrer(jeton):
    coffre.decrypt(jeton).decode()


for nom, jeton in jetons.items():
    print(nom, ":", dechiffrer(jeton))""",
    attendu=_messages,
    obtenu=lambda p: ["%s : None" % nom for nom in LIVRES],
    diagnostics=(
        ("a", "`dechiffrer` calcule le message mais ne le renvoie pas : il "
              "manque `return`.",
         "Exact. Sans `return`, une fonction Python rend `None`. Le "
         "déchiffrement a bien eu lieu, mais son résultat est perdu."),
        ("b", "La clé du secret n'est pas la bonne.",
         "Non : avec une mauvaise clé, `decrypt` lèverait `InvalidToken` "
         "et le script s'arrêterait. Il va pourtant jusqu'au bout."),
        ("c", "Il faut `.encode()` et non `.decode()`.",
         "Non : `decrypt` rend des octets, et `.decode()` en fait du "
         "texte. C'est juste ; c'est la suite qui manque."),
        ("d", "Les jetons ont été abîmés pendant la copie.",
         "Non : un jeton abîmé lève `InvalidToken`. Ici, aucune erreur : "
         "tout s'ouvre, mais rien n'est renvoyé."),
    ),
    bonne="a",
    level=2,
)


BUG_CLE_NEUVE = debug_pattern(
    key="chif_bug_cle_neuve",
    name="Bug : le coffre qui ne s'ouvre plus",
    but="rouvrir les jetons chiffrés hier avec la clé de l'équipe",
    defaut="une clé neuve est fabriquée à chaque appel, au lieu de lire "
           "celle du secret",
    sujet="Ce script",
    dims=_cas((0, 1, 2, 3)),
    derive=lambda p: {"jetons": _jetons_dico(p, LIVRES)},
    tpl="""from cryptography.fernet import Fernet, InvalidToken

# Des jetons chiffrés hier avec la clé de l'équipe
jetons = {
@jetons@
}


def ouvrir(jeton):
    coffre = Fernet(Fernet.generate_key())
    try:
        return coffre.decrypt(jeton).decode()
    except InvalidToken:
        return "refusé"


for nom, jeton in jetons.items():
    print(nom, ":", ouvrir(jeton))""",
    attendu=_messages,
    obtenu=lambda p: ["%s : refusé" % nom for nom in LIVRES],
    diagnostics=(
        ("a", "`ouvrir` fabrique une clé neuve à chaque appel : ce n'est "
              "pas celle qui a chiffré les jetons.",
         "Exact. Une clé neuve n'ouvre rien d'ancien. Il faut relire la "
         "clé de l'équipe, rangée dans le secret : "
         "`os.environ.get(\"FERNET_KEY\")`."),
        ("b", "Les jetons ont expiré : Fernet refuse un jeton de la "
              "veille.",
         "Non : Fernet ne fixe aucune durée tant qu'on ne lui en donne "
         "pas (`ttl`). C'est la clé qui change."),
        ("c", "Il faut attraper `ValueError` et non `InvalidToken`.",
         "Non : c'est bien `InvalidToken` qui est levée, et attrapée. Le "
         "script dit « refusé », pas une erreur."),
        ("d", "Il faut chiffrer les jetons avant de les ouvrir.",
         "Non : ils sont déjà chiffrés. Les chiffrer encore ne ferait "
         "qu'ajouter une couche à ouvrir."),
    ),
    bonne="a",
    level=3,
)


# Le fichier des clients à mettre au coffre : des lignes inventées.
CLIENTS = (
    ("client;nom;ville", "C-101;Iris Vidal;Lorient", "C-102;Jules Roy;Brest"),
    ("client;nom;ville", "C-201;Lise Garnier;Albi", "C-202;Omar Faure;Rodez"),
    ("client;nom;ville", "C-301;Rose Adam;Tulle", "C-302;Yann Petit;Brive"),
    ("client;nom;ville", "C-401;Zoé Marin;Niort", "C-402;Hugo Bardin;Saintes"),
)


def _taille_csv(p):
    return len(("\n".join(CLIENTS[p["cas"]]) + "\n").encode())


BUG_ECRIRE = debug_pattern(
    key="chif_bug_ecrire",
    name="Bug : restaurer le fichier",
    but="chiffrer le fichier des clients, puis le restaurer à l'identique",
    defaut="dechiffrer_fichier écrit le jeton au lieu du clair : le "
           "fichier restauré est encore chiffré",
    sujet="Ce script",
    dims=_cas(CLIENTS),
    derive=lambda p: {"lignes": repr(list(CLIENTS[p["cas"]]))},
    tpl="""import os
from pathlib import Path

from cryptography.fernet import Fernet

coffre = Fernet(os.environ["FERNET_KEY"])
lignes = @lignes@
Path("clients.csv").write_text("\\n".join(lignes) + "\\n", encoding="utf-8")


def chiffrer_fichier(entree, sortie):
    clair = Path(entree).read_bytes()
    Path(sortie).write_bytes(coffre.encrypt(clair))


def dechiffrer_fichier(entree, sortie):
    jeton = Path(entree).read_bytes()
    clair = coffre.decrypt(jeton)
    Path(sortie).write_bytes(jeton)


chiffrer_fichier("clients.csv", "clients.csv.enc")
dechiffrer_fichier("clients.csv.enc", "restauration.csv")
original = Path("clients.csv").read_bytes()
restaure = Path("restauration.csv").read_bytes()
print("original :", len(original), "octets")
print("restauré :", len(restaure), "octets")
verdict = "IDENTIQUE" if restaure == original else "DIFFÉRENT"
print("comparaison :", verdict)""",
    attendu=lambda p: ["original : %d octets" % _taille_csv(p),
                       "restauré : %d octets" % _taille_csv(p),
                       "comparaison : IDENTIQUE"],
    obtenu=lambda p: ["original : %d octets" % _taille_csv(p),
                      "restauré : %d octets" % _taille_fernet(_taille_csv(p)),
                      "comparaison : DIFFÉRENT"],
    diagnostics=(
        ("a", "`dechiffrer_fichier` écrit `jeton` dans le fichier restauré, "
              "au lieu de `clair`.",
         "Exact. Le déchiffrement a lieu, mais on écrit le jeton d'origine : "
         "le fichier restauré a la taille d'un jeton Fernet, et il est "
         "toujours chiffré."),
        ("b", "Le fichier est chiffré deux fois.",
         "Non : `encrypt` n'est appelé qu'une fois. Le fichier restauré a "
         "exactement la taille du jeton, pas celle d'un jeton de jeton."),
        ("c", "`read_bytes` abîme le jeton : il faut `read_text`.",
         "Non : un jeton se lit en octets, et `decrypt` l'accepte tel "
         "quel, sans erreur."),
        ("d", "Fernet ajoute des octets au message : c'est normal.",
         "Fernet ajoute bien des octets au jeton, mais `decrypt` les "
         "retire tous. Le fichier restauré devrait être identique."),
    ),
    bonne="a",
    level=2,
)


def _coffre_rows(p, s_ouvre):
    message, _mdp, _autre = COFFRES[p["cas"]]
    n = len(message.encode())
    return ["taille du paquet : %d" % (16 + _taille_fernet(n)),
            "bon mot de passe : %s" % (message if s_ouvre else "refusé"),
            "mauvais mot de passe : refusé"]


BUG_SEL = debug_pattern(
    key="chif_bug_sel",
    name="Bug : rouvrir le coffre",
    but="rouvrir avec le bon mot de passe un message protégé par PBKDF2 et "
        "un sel",
    defaut="ouvrir tire un sel neuf au lieu de relire celui du paquet",
    sujet="Ce script",
    dims=_cas(COFFRES),
    derive=lambda p: dict(zip(("message", "mdp", "autre"), COFFRES[p["cas"]])),
    tpl="""import base64
import os

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

TAILLE_SEL = 16


def deriver(mdp, sel):
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sel,
                     iterations=600_000)
    return base64.urlsafe_b64encode(kdf.derive(mdp.encode()))


def proteger(donnees, mdp):
    sel = os.urandom(TAILLE_SEL)
    return sel + Fernet(deriver(mdp, sel)).encrypt(donnees)


def ouvrir(paquet, mdp):
    sel = os.urandom(TAILLE_SEL)
    jeton = paquet[TAILLE_SEL:]
    try:
        return Fernet(deriver(mdp, sel)).decrypt(jeton).decode()
    except InvalidToken:
        return "refusé"


paquet = proteger("@message@".encode(), "@mdp@")
print("taille du paquet :", len(paquet))
print("bon mot de passe :", ouvrir(paquet, "@mdp@"))
print("mauvais mot de passe :", ouvrir(paquet, "@autre@"))""",
    attendu=lambda p: _coffre_rows(p, True),
    obtenu=lambda p: _coffre_rows(p, False),
    diagnostics=(
        ("a", "`ouvrir` tire un sel neuf au lieu de relire celui qui est "
              "rangé au début du paquet.",
         "Exact. Avec un autre sel, PBKDF2 rend une autre clé, même avec "
         "le bon mot de passe. Le sel se relit : `paquet[:TAILLE_SEL]`."),
        ("b", "600 000 tours, c'est trop : la clé change en route.",
         "Non : PBKDF2 rend toujours la même clé pour le même mot de "
         "passe et le même sel. Le nombre de tours ne fait que ralentir."),
        ("c", "Le jeton est mal découpé : il faut `paquet[:TAILLE_SEL]`.",
         "Non : le jeton est bien la suite du paquet, après le sel. C'est "
         "le sel qui n'est pas relu."),
        ("d", "Le sel doit rester secret : il ne faut pas le ranger dans "
              "le paquet.",
         "Non : le sel n'est pas secret. Il faut le garder, justement, "
         "pour refaire la même clé à l'ouverture."),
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
    ("Un fichier est chiffré avec Fernet. Qui peut le déchiffrer ?",
     ("Quiconque possède la clé qui l'a chiffré",
      "Seulement la personne qui l'a chiffré",
      "Quiconque connaît la date du chiffrement",
      "Personne : un chiffrement ne se défait pas"),
     0, 1,
     "Fernet est symétrique : la même clé ferme et ouvre. Toute la "
     "sécurité repose donc sur elle, et sur ceux qui l'ont."),

    ("Le même message, chiffré deux fois avec la même clé, donne deux "
     "jetons différents. À quoi cela sert-il ?",
     ("Un espion ne peut pas voir que l'on envoie deux fois la même chose",
      "À rendre la clé plus longue à chaque message",
      "À empêcher de déchiffrer le premier jeton",
      "À cacher la date du chiffrement"),
     0, 2,
     "L'IV, tiré au hasard à chaque chiffrement, change tout le jeton. Sans "
     "lui, deux jetons identiques trahiraient deux messages identiques."),

    ("Une clé a été publiée sur GitHub, puis retirée du code. Que faire en "
     "premier ?",
     ("Fabriquer une nouvelle clé et rechiffrer les fichiers",
      "Supprimer le dépôt, puis le recréer",
      "Rendre le dépôt privé",
      "Réécrire l'historique git pour effacer la ligne"),
     0, 3,
     "D'autres ont pu copier la clé : elle est connue, et le restera. On la "
     "remplace d'abord. Nettoyer l'historique vient ensuite, et ne suffit "
     "jamais."),

    ("Un disque de sauvegarde chiffré est volé, mais la clé était notée "
     "dans un fichier du même disque. Que dit le RGPD ?",
     ("C'est comme un vol de données en clair : on prévient la CNIL, et "
      "les personnes si le risque est élevé",
      "Rien à faire : les données étaient chiffrées",
      "Il suffit de changer la clé",
      "On note l'incident, sans prévenir personne"),
     0, 4,
     "Des données chiffrées ne sont incompréhensibles que si la clé est "
     "restée à l'abri. Avec la clé sur le disque, le voleur lit tout."),
)


def _question(rang, question, choices, answer, level, explanation):
    choices, answer = _tourner(choices, answer, rang)
    return qcm_pattern("chif_q%02d" % rang, rang, question, choices, answer,
                       level, explanation)


QCM = tuple(_question(number + 1, *entree)
            for number, entree in enumerate(QUESTIONS))


PATTERNS = (
    ENCODER, JETON, OUVRIR, HISTORIQUE, CLE_CODE, RGPD, TAILLE, DERIVER,
    PREDIRE_ENCODER, PREDIRE_HISTORIQUE, PREDIRE_RGPD, PREDIRE_TAILLES,
    BUG_RETURN, BUG_ECRIRE, BUG_CLE_NEUVE, BUG_SEL) + QCM

MODULE = Module(
    key="secu_chiffrement",
    title="Séance 4 : Chiffrement",
    level=3,
    summary="Chiffrer un fichier et protéger sa clé, avec Python : Fernet, "
            "ce qu'un jeton laisse voir, la clé restée dans l'historique, "
            "la clé hors du code, SecretBox, un mot de passe comme clé, et "
            "ce que change le chiffrement après un vol (RGPD).",
    keys=tuple(p.key for p in PATTERNS),
)
