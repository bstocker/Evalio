"""Module « Séance 1 : Hash », du chapitre Programmation sécurisée.

La première séance du cours de sécurité avec Python : ce que vaut un mot
de passe haché, les règles de complexité et leurs limites, la base des
fuites interrogée sans se révéler, l'intégrité d'un fichier, la
signature RSA et le stockage d'un mot de passe avec un sel et un
hachage lent.

Les exercices sont de courts scripts Python, comme les programmes C du
chapitre « Langage C » :

- des **scripts à compléter**, dont la sortie est recalculée ici par les
  fonctions de chaque option (`hashlib` compris) ;
- des **prédictions**, sur les scripts dont la sortie se calcule à la
  main : règles de mot de passe, réponse de la base des fuites, RSA avec
  de petits nombres ;
- des **diagnostics** et des **questions de cours**.

Le décor est inventé (la Torréfaction Orvane), comme les comptes, les
mots de passe et les fichiers : on ne reprend ni les données ni les
solutions de l'atelier. Aucun mot de passe ne contient « @ », que le
moteur réserve à ses trous.
"""

import hashlib

from ..engine import Module, Pattern, _opts, debug_pattern, predict_from, \
    qcm_pattern
from .qcm_docker import _tourner


def _sha256(texte):
    return hashlib.sha256(texte.encode()).hexdigest()


def _sha1(texte):
    return hashlib.sha1(texte.encode()).hexdigest()


def _cas(donnees):
    """Un tirage par jeu de données : la cible d'un élève reste la même."""
    return (("cas", 0, len(donnees) - 1),)


def _dico(lignes, retrait=4):
    """Les lignes d'un dictionnaire Python, une entrée par ligne."""
    marge = " " * retrait
    return "\n".join('%s"%s": "%s",' % (marge, cle, valeur)
                     for cle, valeur in lignes)


# --------------------------------------------------------------------------
# L'empreinte d'un mot
# --------------------------------------------------------------------------

# Chaque mot donne trois essais : lui, sa majuscule, et une espace en trop.
MOTS = ("arabica", "robusta", "moka", "expresso")


def _variantes(p):
    mot = MOTS[p["cas"]]
    return [mot, mot.capitalize(), mot + " "]


def _algo(nom):
    return lambda octets: hashlib.new(nom, octets).hexdigest()


def _empreinte_rows(p, get):
    algo, texte = get("algo"), get("texte")
    out = []
    for mot in _variantes(p):
        empreinte = algo(texte(mot).encode())
        out.append("%r %d %s" % (mot, len(empreinte), empreinte[:16]))
    return out


EMPREINTE = Pattern(
    key="hash_empreinte",
    name="L'empreinte SHA-256 d'un mot",
    brief="Afficher l'empreinte SHA-256 de trois mots presque identiques : "
          "sa longueur et ses 16 premiers caractères.",
    why="Un hash ne se déchiffre pas : il se recalcule et se compare.",
    lesson=(
        "`hashlib.sha256(octets).hexdigest()` rend l'empreinte en "
        "hexadécimal : **64 caractères**, quelle que soit la longueur du "
        "texte. MD5 en donne 32, SHA-1 40, SHA-512 128.",
        "Le même texte donne toujours la même empreinte. Une majuscule ou "
        "une espace en trop la change **entièrement**.",
        "`repr(mot)` affiche le mot entre apostrophes : l'espace finale "
        "devient visible.",
    ),
    dims=_cas(MOTS),
    derive=lambda p: {"mots": repr(_variantes(p))},
    tpl="""import hashlib

mots = @mots@
for mot in mots:
    empreinte = hashlib.@algo@(@texte@.encode()).hexdigest()
    print(repr(mot), len(empreinte), empreinte[:16])""",
    blanks={
        "algo": ("Fonction de hachage", _opts(
            ("a", "sha256", _algo("sha256")),
            ("b", "md5", _algo("md5")),
            ("c", "sha1", _algo("sha1")),
            ("d", "sha512", _algo("sha512")),
        )),
        "texte": ("Texte haché", _opts(
            ("a", "mot", lambda mot: mot),
            ("b", "mot.strip()", lambda mot: mot.strip()),
            ("c", "mot.lower()", lambda mot: mot.lower()),
            ("d", "mot.upper()", lambda mot: mot.upper()),
        )),
    },
    ref={"algo": "a", "texte": "a"},
    rows=_empreinte_rows,
    level=1,
)


# --------------------------------------------------------------------------
# La règle de complexité
# --------------------------------------------------------------------------

# Chaque jeu tend un piège à chaque option fausse : un mot de 8
# caractères pile, un caractère spécial que l'on oublie (« _ » ou « - »),
# un mot sans caractère spécial mais avec des chiffres, un mot trop court.
ESSAIS_COMPLEXES = (
    ("Kenya_2024", "Moka!789", "Robusta2025", "cafe123!", "Lot#42"),
    ("Grain-Vert9", "Tasse?12", "Arabica1990", "MOULIN77!", "Bio$1"),
    ("Filtre_8bar", "Brun%202", "Expresso42", "torref2024#", "Mk!2a"),
    ("Sumatra-21", "Cafe&Th1", "Colombie2023", "PERCO99?", "Ab1!"),
)


def _complexe(mdp, get):
    if get("longueur")(mdp):
        return False
    special = get("special")
    return (any(c.isupper() for c in mdp) and any(c.islower() for c in mdp)
            and any(c.isdigit() for c in mdp)
            and any(special(c) for c in mdp))


def _complexite_rows(p, get):
    return ["%s → %s" % (mdp, "accepté" if _complexe(mdp, get) else "refusé")
            for mdp in ESSAIS_COMPLEXES[p["cas"]]]


COMPLEXITE = Pattern(
    key="hash_complexite",
    name="La règle de complexité",
    brief="Accepter un mot de passe de 8 caractères au moins, avec une "
          "majuscule, une minuscule, un chiffre et un caractère spécial.",
    why="La règle que l'on trouve encore partout. Encore faut-il l'écrire "
        "juste.",
    lesson=(
        "`any(c.isupper() for c in mdp)` vaut `True` dès qu'**un** "
        "caractère est une majuscule.",
        "Un caractère spécial n'est ni une lettre ni un chiffre : "
        "`not c.isalnum()`. Une liste écrite à la main oublie souvent "
        "`_` et `-`.",
        "La fonction renvoie `False` dès qu'une condition manque : la "
        "longueur est testée en premier.",
    ),
    dims=_cas(ESSAIS_COMPLEXES),
    derive=lambda p: {"essais": repr(list(ESSAIS_COMPLEXES[p["cas"]]))},
    tpl="""def est_complexe(mdp):
    if @longueur@:
        return False
    majuscule = any(c.isupper() for c in mdp)
    minuscule = any(c.islower() for c in mdp)
    chiffre = any(c.isdigit() for c in mdp)
    special = any(@special@ for c in mdp)
    return majuscule and minuscule and chiffre and special


for mdp in @essais@:
    print(mdp, "→", "accepté" if est_complexe(mdp) else "refusé")""",
    blanks={
        "longueur": ("Mot de passe trop court", _opts(
            ("a", "len(mdp) < 8", lambda m: len(m) < 8),
            ("b", "len(mdp) <= 8", lambda m: len(m) <= 8),
            ("c", "len(mdp) > 8", lambda m: len(m) > 8),
            ("d", "len(mdp) < 12", lambda m: len(m) < 12),
        )),
        "special": ("Caractère spécial", _opts(
            ("a", "not c.isalnum()", lambda c: not c.isalnum()),
            ("b", 'c in "!?#$%&*"', lambda c: c in "!?#$%&*"),
            ("c", "c.isalnum()", lambda c: c.isalnum()),
            ("d", "not c.isalpha()", lambda c: not c.isalpha()),
        )),
    },
    ref={"longueur": "a", "special": "a"},
    rows=_complexite_rows,
    level=2,
)


# --------------------------------------------------------------------------
# La règle moderne
# --------------------------------------------------------------------------

# Les mots de passe déjà vus dans des fuites, version Orvane. Tous ne
# sont pas courts : « motdepasse12345 » a 15 caractères.
COURANTS = ("motdepasse12345", "Password2024!", "azertyuiop123456",
            "Soleil2025!", "orvane2024")

# Un essai de 15 caractères pile, un de 12 à 14, un court et absent de
# la liste, un long mais connu, une phrase longue.
ESSAIS_MODERNES = (
    ("cafe filtre bio", "Password2024!", "torrefaction", "motdepasse12345",
     "le grain vert du matin"),
    ("tasse de moka 7", "Soleil2025!", "Moulin-77-Bio", "azertyuiop123456",
     "trois cafes sans sucre"),
    ("expresso serre!", "orvane2024", "MokaDuSoir12", "motdepasse12345",
     "un sac de robusta froid"),
    ("cafe au lait 99", "Password2024!", "grain-de-cafe", "azertyuiop123456",
     "la cafetiere siffle fort"),
)


def _moderne_rows(p, get):
    longueur, lien, liste = get("longueur"), get("lien"), get("liste")
    out = []
    for mdp in ESSAIS_MODERNES[p["cas"]]:
        ok = lien(longueur(mdp), liste(mdp in COURANTS))
        out.append("%s %d → %s" % (mdp, len(mdp),
                                   "accepté" if ok else "refusé"))
    return out


MODERNE = Pattern(
    key="hash_regle_moderne",
    name="La règle moderne",
    brief="Accepter un mot de passe de 15 caractères au moins, absent de la "
          "liste des mots de passe déjà compromis. Aucune autre condition.",
    why="Complexe ne veut pas dire sûr : un mot de passe connu ne protège "
        "plus rien.",
    lesson=(
        "Le NIST demande aujourd'hui **15 caractères** quand le mot de "
        "passe est le seul facteur, sans types de caractères imposés.",
        "Il demande aussi de refuser les mots de passe déjà **compromis** : "
        "`mdp not in courants`.",
        "Les deux conditions doivent être vraies ensemble : `and`, pas "
        "`or`.",
    ),
    dims=_cas(ESSAIS_MODERNES),
    derive=lambda p: {"courants": repr(list(COURANTS)),
                      "essais": repr(list(ESSAIS_MODERNES[p["cas"]]))},
    tpl="""courants = @courants@


def regle_moderne(mdp):
    return @longueur@ @lien@ mdp @liste@ courants


for mdp in @essais@:
    verdict = "accepté" if regle_moderne(mdp) else "refusé"
    print(mdp, len(mdp), "→", verdict)""",
    blanks={
        "longueur": ("Longueur", _opts(
            ("a", "len(mdp) >= 15", lambda m: len(m) >= 15),
            ("b", "len(mdp) > 15", lambda m: len(m) > 15),
            ("c", "len(mdp) >= 12", lambda m: len(m) >= 12),
            ("d", "len(mdp) >= 8", lambda m: len(m) >= 8),
        )),
        "lien": ("Opérateur", _opts(
            ("a", "and", lambda x, y: x and y),
            ("b", "or", lambda x, y: x or y),
        )),
        "liste": ("Test de la liste", _opts(
            ("a", "not in", lambda dedans: not dedans),
            ("b", "in", lambda dedans: dedans),
        )),
    },
    ref={"longueur": "a", "lien": "a", "liste": "a"},
    rows=_moderne_rows,
    level=3,
)


# --------------------------------------------------------------------------
# L'attaque par dictionnaire
# --------------------------------------------------------------------------

# Chaque jeu : les comptes volés avec leur mot de passe (que l'élève ne
# voit pas, seulement son empreinte), et le dictionnaire de l'attaquant.
# Deux comptes partagent un mot de passe, deux résistent.
VOLES = (
    ((("ORV-01", "moka2024"), ("ORV-02", "Br3sil!Torref#88"),
      ("ORV-03", "soleil"), ("ORV-04", "moka2024"),
      ("ORV-05", "une tasse froide au bord du quai")),
     ("cafe", "moka2024", "soleil", "azerty", "orvane1")),
    ((("ORV-11", "arabica1"), ("ORV-12", "123456789"),
      ("ORV-13", "Kq7-mouture-lente"), ("ORV-14", "123456789"),
      ("ORV-15", "le moulin chante a l'aube")),
     ("motdepasse", "123456789", "arabica1", "expresso", "bonjour")),
    ((("ORV-21", "Tilleul-9-grain-sec"), ("ORV-22", "torref2025"),
      ("ORV-23", "torref2025"), ("ORV-24", "chocolat"),
      ("ORV-25", "sept sacs de grain vert")),
     ("chocolat", "cafe2025", "torref2025", "soleil", "password")),
    ((("ORV-31", "liberte"), ("ORV-32", "Nm4-percolateur-bleu"),
      ("ORV-33", "qwerty123"), ("ORV-34", "qwerty123"),
      ("ORV-35", "la brume sur les sacs de jute")),
     ("liberte", "admin", "qwerty123", "robusta", "cafe")),
)


def _empreintes(p):
    comptes, _mots = VOLES[p["cas"]]
    return [(compte, _sha256(mdp)) for compte, mdp in comptes]


def _dictionnaire_rows(p, get):
    test = get("test")
    out = []
    for compte, empreinte in _empreintes(p):
        trouve = "(pas trouvé)"
        for mot in VOLES[p["cas"]][1]:
            if test(mot, empreinte):
                trouve = mot
        out.append("%s %s" % (compte, trouve))
    return out


DICTIONNAIRE = Pattern(
    key="hash_dictionnaire",
    name="L'attaque par dictionnaire",
    brief="Retrouver les mots de passe des comptes volés en hachant chaque "
          "mot d'un dictionnaire.",
    why="On ne déchiffre rien : on hache des mots courants et on compare.",
    lesson=(
        "SHA-256 ne se défait pas. Mais il est **déterministe** : le même "
        "mot donne la même empreinte, chez vous comme chez l'attaquant.",
        "L'attaquant hache donc chaque mot de son dictionnaire, et "
        "compare le résultat aux empreintes volées.",
        "Un mot de passe long et original n'est dans aucun dictionnaire : "
        "il résiste.",
    ),
    dims=_cas(VOLES),
    derive=lambda p: {"voles": _dico(_empreintes(p)),
                      "dictionnaire": repr(list(VOLES[p["cas"]][1]))},
    tpl="""import hashlib


def sha256(texte):
    return hashlib.sha256(texte.encode()).hexdigest()


voles = {
@voles@
}
dictionnaire = @dictionnaire@

for compte, empreinte in voles.items():
    trouve = "(pas trouvé)"
    for mot in dictionnaire:
        if @test@:
            trouve = mot
    print(compte, trouve)""",
    blanks={
        "test": ("Condition du if", _opts(
            ("a", "sha256(mot) == empreinte",
             lambda mot, e: _sha256(mot) == e),
            ("b", "mot == empreinte", lambda mot, e: mot == e),
            ("c", "sha256(mot) != empreinte",
             lambda mot, e: _sha256(mot) != e),
            ("d", "sha256(empreinte) == mot",
             lambda mot, e: _sha256(e) == mot),
        )),
    },
    ref={"test": "a"},
    rows=_dictionnaire_rows,
    level=2,
)


# --------------------------------------------------------------------------
# La réponse de la base des fuites
# --------------------------------------------------------------------------

def _suffixe(mot):
    return _sha1(mot).upper()[5:]


def _voisin(suffixe):
    """Un suffixe qui partage les 5 premiers caractères, mais pas la fin."""
    rang = 20
    autre = "0" if suffixe[rang] != "0" else "1"
    return suffixe[:rang] + autre + suffixe[rang + 1:]


# Chaque jeu : les lignes de la réponse (mot qui donne le suffixe, nombre
# de fuites), puis les suffixes cherchés : un présent, un voisin absent
# d'une ligne, et celui de la dernière ligne.
REPONSES = (
    (("orvane-a", 1204), ("orvane-b", 38), ("orvane-c", 7),
     ("orvane-d", 512)),
    (("moulin-a", 66), ("moulin-b", 9031), ("moulin-c", 3),
     ("moulin-d", 145)),
    (("grain-a", 2), ("grain-b", 870), ("grain-c", 41),
     ("grain-d", 17)),
    (("tasse-a", 305), ("tasse-b", 12), ("tasse-c", 6620),
     ("tasse-d", 88)),
)


def _lignes(p):
    return [(_suffixe(mot), nombre) for mot, nombre in REPONSES[p["cas"]]]


def _cherches(p):
    lignes = _lignes(p)
    return [lignes[1][0], _voisin(lignes[2][0]), lignes[3][0]]


def _fuites_rows(p, get):
    test, valeur = get("test"), get("valeur")
    texte = "".join("%s:%d\n" % ligne for ligne in _lignes(p))
    out = []
    for suffixe in _cherches(p):
        compte = 0
        for fin, nombre in _lignes(p):
            if test(fin, suffixe, texte):
                compte = valeur(str(nombre))
                break
        out.append("%s %d" % (suffixe, compte))
    return out


FUITES = Pattern(
    key="hash_fuites",
    name="La réponse de la base des fuites",
    brief="Lire la réponse de la base des fuites et dire, pour chaque "
          "suffixe, combien de fois il y apparaît.",
    why="Le serveur renvoie toutes les fins de hash possibles. À vous de "
        "chercher la vôtre.",
    lesson=(
        "On envoie les **5 premiers** caractères du SHA-1, et eux seuls. "
        "Le serveur répond par toutes les fins de hash qui commencent "
        "ainsi : une par ligne, au format `SUFFIXE:NOMBRE`.",
        "On cherche **sa** fin, en entier : deux suffixes peuvent "
        "commencer pareil.",
        "`ligne.split(\":\")` rend deux textes. `int(nombre)` en fait un "
        "nombre.",
    ),
    dims=_cas(REPONSES),
    derive=lambda p: {
        "reponse": "\n".join("%s:%d" % ligne for ligne in _lignes(p)),
        "cherches": "\n".join('    "%s",' % s for s in _cherches(p)),
    },
    tpl="""reponse = \"\"\"\\
@reponse@
\"\"\"


def compter(suffixe, reponse):
    for ligne in reponse.splitlines():
        fin, nombre = ligne.split(":")
        if @test@:
            return @valeur@
    return 0


cherches = [
@cherches@
]
for suffixe in cherches:
    print(suffixe, compter(suffixe, reponse))""",
    blanks={
        "test": ("Condition du if", _opts(
            ("a", "fin == suffixe", lambda fin, s, _t: fin == s),
            ("b", "fin != suffixe", lambda fin, s, _t: fin != s),
            ("c", "fin.startswith(suffixe[:5])",
             lambda fin, s, _t: fin.startswith(s[:5])),
            ("d", "suffixe in reponse", lambda _fin, s, t: s in t),
        )),
        "valeur": ("Valeur renvoyée", _opts(
            ("a", "int(nombre)", lambda n: int(n)),
            ("b", "len(nombre)", lambda n: len(n)),
            ("c", "1", lambda _n: 1),
            ("d", "int(nombre[0])", lambda n: int(n[0])),
        )),
    },
    ref={"test": "a", "valeur": "a"},
    rows=_fuites_rows,
    level=2,
)


# --------------------------------------------------------------------------
# Le sel
# --------------------------------------------------------------------------

# Chaque jeu : quatre comptes, dont deux au même mot de passe. Le sel est
# écrit en dur pour que la sortie ne change pas d'une exécution à l'autre.
SALES = (
    (("ORV-41", "moka2024"), ("ORV-42", "Kenya!88"), ("ORV-43", "moka2024"),
     ("ORV-44", "grain vert")),
    (("ORV-51", "Robusta7"), ("ORV-52", "soleil"), ("ORV-53", "bonjour"),
     ("ORV-54", "soleil")),
    (("ORV-61", "cafe2025"), ("ORV-62", "cafe2025"), ("ORV-63", "Tasse-12"),
     ("ORV-64", "liberte")),
    (("ORV-71", "Filtre_9"), ("ORV-72", "azerty"), ("ORV-73", "Moulin42"),
     ("ORV-74", "azerty")),
)


def _comptes_sales(p):
    return [(compte, _sha256("sel " + compte)[:12], mdp)
            for compte, mdp in SALES[p["cas"]]]


def _sel_rows(p, get):
    contenu = get("contenu")
    vus, out = {}, []
    for compte, sel, mdp in _comptes_sales(p):
        empreinte = hashlib.sha256(contenu(sel, mdp)).hexdigest()
        pareil = vus.setdefault(empreinte, compte)
        out.append("%s %s %s" % (compte, empreinte[:16],
                                 "unique" if pareil == compte
                                 else "même empreinte que " + pareil))
    return out


SEL = Pattern(
    key="hash_sel",
    name="Un sel par compte",
    brief="Hacher le mot de passe de chaque compte avec son propre sel, puis "
          "vérifier qu'aucune empreinte ne se répète.",
    why="Sans sel, deux comptes au même mot de passe se trahissent l'un "
        "l'autre.",
    lesson=(
        "Le **sel** est une valeur tirée au hasard pour chaque compte, "
        "ajoutée au mot de passe avant le hachage.",
        "Il n'est pas secret : on le range à côté de l'empreinte, pour "
        "refaire le calcul à la connexion.",
        "Deux comptes au même mot de passe ont alors des empreintes "
        "différentes, et l'attaquant doit refaire son dictionnaire pour "
        "chacun.",
    ),
    dims=_cas(SALES),
    derive=lambda p: {"comptes": "\n".join(
        '    ("%s", "%s", "%s"),' % c for c in _comptes_sales(p))},
    tpl="""import hashlib

# (compte, sel tiré au hasard à la création du compte, mot de passe)
comptes = [
@comptes@
]


def stocker(sel, mdp):
    return hashlib.sha256(@contenu@).hexdigest()


vus = {}
for compte, sel, mdp in comptes:
    empreinte = stocker(sel, mdp)
    pareil = vus.setdefault(empreinte, compte)
    if pareil == compte:
        print(compte, empreinte[:16], "unique")
    else:
        print(compte, empreinte[:16], "même empreinte que " + pareil)""",
    blanks={
        "contenu": ("Ce que l'on hache", _opts(
            ("a", "(sel + mdp).encode()",
             lambda sel, mdp: (sel + mdp).encode()),
            ("b", "mdp.encode()", lambda sel, mdp: mdp.encode()),
            ("c", "sel.encode()", lambda sel, mdp: sel.encode()),
            ("d", "(mdp + mdp).encode()",
             lambda sel, mdp: (mdp + mdp).encode()),
        )),
    },
    ref={"contenu": "a"},
    rows=_sel_rows,
    level=3,
)


# --------------------------------------------------------------------------
# RSA avec de petits nombres
# --------------------------------------------------------------------------

# p, q, e, h. Chaque e est premier avec toutes les valeurs que proposent
# les menus pour phi : aucune option ne fait échouer pow(e, -1, phi).
RSA = (
    (7, 11, 13, 13),
    (5, 23, 7, 10),
    (11, 17, 7, 13),
    (5, 19, 7, 13),
)


def _rsa(p):
    a, b, e, h = RSA[p["cas"]]
    return {"p": a, "q": b, "e": e, "h": h}


def _rsa_rows(p, get):
    a, b, e, h = RSA[p["cas"]]
    n = a * b
    phi = get("phi")(a, b)
    d = pow(e, -1, phi)
    cles = {"d": d, "e": e}
    signature = pow(h, get("signe")(cles), n)
    out = ["n = %d phi = %d d = %d" % (n, phi, d),
           "signature = %d" % signature]
    for essai in (h, h + 1):
        ok = pow(signature, get("verifie")(cles), n) == essai
        out.append("hash %d : %s" % (essai, "valide" if ok else "refusée"))
    return out


def _exposant(nom):
    return lambda cles: cles[nom]


RSA_PETIT = Pattern(
    key="hash_rsa",
    name="Signer avec RSA, à la main",
    brief="Calculer la clé privée, signer un hash, puis vérifier la "
          "signature sur le bon hash et sur un hash modifié.",
    why="La clé privée signe, la clé publique vérifie. Tout le reste en "
        "découle.",
    lesson=(
        "n = p × q est public. φ(n) = (p − 1) × (q − 1) reste secret.",
        "L'exposant privé d vérifie (e × d) mod φ(n) = 1 : Python le "
        "calcule avec `pow(e, -1, phi)`.",
        "Signer : h^d mod n, avec la clé **privée**. Vérifier : "
        "signature^e mod n doit redonner h, avec la clé **publique**.",
    ),
    dims=_cas(RSA),
    derive=_rsa,
    tpl="""p, q = @p@, @q@
n = p * q
phi = @phi@
e = @e@
d = pow(e, -1, phi)
print("n =", n, "phi =", phi, "d =", d)

h = @h@
signature = pow(h, @signe@, n)
print("signature =", signature)
for essai in (h, h + 1):
    ok = pow(signature, @verifie@, n) == essai
    print("hash", essai, ":", "valide" if ok else "refusée")""",
    blanks={
        "phi": ("Valeur de phi", _opts(
            ("a", "(p - 1) * (q - 1)", lambda a, b: (a - 1) * (b - 1)),
            ("b", "p * q", lambda a, b: a * b),
            ("c", "(p - 1) * q", lambda a, b: (a - 1) * b),
            ("d", "(p + 1) * (q + 1)", lambda a, b: (a + 1) * (b + 1)),
        )),
        "signe": ("Exposant pour signer", _opts(
            ("a", "d", _exposant("d")),
            ("b", "e", _exposant("e")),
        )),
        "verifie": ("Exposant pour vérifier", _opts(
            ("a", "e", _exposant("e")),
            ("b", "d", _exposant("d")),
        )),
    },
    ref={"phi": "a", "signe": "a", "verifie": "a"},
    rows=_rsa_rows,
    level=3,
)


# --------------------------------------------------------------------------
# Stocker un mot de passe
# --------------------------------------------------------------------------

# Le mot de passe à stocker, et celui qu'un attaquant essaie à la place.
STOCKES = (
    ("grain de moka vert", "grain de moka vers"),
    ("torrefaction lente", "torrefaction lento"),
    ("sept tasses au bar", "sept tasses au bal"),
    ("le moulin de jade", "le moulin de jace"),
)

# Le sel fixe proposé en piège : 16 octets, comme le vrai.
SEL_FIXE = 'b"orvane-sel-fixe!"'


def _stocker_rows(p, get):
    mdp, _autre = STOCKES[p["cas"]]
    # La longueur du sel, en octets, et s'il change d'un appel à l'autre.
    # scrypt rend 64 octets, soit 128 caractères hexadécimaux.
    octets, hasard = get("sel")(mdp)
    compare = get("comparaison")
    return ["longueur : %d" % (2 * octets + 1 + 128),
            "même résultat deux fois : %s" % (not hasard),
            "bon mot de passe : %s" % compare(True),
            "mauvais mot de passe : %s" % compare(False)]


STOCKER = Pattern(
    key="hash_stocker",
    name="Stocker un mot de passe",
    brief="Ranger un mot de passe sous la forme « sel$hash », avec un sel "
          "tiré au hasard et scrypt, puis vérifier un essai.",
    why="SHA-256 pour un fichier, un hachage lent et salé pour un mot de "
        "passe.",
    lesson=(
        "`os.urandom(16)` tire 16 octets au hasard, soit 32 caractères en "
        "hexadécimal. Deux appels ne donnent jamais le même sel.",
        "`hashlib.scrypt` est **lent** exprès : chaque essai de "
        "l'attaquant lui coûte autant qu'à vous.",
        "`hmac.compare_digest` compare deux empreintes en un temps "
        "constant. `bytes.fromhex` refait les octets du sel rangé.",
    ),
    dims=_cas(STOCKES),
    derive=lambda p: {"mdp": STOCKES[p["cas"]][0],
                      "autre": STOCKES[p["cas"]][1]},
    tpl="""import hashlib
import hmac
import os


def scrypt(mdp, sel):
    return hashlib.scrypt(mdp.encode(), salt=sel, n=2**14, r=8, p=1)


def hacher(mdp):
    sel = @sel@
    return sel.hex() + "$" + scrypt(mdp, sel).hex()


def verifier(mdp, stocke):
    sel_hex, h_hex = stocke.split("$")
    h = scrypt(mdp, bytes.fromhex(sel_hex))
    return @comparaison@


a = hacher("@mdp@")
b = hacher("@mdp@")
print("longueur :", len(a))
print("même résultat deux fois :", a == b)
print("bon mot de passe :", verifier("@mdp@", a))
print("mauvais mot de passe :", verifier("@autre@", a))""",
    blanks={
        "sel": ("Le sel", _opts(
            ("a", "os.urandom(16)", lambda mdp: (16, True)),
            ("b", SEL_FIXE, lambda mdp: (16, False)),
            ("c", "os.urandom(8)", lambda mdp: (8, True)),
            ("d", "mdp.encode()", lambda mdp: (len(mdp.encode()), False)),
        )),
        "comparaison": ("La comparaison", _opts(
            ("a", "hmac.compare_digest(h.hex(), h_hex)", lambda bon: bon),
            ("b", "h.hex() != h_hex", lambda bon: not bon),
            ("c", "hmac.compare_digest(sel_hex, h_hex)", lambda bon: False),
            ("d", "len(h.hex()) == len(h_hex)", lambda bon: True),
        )),
    },
    ref={"sel": "a", "comparaison": "a"},
    rows=_stocker_rows,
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

PREDIRE_COMPLEXITE = predict_from(
    COMPLEXITE,
    key="hash_predire_complexite",
    name="Prédire : la règle de complexité",
    why="Lire une règle, et voir ce qu'elle laisse passer.",
    level=2,
    output_format=("<mot de passe> → accepté|refusé", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_MODERNE = predict_from(
    MODERNE,
    key="hash_predire_moderne",
    name="Prédire : la règle moderne",
    why="Une phrase longue passe, un mot de passe connu non, même long.",
    level=3,
    output_format=("<mot de passe> <longueur> → accepté|refusé", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_FUITES = predict_from(
    FUITES,
    key="hash_predire_fuites",
    name="Prédire : la réponse de la base des fuites",
    why="Chercher sa fin de hash, en entier, dans une longue réponse.",
    level=3,
    output_format=("<suffixe> <nombre>", "<suffixe> <nombre>",
                   "<suffixe> <nombre>"),
    lesson=PREDIRE_LECON,
)

PREDIRE_RSA = predict_from(
    RSA_PETIT,
    key="hash_predire_rsa",
    name="Prédire : signer avec RSA",
    why="Signer et vérifier à la main, pour voir ce que fait la clé.",
    level=4,
    output_format=("n = X phi = X d = X", "signature = X",
                   "hash X : valide|refusée", "hash X : valide|refusée"),
    lesson=(
        "φ(n) = (p − 1) × (q − 1). Cherchez d tel que (e × d) mod φ(n) "
        "= 1 : essayez d = 1, 2, 3… ou ajoutez φ(n) à 1 jusqu'à tomber "
        "sur un multiple de e.",
        "Pour h^d mod n, réduisez modulo n **après chaque "
        "multiplication** : les nombres restent petits.",
        "Une signature juste redonne h, et h seulement : le hash h + 1 "
        "est toujours refusé.",
    ),
)


# --------------------------------------------------------------------------
# Diagnostics
# --------------------------------------------------------------------------

# Base des fuites : le mot de passe essayé, la réponse reçue pour son
# préfixe (sa ligne, au milieu d'autres) et le nombre de fuites.
MAJUSCULES = (
    ("Kenya2025", 48210, ("bug-a", "bug-b")),
    ("cafecafe", 7712, ("bug-c", "bug-d")),
    ("Moulin!1", 305, ("bug-e", "bug-f")),
    ("robusta77", 1290, ("bug-g", "bug-h")),
)


def _majuscules(p):
    mdp, nombre, autres = MAJUSCULES[p["cas"]]
    lignes = ["%s:%d" % (_suffixe(autres[0]), 3),
              "%s:%d" % (_suffixe(mdp), nombre),
              "%s:%d" % (_suffixe(autres[1]), 61)]
    return {"mdp": mdp, "reponse": "\n".join(lignes)}


BUG_MAJUSCULES = debug_pattern(
    key="hash_bug_majuscules",
    name="Bug : la base des fuites",
    but="dire combien de fois un mot de passe apparaît dans la base des "
        "fuites",
    defaut="hexdigest() rend des minuscules, la réponse est en majuscules : "
           "le suffixe n'est jamais trouvé",
    sujet="Ce script",
    dims=_cas(MAJUSCULES),
    derive=_majuscules,
    tpl="""import hashlib

# La réponse reçue pour le préfixe envoyé
reponse = \"\"\"\\
@reponse@
\"\"\"


def decouper(mdp):
    h = hashlib.sha1(mdp.encode()).hexdigest()
    return h[:5], h[5:]


def compter(suffixe, reponse):
    for ligne in reponse.splitlines():
        fin, nombre = ligne.split(":")
        if fin == suffixe:
            return int(nombre)
    return 0


prefixe, suffixe = decouper("@mdp@")
print("envoyé :", prefixe)
print("fuites :", compter(suffixe, reponse))""",
    attendu=lambda p: ["envoyé : %s" % _sha1(p["mdp"]).upper()[:5],
                       "fuites : %d" % MAJUSCULES[p["cas"]][1]],
    obtenu=lambda p: ["envoyé : %s" % _sha1(p["mdp"])[:5],
                      "fuites : 0"],
    diagnostics=(
        ("a", "`hexdigest()` rend des minuscules, et la réponse du serveur "
              "est en majuscules : `fin == suffixe` n'est jamais vrai.",
         "Exact. Il manque `.upper()` après `hexdigest()`. Le script ne "
         "plante pas, il répond 0 : rien ne signale l'erreur."),
        ("b", "Le préfixe doit faire 6 caractères, pas 5.",
         "Non : le serveur attend bien 5 caractères. Comparez plutôt le "
         "préfixe attendu et l'obtenu : ils diffèrent par la **casse**."),
        ("c", "`int(nombre)` est en trop : il faut renvoyer le texte.",
         "Non : la conversion en nombre est juste. La ligne n'est jamais "
         "atteinte, puisque le test ne réussit pas."),
        ("d", "Il faut envoyer le hash complet, sinon le serveur ne peut "
              "pas répondre.",
         "Non : c'est tout l'intérêt de la méthode. Le serveur ne reçoit "
         "que 5 caractères et renvoie toutes les fins possibles."),
    ),
    bonne="a",
    level=3,
)


# Le dictionnaire lu dans un fichier : les mots, puis les comptes volés
# (compte, mot de passe) dont trois sont dans le fichier.
LECTURES = (
    (("cafe", "moka2024", "soleil", "azerty"),
     (("ORV-81", "soleil"), ("ORV-82", "K7-torref-lente"),
      ("ORV-83", "moka2024"), ("ORV-84", "azerty"))),
    (("bonjour", "arabica1", "123456", "liberte"),
     (("ORV-85", "123456"), ("ORV-86", "bonjour"),
      ("ORV-87", "le sac de jute bleu"), ("ORV-88", "liberte"))),
    (("password", "chocolat", "orvane1", "expresso"),
     (("ORV-91", "expresso"), ("ORV-92", "orvane1"),
      ("ORV-93", "chocolat"), ("ORV-94", "Mn3-filtre-doux"))),
    (("qwerty", "robusta", "soleil2025", "cafe"),
     (("ORV-95", "Br4-grain-sec"), ("ORV-96", "robusta"),
      ("ORV-97", "qwerty"), ("ORV-98", "soleil2025"))),
)


def _lecture(p):
    mots, comptes = LECTURES[p["cas"]]
    return {"fichier": ", ".join(mots),
            "voles": _dico([(c, _sha256(m)) for c, m in comptes])}


def _lecture_attendu(p):
    mots, comptes = LECTURES[p["cas"]]
    return ["%s %s" % (compte, mdp if mdp in mots else "(pas trouvé)")
            for compte, mdp in comptes]


BUG_LECTURE = debug_pattern(
    key="hash_bug_lecture",
    name="Bug : le dictionnaire lu dans un fichier",
    but="retrouver les mots de passe volés à l'aide d'un fichier de mots "
        "courants",
    defaut="chaque ligne lue garde son retour à la ligne : on hache "
           "« mot\\n » au lieu de « mot »",
    sujet="Ce script",
    dims=_cas(LECTURES),
    derive=_lecture,
    tpl="""import hashlib

# mots_courants.txt : un mot par ligne, dans cet ordre :
# @fichier@
voles = {
@voles@
}

with open("mots_courants.txt", encoding="utf-8") as fichier:
    mots = fichier.readlines()

for compte, empreinte in voles.items():
    trouve = "(pas trouvé)"
    for mot in mots:
        if hashlib.sha256(mot.encode()).hexdigest() == empreinte:
            trouve = mot
    print(compte, trouve)""",
    attendu=_lecture_attendu,
    obtenu=lambda p: ["%s (pas trouvé)" % compte
                      for compte, _m in LECTURES[p["cas"]][1]],
    diagnostics=(
        ("a", "Chaque ligne lue garde son retour à la ligne : on hache "
              "« mot\\n », et non « mot ».",
         "Exact. `readlines()` garde le `\\n` de chaque ligne. Un seul "
         "caractère de plus, et toute l'empreinte change. "
         "`fichier.read().split()` ou `mot.strip()` règle le problème."),
        ("b", "SHA-256 ne donne pas deux fois la même empreinte pour le "
              "même mot.",
         "Non : SHA-256 est déterministe. C'est même ce qui rend "
         "l'attaque par dictionnaire possible."),
        ("c", "Les empreintes volées sont salées : on ne peut pas les "
              "comparer.",
         "Non : rien n'indique de sel, et la sortie attendue montre que "
         "trois comptes sont bien retrouvés avec ce dictionnaire."),
        ("d", "Il faut `mot.encode(\"utf-8\")` : sans précision, "
              "l'encodage est faux.",
         "Non : `encode()` utilise déjà UTF-8. Et ces mots n'ont aucun "
         "accent : l'encodage ne change rien ici."),
    ),
    bonne="a",
    level=2,
)


# Le miroir : le fichier piégé et l'adresse qu'il contient. Les autres
# fichiers sont ceux du site officiel, à l'identique.
MIROIRS = (
    ("installer.sh", "sauvegarde.orvane-support.example"),
    ("config.ini", "sauvegarde.orvane-cloud.example"),
    ("installer.sh", "maj.orvane-depot.example"),
    ("config.ini", "sauvegarde-orvane.example"),
)

OFFICIEL = {
    "installer.sh": 'SERVEUR="sauvegarde.orvane.example"',
    "config.ini": "serveur=sauvegarde.orvane.example",
    "LISEZMOI.txt": "Client de sauvegarde Orvane, version 3.2",
}


def _fichiers_miroir(p):
    piege, adresse = MIROIRS[p["cas"]]
    fichiers = dict(OFFICIEL)
    fichiers[piege] = fichiers[piege].replace("sauvegarde.orvane.example",
                                              adresse)
    return fichiers


def _miroir(p):
    fichiers = _fichiers_miroir(p)
    return {
        "fichiers": "\n".join("    %r: %r," % kv for kv in fichiers.items()),
        "liste": _dico([(nom, _sha256(c)) for nom, c in fichiers.items()]),
        "officiel": _dico([(nom, _sha256(c)) for nom, c in OFFICIEL.items()]),
    }


BUG_MIROIR = debug_pattern(
    key="hash_bug_miroir",
    name="Bug : le contrôle du miroir",
    but="contrôler les fichiers téléchargés sur le miroir et signaler celui "
        "qui a été modifié",
    defaut="les fichiers sont comparés à la liste publiée par le miroir "
           "lui-même : le pirate a changé les deux",
    sujet="Ce script",
    dims=_cas(MIROIRS),
    derive=_miroir,
    tpl="""import hashlib

# Les fichiers téléchargés sur le miroir
fichiers = {
@fichiers@
}
# La liste SHA256SUMS publiée sur le miroir
liste_miroir = {
@liste@
}
# La liste SHA256SUMS publiée sur le site officiel
liste_officielle = {
@officiel@
}

for nom, contenu in fichiers.items():
    calcule = hashlib.sha256(contenu.encode()).hexdigest()
    print(nom, "OK" if calcule == liste_miroir[nom] else "FAILED")""",
    attendu=lambda p: ["%s %s" % (nom, "FAILED" if nom == MIROIRS[p["cas"]][0]
                                  else "OK") for nom in OFFICIEL],
    obtenu=lambda p: ["%s OK" % nom for nom in OFFICIEL],
    diagnostics=(
        ("a", "Le script compare chaque fichier à la liste du miroir : "
              "celui qui a changé le fichier a pu changer la liste aussi.",
         "Exact. Un hash dit si un fichier correspond à une liste, pas qui "
         "a écrit la liste. Il faut la liste du site officiel, ou mieux, "
         "une signature."),
        ("b", "SHA-256 est trop court pour voir une adresse changée.",
         "Non : changer un seul caractère change toute l'empreinte. Le "
         "calcul est juste, c'est la liste de comparaison qui ne l'est "
         "pas."),
        ("c", "Il faut hacher le nom du fichier avec son contenu.",
         "Non : une liste SHA256SUMS ne hache que le contenu. Le nom sert "
         "seulement à retrouver la bonne ligne."),
        ("d", "Il faut SHA-512 : SHA-256 n'est plus sûr.",
         "Non : SHA-256 reste sûr pour l'intégrité. Avec SHA-512, le "
         "pirate aurait simplement publié une liste SHA-512."),
    ),
    bonne="a",
    level=3,
)


# p, q, e, puis les hash signés.
SIGNATURES = (
    (7, 17, 5, (10, 23)),
    (13, 17, 5, (10, 31)),
    (3, 17, 5, (10, 22)),
    (7, 17, 11, (10, 40)),
)


def _signatures(p):
    a, b, e, hashs = SIGNATURES[p["cas"]]
    return {"p": a, "q": b, "e": e, "hashs": repr(hashs)}


def _signer_rows(p, privee):
    a, b, e, hashs = SIGNATURES[p["cas"]]
    n = a * b
    d = pow(e, -1, (a - 1) * (b - 1))
    out = []
    for h in hashs:
        s = pow(h, d if privee else e, n)
        verdict = "valide" if pow(s, e, n) == h else "refusée"
        out.append("hash %d signature %d : %s" % (h, s, verdict))
    return out


BUG_SIGNATURE = debug_pattern(
    key="hash_bug_signature",
    name="Bug : signer puis vérifier",
    but="signer chaque hash avec RSA, puis vérifier la signature obtenue",
    defaut="la signature utilise l'exposant public e au lieu de d",
    sujet="Ce script",
    dims=_cas(SIGNATURES),
    derive=_signatures,
    tpl="""p, q = @p@, @q@
n = p * q
phi = (p - 1) * (q - 1)
e = @e@
d = pow(e, -1, phi)


def signer(h):
    return pow(h, e, n)


def verifier(h, signature):
    return pow(signature, e, n) == h


for h in @hashs@:
    s = signer(h)
    verdict = "valide" if verifier(h, s) else "refusée"
    print("hash", h, "signature", s, ":", verdict)""",
    attendu=lambda p: _signer_rows(p, True),
    obtenu=lambda p: _signer_rows(p, False),
    diagnostics=(
        ("a", "`signer` utilise l'exposant public `e` : il faut l'exposant "
              "privé `d`.",
         "Exact. Signer avec la clé publique, c'est laisser tout le monde "
         "signer à votre place, et la vérification échoue. La clé privée "
         "signe, la clé publique vérifie."),
        ("b", "`verifier` doit utiliser `d` et non `e`.",
         "Non : la vérification se fait avec la clé publique, que tout le "
         "monde connaît. C'est l'autre fonction qui se trompe de clé."),
        ("c", "`phi` est faux : c'est p × q.",
         "Non : φ(n) = (p − 1) × (q − 1). p × q, c'est n."),
        ("d", "`pow(e, -1, phi)` ne calcule pas l'inverse de e.",
         "Non : depuis Python 3.8, `pow(e, -1, phi)` rend bien d tel que "
         "(e × d) mod φ = 1. Mais d n'est jamais utilisé."),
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
    ("Les mots de passe volés sont hachés en SHA-256. Que peut en faire "
     "un attaquant ?",
     ("Hacher des mots courants et comparer : les mots de passe faibles "
      "tombent",
      "Rien : sans la clé de chiffrement, un hash est illisible",
      "Les déchiffrer avec la clé publique du site",
      "Seulement savoir combien de caractères ils comptent"),
     0, 1,
     "Un hash ne se déchiffre pas, mais il est déterministe : l'attaquant "
     "hache son dictionnaire et compare. Le hachage ne sauve donc pas un "
     "mot de passe faible."),

    ("Quelle règle suit les recommandations actuelles du NIST pour un mot "
     "de passe utilisé seul ?",
     ("15 caractères au moins, sans types imposés, et refus des mots de "
      "passe déjà compromis",
      "8 caractères avec majuscule, minuscule, chiffre et caractère "
      "spécial",
      "Un changement obligatoire tous les 90 jours",
      "12 caractères, dont au moins deux caractères spéciaux"),
     0, 2,
     "Imposer des types de caractères pousse à des formes prévisibles, "
     "comme une majuscule au début et un point d'exclamation à la fin. "
     "La longueur et la liste des mots de passe compromis comptent "
     "davantage."),

    ("Pour savoir si un mot de passe a fuité, le script envoie les 5 "
     "premiers caractères de son SHA-1. Qu'apprend le serveur ?",
     ("Que le mot de passe est l'un des nombreux dont le hash commence "
      "ainsi",
      "Le mot de passe, puisque SHA-1 est cassé",
      "Le hash complet, qu'il reconstitue à partir du préfixe",
      "S'il a fuité, puisque c'est lui qui compte les fuites"),
     0, 3,
     "C'est le k-anonymat : un préfixe de 5 caractères est partagé par des "
     "centaines de hash. Le serveur renvoie toutes les fins possibles, et "
     "c'est le script qui cherche la sienne."),

    ("Le sel d'un mot de passe est rangé en clair, à côté de son hash. "
     "Que protège-t-il ?",
     ("Deux comptes au même mot de passe n'ont plus le même hash, et le "
      "dictionnaire est à refaire pour chaque compte",
      "Rien, puisqu'il n'est pas secret",
      "Il ralentit chaque essai de l'attaquant",
      "Il permet de retrouver le mot de passe en cas d'oubli"),
     0, 4,
     "Le sel n'a pas besoin d'être secret : il rend chaque calcul propre "
     "à un compte. C'est la lenteur de scrypt ou d'Argon2, et non le sel, "
     "qui ralentit chaque essai."),
)


def _question(rang, question, choices, answer, level, explanation):
    choices, answer = _tourner(choices, answer, rang)
    return qcm_pattern("hash_q%02d" % rang, rang, question, choices, answer,
                       level, explanation)


QCM = tuple(_question(number + 1, *entree)
            for number, entree in enumerate(QUESTIONS))


PATTERNS = (
    EMPREINTE, COMPLEXITE, DICTIONNAIRE, FUITES, MODERNE, SEL, RSA_PETIT,
    STOCKER,
    PREDIRE_COMPLEXITE, PREDIRE_FUITES, PREDIRE_MODERNE, PREDIRE_RSA,
    BUG_LECTURE, BUG_MAJUSCULES, BUG_MIROIR, BUG_SIGNATURE) + QCM

MODULE = Module(
    key="secu_hash",
    title="Séance 1 : Hash",
    level=2,
    summary="Hachage, signature et mots de passe compromis, en Python : "
            "empreintes SHA-256, attaque par dictionnaire, règles de mot de "
            "passe, base des fuites, sel, intégrité d'un fichier, signature "
            "RSA et stockage avec scrypt.",
    keys=tuple(p.key for p in PATTERNS),
)
