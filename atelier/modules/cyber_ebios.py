"""Module « EBIOS RM », du chapitre Cybersécurité.

L'atelier S1 de la formation : une analyse de risque simplifiée, menée
selon EBIOS RM sur le Groupement Alcyon, une organisation fictive de la
grande distribution. On y recense les valeurs métier et les biens
supports, on note la gravité des événements redoutés (disponibilité,
intégrité, confidentialité), on rattache les constats d'audit au NIST CSF
2.0 et à l'ISO 27001, on évalue les couples source de risque / objectif
visé et la menace des parties prenantes, puis on mesure ce que les
mesures font gagner sur les scénarios.

Les exercices montrent une **fiche d'analyse**, comme les fiches de
calcul du chapitre Réseau : les lignes `nom : valeur` sont les données,
les lignes `nom = …` disent ce qu'on en tire. Quatre formes :

- des **fiches de calcul** : score d'un couple SR/OV, menace d'une
  partie prenante et sa zone, niveau de risque avant et après mesures.
  Les notes changent d'un tirage à l'autre ;
- des **fiches de classement** (une ligne par menu) : la cible donne,
  pour chaque ligne, une propriété de la notion attendue sans la
  nommer. Chaque notion d'un menu a sa propre propriété, si bien
  qu'aucun mauvais choix ne reproduit la cible ;
- des **prédictions** et des **diagnostics** sur les mêmes fiches ;
- des **questions de cours**, sur le modèle de `docker_bases`.

Les noms de l'organisation et de ses partenaires sont ceux du cas ; les
notes, les phrases et les constats sont réécrits pour l'exercice.
"""

from dataclasses import replace
from fractions import Fraction

from ..engine import (Module, Pattern, _opts, debug_pattern,
                      one_line_per_blank, predict_from, qcm_pattern)
from .qcm_docker import _tourner

# Rappel porté par tous les exercices : sans lui, un élève qui tombe sur
# un seul exercice ne sait pas lire le bloc.
FICHE = ("Le bloc ci-dessous est une **fiche d'analyse** : les lignes "
         "`nom : valeur` sont les données, les lignes `nom = …` disent ce "
         "qu'on en tire. La sortie à reproduire est le **résultat** de la "
         "fiche.",)

CLASSEMENT = (
    "Pour chaque ligne, la **cible** donne une propriété de la notion "
    "attendue, sans la nommer. Choisissez la notion qui a cette "
    "propriété.",
)

# Rappel des prédictions : le rappel par défaut parle de boucles.
PREDIRE = (
    "Ne devinez pas : **posez le calcul**, ligne par ligne.",
    "Les nombres décimaux s'écrivent avec une virgule et deux chiffres "
    "après : `2,67`.",
    "Les espaces en fin de ligne sont ignorés.",
)

# Le cas, en une phrase, pour situer chaque fiche.
CAS = ("Le **Groupement Alcyon** est une organisation fictive de la grande "
       "distribution : 2 850 magasins indépendants, des entrepôts, un "
       "système d'information commun et de nombreux prestataires.",)


def lecon(*points):
    """Rappel d'un exercice : la lecture de la fiche, le cas, puis le fond."""
    return FICHE + CAS + points


def virgule(x):
    """8/3 -> `2,67` : deux décimales, à la française.

    L'arrondi se fait comme sur papier, la moitié vers le haut : 1/8 donne
    `0,13`. Le `%.2f` de Python, qui travaille en binaire, écrirait
    `0,12` : `x` doit donc arriver en fraction exacte.
    """
    centiemes = (Fraction(x) * 200 + 1) // 2
    return "%d,%02d" % divmod(centiemes, 100)


def _choisir(variantes, cle):
    """Tirage d'une variante : le texte des lignes change, pas la réponse."""
    return lambda p: dict(zip(cle, variantes[p["cas"]]))


def _menu(table):
    """Menu des notions de `table`, chacune rendant sa propriété."""
    return _opts(*[(chr(ord("a") + i), nom,
                    (lambda v: lambda p: v)(table[nom]))
                   for i, nom in enumerate(table)])


def _classement(table, lettres="abcd"):
    """Les quatre menus d'une fiche de classement, et ses lignes cibles."""
    blanks = {l: ("Ligne %s" % l.upper(), _menu(table)) for l in lettres}

    def rows(p, get):
        return ["%s : %s" % (l.upper(), get(l)(p)) for l in lettres]
    return blanks, rows


# --------------------------------------------------------------------------
# Fiches de classement
# --------------------------------------------------------------------------

# Les quatre notions de base, chacune avec sa définition (atelier 1 et 2).
NOTION = {
    "valeur métier": "ce que l'organisation doit protéger, un processus ou "
                     "une information essentiels à sa mission",
    "bien support": "un élément du SI, une personne ou un local sur lequel "
                    "repose ce qu'il faut protéger",
    "événement redouté": "l'atteinte redoutée à la disponibilité, "
                         "l'intégrité ou la confidentialité de ce qu'il "
                         "faut protéger",
    "source de risque": "un attaquant possible, avec sa motivation et ses "
                        "moyens",
}

# Lignes A à D : un bien support, un événement redouté, une valeur métier,
# une source de risque — dans cet ordre pour chaque tirage.
ELEMENTS = (
    ("Le serveur qui dépose les fichiers de virement à la banque",
     "Des virements fournisseurs partent vers des IBAN modifiés",
     "Payer les fournisseurs",
     "Un groupe cybercriminel qui cherche à détourner des paiements"),
    ("Les comptes d'administration du domaine",
     "L'historique d'achat des porteurs de carte est mis en vente",
     "Les données des porteurs de la carte de fidélité",
     "Un revendeur de données personnelles"),
    ("Le portail web de gestion d'entrepôt ouvert au transporteur",
     "Les magasins ne sont plus réapprovisionnés pendant une semaine",
     "Approvisionner les magasins",
     "Un ancien intervenant d'un prestataire, parti fâché"),
)

_BLANKS, _ROWS = _classement(NOTION)

BRIQUES = Pattern(
    key="ebios_briques",
    name="Les quatre notions de base",
    brief="Ranger quatre éléments de l'analyse d'Alcyon : valeur métier, "
          "bien support, événement redouté ou source de risque ?",
    why="Chaque notion d'EBIOS RM a sa place : ce qu'on protège, ce sur quoi "
        "il repose, ce qu'on redoute, et qui attaque.",
    lesson=lecon(
        *CLASSEMENT,
        "Une **valeur métier** n'est jamais un serveur : « SAP » est un bien "
        "support, « payer les fournisseurs » est une valeur métier.",
        "Les **comptes** et les **prestataires** sont aussi des biens "
        "supports : c'est par eux que l'attaquant passe.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(ELEMENTS, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : les éléments de l'analyse
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Nature de A : @a@
Nature de B : @b@
Nature de C : @c@
Nature de D : @d@""",
    blanks=_BLANKS,
    ref={"a": "b", "b": "c", "c": "a", "d": "d"},
    rows=_ROWS,
    level=1,
)


# Les trois critères de sécurité, et la traçabilité qu'on y ajoute parfois.
CRITERE = {
    "Disponibilité": "le service ou l'information n'est plus accessible "
                     "quand on en a besoin",
    "Intégrité": "l'information est modifiée ou falsifiée sans "
                 "autorisation",
    "Confidentialité": "l'information est connue de personnes qui ne "
                       "devaient pas y accéder",
    "Traçabilité": "on ne peut plus retrouver qui a fait quoi, ni quand",
}

# Lignes A à D : intégrité, confidentialité, disponibilité, intégrité.
EVENEMENTS_DIC = (
    ("14 IBAN d'un fichier de virement sont remplacés par ceux d'un "
     "fraudeur",
     "L'historique d'achat des porteurs de carte est mis en vente",
     "Le site de commande en ligne est inaccessible tout un week-end",
     "Les prix d'achat négociés sont modifiés dans l'ERP"),
    ("Les montants de la paie sont falsifiés avant le versement",
     "Les conditions d'achat négociées fuitent chez un concurrent",
     "Les caisses des magasins sont bloquées un samedi",
     "Les quantités commandées par les magasins sont multipliées par dix"),
    ("Les stocks enregistrés dans la gestion d'entrepôt sont faussés",
     "Les fiches de paie de tous les salariés sont publiées en ligne",
     "Aucun virement fournisseur ne peut partir pendant trois jours",
     "De faux fournisseurs sont ajoutés au référentiel des fournisseurs"),
)

_BLANKS, _ROWS = _classement(CRITERE)

DIC = Pattern(
    key="ebios_dic",
    name="Disponibilité, intégrité, confidentialité",
    brief="Dire quel critère de sécurité chacun de quatre événements "
          "redoutés atteint.",
    why="Un événement redouté atteint la disponibilité, l'intégrité ou la "
        "confidentialité d'une valeur métier.",
    lesson=lecon(
        *CLASSEMENT,
        "Un événement redouté se formule **du point de vue métier** : « les "
        "entrepôts s'arrêtent », pas « le serveur tombe ».",
        "Demandez-vous ce qui est perdu : l'accès (D), l'exactitude (I) ou "
        "le secret (C).",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(EVENEMENTS_DIC, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : événements redoutés
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Critère atteint par A : @a@
Critère atteint par B : @b@
Critère atteint par C : @c@
Critère atteint par D : @d@""",
    blanks=_BLANKS,
    ref={"a": "b", "b": "c", "c": "a", "d": "b"},
    rows=_ROWS,
    level=2,
)


# L'échelle de gravité de l'atelier, chaque niveau avec ce qui le définit.
GRAVITE = {
    "G1 mineure": "une gêne interne, sans perte notable",
    "G2 significative": "une perte inférieure à 1 M€, quelques magasins "
                        "touchés",
    "G3 grave": "une perte de 1 à 50 M€, un impact national ou une "
                "notification à la CNIL ou à l'ANSSI",
    "G4 critique": "plus de 50 M€ de pertes, ou la survie de l'enseigne en "
                   "jeu",
}

# Lignes A à D : G3, G1, G4, G2.
EVENEMENTS_GRAVITE = (
    ("Les données de 11 millions de porteurs de carte fuitent : la CNIL "
     "doit être prévenue",
     "La messagerie d'un service du siège est coupée deux heures",
     "Un rançongiciel chiffre tous les entrepôts : trois semaines sans "
     "livraison, 200 M€ perdus",
     "Trois magasins encaissent en mode dégradé une journée : 40 k€ "
     "perdus"),
    ("Des virements détournés coûtent 2,4 M€",
     "L'imprimante d'un bureau du siège est en panne une matinée",
     "Les caisses sont arrêtées partout pendant dix jours : l'enseigne "
     "risque de disparaître",
     "Un entrepôt sous-traité livre avec un jour de retard : 300 k€ "
     "perdus"),
    ("Le site de commande en ligne est arrêté une semaine dans tout le "
     "pays : 12 M€ perdus",
     "Un poste de travail du siège doit être réinstallé",
     "Une fraude massive aux paiements fournisseurs : 80 M€ perdus",
     "Les remises de fidélité ne passent plus dans cinq magasins pendant "
     "deux jours"),
)

_BLANKS, _ROWS = _classement(GRAVITE)

ECHELLE = Pattern(
    key="ebios_gravite",
    name="L'échelle de gravité",
    brief="Placer quatre événements redoutés sur l'échelle de gravité de "
          "l'atelier, de G1 à G4.",
    why="La gravité se juge sur les conséquences pour l'organisation : des "
        "euros, des magasins, une obligation de notifier.",
    lesson=lecon(
        *CLASSEMENT,
        "Raisonnez en **ordre de grandeur** : combien d'euros, combien de "
        "magasins, faut-il prévenir la CNIL ou l'ANSSI ?",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(EVENEMENTS_GRAVITE, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : gravité des événements redoutés
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Gravité de A : @a@
Gravité de B : @b@
Gravité de C : @c@
Gravité de D : @d@""",
    blanks=_BLANKS,
    ref={"a": "c", "b": "a", "c": "d", "d": "b"},
    rows=_ROWS,
    level=2,
)


# --------------------------------------------------------------------------
# Les couples source de risque / objectif visé
# --------------------------------------------------------------------------

COUPLES = (
    ("SROV-01", "Cybercriminel organisé", "détourner des paiements"),
    ("SROV-02", "Groupe de rançongiciel", "bloquer les entrepôts"),
    ("SROV-03", "Revendeur de données", "voler les données fidélité"),
    ("SROV-04", "Concurrent", "obtenir les conditions d'achat"),
)

# Motivation, ressources, activité de chaque couple, par tirage. Chaque
# tirage compte un score de 7 (il départage « ≥ 7 » et « > 7 ») et un
# score de 5 ou 6 (il écarte « ≥ 5 »). Aucun triplet n'est une
# permutation de (1, 2, 3), dont la somme égale le produit.
NOTES_SROV = (
    ((3, 2, 3), (2, 3, 2), (2, 2, 2), (1, 2, 2)),
    ((3, 3, 3), (3, 2, 2), (2, 1, 2), (1, 1, 2)),
    ((3, 2, 2), (3, 3, 2), (2, 2, 2), (1, 1, 1)),
    ((2, 3, 3), (2, 2, 3), (3, 1, 1), (2, 2, 1)),
)


def _srov(p):
    notes = NOTES_SROV[p["cas"]]
    lignes = ["%-8s %-24s %-31s %d    %d    %d"
              % (ident, source, objectif, m, r, a)
              for (ident, source, objectif), (m, r, a) in zip(COUPLES, notes)]
    return {"notes": notes, "tableau": "\n".join(lignes)}


def _scores(p, get):
    score, retenu = get("score"), get("seuil")
    lignes = []
    for (ident, _s, _o), notes in zip(COUPLES, p["notes"]):
        s = score(notes)
        lignes.append("%s : %d (%s)" % (ident, s,
                                        "retenu" if retenu(s) else "écarté"))
    return lignes


SROV = Pattern(
    key="ebios_srov",
    name="Retenir les couples SR/OV",
    brief="Calculer le score de quatre couples source de risque / objectif "
          "visé, et dire lesquels on retient pour la suite de l'analyse.",
    why="On ne garde que les attaquants assez motivés, outillés et actifs "
        "pour qu'on s'en soucie.",
    lesson=lecon(
        "Un couple **SR/OV** associe une source de risque à l'objectif "
        "qu'elle vise (atelier 2).",
        "On note sa **motivation**, ses **ressources** et son **activité** "
        "de 1 (faible) à 3 (forte), et le score les additionne : 9 au plus.",
        "Un couple est en général **retenu** quand son score atteint 7.",
    ),
    dims=(("cas", 0, 3),),
    derive=_srov,
    tpl="""# Fiche : couples source de risque / objectif visé
Couple   Source de risque         Objectif visé                   M    R    A
@tableau@

M : motivation, R : ressources, A : activité, notées de 1 à 3
Score  = @score@
Retenu = si Score @seuil@""",
    blanks={
        "score": ("Calcul du score", _opts(
            ("a", "M + R + A", lambda n: n[0] + n[1] + n[2]),
            ("b", "M × R × A", lambda n: n[0] * n[1] * n[2]),
            ("c", "max(M, R, A)", lambda n: max(n)),
            ("d", "M + R", lambda n: n[0] + n[1]),
        )),
        "seuil": ("Condition pour retenir le couple", _opts(
            ("a", "≥ 7", lambda s: s >= 7),
            ("b", "≥ 5", lambda s: s >= 5),
            ("c", "≥ 9", lambda s: s >= 9),
            ("d", "> 7", lambda s: s > 7),
        )),
    },
    ref={"score": "a", "seuil": "a"},
    rows=_scores,
    level=2,
)


# --------------------------------------------------------------------------
# La menace des parties prenantes
# --------------------------------------------------------------------------

def menace(dep, pen, mat, conf):
    """(Dépendance × Pénétration) / (Maturité × Confiance), exacte."""
    return Fraction(dep * pen, mat * conf)


def zone(m):
    return "danger" if m >= 2.5 else "contrôle" if m >= 1 else "veille"


# Une partie prenante par tirage, et ses quatre notes. Aucune n'a autant
# de pénétration que de maturité, ni un rapport de 1 : chaque mauvaise
# formule s'écarte de la bonne.
PROFILS = (
    ("PP-ORBIS", "Orbis Infogérance, prestataire", (4, 4, 1, 2)),
    ("PP-KAPPA", "Kappa TMA, prestataire", (3, 2, 3, 3)),
    ("PP-CAISSIO", "Caissio, prestataire", (3, 4, 2, 1)),
    ("PP-LOGIVIA", "Logivia, partenaire", (3, 2, 1, 2)),
    ("PP-BANQUE", "Banque Ponant, partenaire", (3, 1, 3, 3)),
    ("PP-CLOUD", "Fournisseur cloud public", (4, 2, 3, 2)),
)


def _profil(p):
    ident, nom, (dep, pen, mat, conf) = PROFILS[p["g"]]
    return {"pp": ident, "nom": nom, "dep": dep, "pen": pen, "mat": mat,
            "conf": conf}


MENACE = Pattern(
    key="ebios_menace",
    name="La menace d'une partie prenante",
    brief="Calculer la menace que fait peser une partie prenante de "
          "l'écosystème d'Alcyon.",
    why="Plus on dépend d'un partenaire et plus il entre dans le SI, plus il "
        "menace ; sa maturité et la confiance qu'on lui accorde réduisent la "
        "menace.",
    lesson=lecon(
        "Atelier 3 : chaque partie prenante est notée de 1 à 4 sur quatre "
        "critères.",
        "**Dépendance** : à quel point l'organisation a besoin d'elle. "
        "**Pénétration** : à quel point elle accède au SI.",
        "**Maturité** : son niveau de sécurité. **Confiance** : ce qu'on "
        "sait de ses intentions et de ses pratiques.",
    ),
    dims=(("g", 0, 5),),
    derive=_profil,
    tpl="""# Fiche : menace de @pp@ (@nom@)
Dépendance  : @dep@
Pénétration : @pen@
Maturité    : @mat@
Confiance   : @conf@
Menace      = @formule@""",
    blanks={
        "formule": ("Calcul de la menace", _opts(
            ("a", "(Dépendance × Pénétration) / (Maturité × Confiance)",
             lambda p: menace(p["dep"], p["pen"], p["mat"], p["conf"])),
            ("b", "(Maturité × Confiance) / (Dépendance × Pénétration)",
             lambda p: menace(p["mat"], p["conf"], p["dep"], p["pen"])),
            ("c", "(Dépendance × Maturité) / (Pénétration × Confiance)",
             lambda p: menace(p["dep"], p["mat"], p["pen"], p["conf"])),
            ("d", "(Dépendance + Pénétration) / (Maturité + Confiance)",
             lambda p: Fraction(p["dep"] + p["pen"],
                                p["mat"] + p["conf"])),
        )),
    },
    ref={"formule": "a"},
    rows=lambda p, get: ["Menace : %s" % virgule(get("formule")(p))],
    level=2,
)


# Quatre parties prenantes par tirage, une dans chaque bande de menace :
# [2,5 ; 3[, [2 ; 2,5[, [1 ; 1,5[ et [0,5 ; 1[. Chaque mauvais seuil
# change donc la zone d'au moins l'une d'elles.
ECOSYSTEMES = (
    (("PP-ORBIS", (4, 4, 3, 2)), ("PP-CAISSIO", (3, 3, 2, 2)),
     ("PP-LOGIVIA", (4, 2, 2, 3)), ("PP-BANQUE", (2, 2, 2, 3))),
    (("PP-KAPPA", (3, 2, 2, 3)), ("PP-ORBIS", (4, 2, 1, 3)),
     ("PP-CLOUD", (3, 2, 2, 4)), ("PP-CAISSIO", (4, 2, 2, 2))),
    (("PP-CLOUD", (4, 3, 3, 3)), ("PP-BANQUE", (4, 2, 3, 4)),
     ("PP-ORBIS", (2, 4, 1, 3)), ("PP-LOGIVIA", (3, 3, 2, 2))),
)


def _ecosysteme(p):
    pps = ECOSYSTEMES[p["cas"]]
    lignes = ["%-12s %d      %d      %d      %d" % ((ident,) + notes)
              for ident, notes in pps]
    return {"pps": pps, "tableau": "\n".join(lignes)}


def _zones(p, get):
    danger, controle = get("danger"), get("controle")
    lignes = []
    for ident, notes in p["pps"]:
        m = menace(*notes)
        z = "danger" if m >= danger else "contrôle" if m >= controle \
            else "veille"
        lignes.append("%s : %s (%s)" % (ident, virgule(m), z))
    return lignes


ZONES = Pattern(
    key="ebios_zones",
    name="Les zones de menace",
    brief="Calculer la menace de quatre parties prenantes et les ranger en "
          "zone de danger, de contrôle ou de veille.",
    why="La zone dit quoi faire d'un partenaire : le traiter en priorité, le "
        "surveiller, ou simplement le suivre.",
    lesson=lecon(
        "La menace d'une partie prenante vaut **(Dépendance × Pénétration) "
        "/ (Maturité × Confiance)**, chaque critère noté de 1 à 4.",
        "La **zone de danger** appelle des mesures, la **zone de "
        "contrôle** une surveillance, la **zone de veille** un simple suivi.",
        "Une partie prenante très pénétrante et peu mature est en danger, "
        "même si on lui fait confiance.",
    ),
    dims=(("cas", 0, 2),),
    derive=_ecosysteme,
    tpl="""# Fiche : menace de l'écosystème
Partie       Dép.   Pén.   Mat.   Conf.
@tableau@

Menace = (Dépendance × Pénétration) / (Maturité × Confiance)
Zone   = danger si Menace ≥ @danger@
         contrôle si Menace ≥ @controle@
         veille sinon""",
    blanks={
        "danger": ("Seuil de la zone de danger", _opts(
            ("a", "2,5", 2.5),
            ("b", "2", 2),
            ("c", "3", 3),
            ("d", "1,5", 1.5),
        )),
        "controle": ("Seuil de la zone de contrôle", _opts(
            ("a", "1", 1),
            ("b", "0,5", 0.5),
            ("c", "1,5", 1.5),
            ("d", "2", 2),
        )),
    },
    ref={"danger": "a", "controle": "a"},
    rows=_zones,
    level=3,
)


# --------------------------------------------------------------------------
# Le niveau de risque, avant et après mesures
# --------------------------------------------------------------------------

def couleur(niveau):
    return ("rouge" if niveau >= 9 else "orange" if niveau >= 6
            else "jaune" if niveau >= 3 else "vert")


SCENARIOS = (
    ("SS-01", "Fraude au virement par un compte de prestataire"),
    ("SS-02", "Rançongiciel sur la gestion d'entrepôt"),
    ("SS-03", "Vol des données fidélité dans le cloud"),
)

# Gravité et vraisemblance de chaque scénario, avant puis après mesures.
# Le résiduel ne dépasse jamais l'initial. Aucun tirage n'a que des
# couples (2, 2), où la somme égale le produit.
RISQUES = (
    ((4, 3, 4, 1), (3, 3, 3, 2), (2, 3, 2, 1)),
    ((4, 4, 4, 2), (3, 2, 2, 2), (2, 4, 2, 2)),
    ((3, 4, 3, 1), (4, 2, 4, 1), (1, 3, 1, 2)),
    ((4, 3, 3, 3), (2, 3, 2, 2), (3, 3, 3, 1)),
)


def _risques(p):
    valeurs = RISQUES[p["cas"]]
    lignes = ["%s  %-49s G%d  V%d    G%d  V%d"
              % ((ident, titre) + v)
              for (ident, titre), v in zip(SCENARIOS, valeurs)]
    return {"risques": valeurs, "tableau": "\n".join(lignes)}


def _niveaux(p, get):
    niveau = get("niveau")
    lignes = []
    for (ident, _t), (g, v, rg, rv) in zip(SCENARIOS, p["risques"]):
        avant, apres = niveau(g, v), niveau(rg, rv)
        lignes.append("%s : %d (%s) puis %d (%s)"
                      % (ident, avant, couleur(avant), apres, couleur(apres)))
    return lignes


CRITICITE = Pattern(
    key="ebios_criticite",
    name="Le niveau de risque, avant et après mesures",
    brief="Placer trois scénarios dans la matrice des risques, avant puis "
          "après les mesures de traitement.",
    why="Le niveau de risque combine ce que coûterait l'attaque et la "
        "probabilité qu'elle aboutisse.",
    lesson=lecon(
        "Chaque scénario porte une **gravité** G (reprise de l'événement "
        "redouté qu'il atteint) et une **vraisemblance** V, de 1 à 4.",
        "La matrice des risques croise les deux : plus on monte en gravité "
        "et en vraisemblance, plus le risque est élevé.",
        "Les mesures font passer du risque **initial** au risque "
        "**résiduel**, qui ne le dépasse jamais.",
    ),
    dims=(("cas", 0, 3),),
    derive=_risques,
    tpl="""# Fiche : matrice des risques
Scénario                                                 Initial   Résiduel
@tableau@

Niveau  = @niveau@
Couleur = rouge si Niveau ≥ 9, orange si ≥ 6, jaune si ≥ 3, vert sinon""",
    blanks={
        "niveau": ("Calcul du niveau de risque", _opts(
            ("a", "Gravité × Vraisemblance", lambda g, v: g * v),
            ("b", "Gravité + Vraisemblance", lambda g, v: g + v),
            ("c", "max(Gravité, Vraisemblance)", lambda g, v: max(g, v)),
            ("d", "Gravité × Gravité", lambda g, v: g * g),
        )),
    },
    ref={"niveau": "a"},
    rows=_niveaux,
    level=2,
)


# --------------------------------------------------------------------------
# Prédictions
# --------------------------------------------------------------------------

def _predire(base, key, name, why, level, output_format, rappel=PREDIRE):
    pattern = predict_from(base, key=key, name=name, why=why, level=level,
                           output_format=output_format,
                           lesson=lecon(*base.lesson[len(FICHE + CAS):])
                           + rappel)
    # Le rappel par défaut parle de code : une fiche ne s'exécute pas.
    return replace(pattern, brief="Lisez la fiche, puis écrivez le "
                                  "résultat qu'elle produit.")


PREDIRE_SROV = _predire(
    SROV,
    key="ebios_predire_srov",
    name="Prédire : les couples retenus",
    why="Le score additionne trois notes ; le seuil de 7 décide.",
    level=2,
    output_format=("SROV-XX : score (retenu ou écarté)",) * 4,
)

PREDIRE_ZONES = _predire(
    ZONES,
    key="ebios_predire_zones",
    name="Prédire : la menace de l'écosystème",
    why="Deux produits, une division, puis deux seuils.",
    level=3,
    output_format=("PP-XXXX : X,XX (zone)",) * 4,
)

PREDIRE_CRITICITE = _predire(
    CRITICITE,
    key="ebios_predire_criticite",
    name="Prédire : la matrice des risques",
    why="Un produit avant mesures, un produit après, et leur couleur.",
    level=3,
    output_format=("SS-XX : niveau (couleur) puis niveau (couleur)",) * 3,
)


# Constats d'audit réécrits, chacun avec sa fonction du NIST CSF 2.0 et
# son thème de l'annexe A de l'ISO/IEC 27001:2022. Seuls les constats
# sans ambiguïté sont gardés : un départ de prestataire, par exemple,
# relève aussi bien du thème « organisationnel » que « personnes ».
CONSTATS = {
    "politique": ("Aucune politique écrite n'encadre l'accès des "
                  "prestataires au SI.", "GV", "organisationnel"),
    "inventaire": ("Des magasins achètent eux-mêmes des logiciels : "
                   "l'inventaire des applications a des trous.",
                   "ID", "organisationnel"),
    "mfa": ("Le VPN des prestataires se contente d'un identifiant et d'un "
            "mot de passe.", "PR", "technologique"),
    "coffre": ("Moins de la moitié des comptes d'administration passent "
               "par le coffre PAM.", "PR", "technologique"),
    "journaux": ("Les journaux du VPN des prestataires ne partent pas au "
                 "SOC.", "DE", "technologique"),
    "reponse": ("Le plan de réponse à incident n'a jamais été mis à "
                "l'épreuve.", "RS", "organisationnel"),
    "reprise": ("La reprise d'activité de la gestion d'entrepôt n'a jamais "
                "été exercée.", "RC", "organisationnel"),
    "hamecon": ("Le personnel des magasins n'a jamais été formé à "
                "reconnaître un hameçonnage.", "PR", "personnes"),
    "contrats": ("Les contrats des prestataires ne prévoient ni exigence de "
                 "sécurité ni droit d'audit.", "GV", "organisationnel"),
    "scan": ("Les serveurs d'interface ne sont jamais passés au scanner de "
             "vulnérabilités.", "ID", "technologique"),
    "badges": ("Un salarié qui part garde un badge actif pour les salles "
               "serveurs.", "PR", "physique"),
}

# Quatre constats par tirage : une fonction différente au moins sur trois
# d'entre eux, et un thème qui n'est pas que technologique.
AUDITS = (
    ("politique", "journaux", "hamecon", "reprise"),
    ("contrats", "scan", "badges", "reponse"),
    ("inventaire", "mfa", "journaux", "contrats"),
    ("reponse", "coffre", "politique", "badges"),
    ("hamecon", "reprise", "scan", "mfa"),
)


def _audit(p):
    cles = AUDITS[p["cas"]]
    return {"cles": cles,
            "constats": "\n".join("Constat %d : %s" % (i + 1, CONSTATS[c][0])
                                  for i, c in enumerate(cles))}


AUDIT = Pattern(
    key="ebios_audit",
    name="Le socle de sécurité",
    brief="Rattacher quatre constats d'audit à une fonction du NIST CSF 2.0 "
          "et à un thème de l'ISO/IEC 27001:2022.",
    why="Le socle de sécurité situe chaque écart par rapport aux "
        "référentiels.",
    lesson=lecon(
        "Atelier 1 : on confronte l'organisation à son **socle de "
        "sécurité**, les référentiels qu'elle doit suivre.",
        "Les six fonctions du **NIST CSF 2.0** : GV Gouverner, ID "
        "Identifier, PR Protéger, DE Détecter, RS Répondre, RC Rétablir.",
        "Les quatre thèmes de l'annexe A de l'**ISO/IEC 27001:2022** : "
        "organisationnel (5.x), personnes (6.x), physique (7.x), "
        "technologique (8.x).",
        "Écrivez la fonction par son sigle, puis le thème en toutes "
        "lettres : `Constat 1 : PR, physique`.",
    ),
    dims=(("cas", 0, 4),),
    derive=_audit,
    tpl="""# Fiche : constats de l'audit interne
@constats@

Pour chaque constat = fonction du NIST CSF 2.0, thème de l'ISO 27001""",
    blanks={},
    ref={},
    rows=lambda p, _get: ["Constat %d : %s, %s" % ((i + 1,)
                                                   + CONSTATS[c][1:])
                          for i, c in enumerate(p["cles"])],
    level=4,
)

PREDIRE_AUDIT = _predire(
    AUDIT,
    key="ebios_predire_audit",
    name="Prédire : le socle de sécurité",
    why="Chaque constat relève d'une fonction du CSF et d'un thème de "
        "l'ISO 27001.",
    level=4,
    output_format=("Constat N : XX, thème",) * 4,
    rappel=PREDIRE[-1:],
)


# --------------------------------------------------------------------------
# Diagnostics
# --------------------------------------------------------------------------

def _diagnostic(pattern):
    """Un diagnostic se lit comme une fiche : on le rappelle d'abord.

    L'intitulé de `debug_pattern` parle d'un programme : une fiche n'a ni
    « il » ni instruction.
    """
    return replace(pattern,
                   brief=pattern.brief.replace("Il n'y arrive",
                                               "Elle n'y arrive"),
                   why="Une seule ligne de la fiche est en cause.",
                   lesson=FICHE + CAS + pattern.lesson)


def _ligne_menace(m):
    return "Menace : %s (%s)" % (virgule(m), zone(m))


BUG_MENACE = _diagnostic(debug_pattern(
    key="ebios_bug_menace",
    name="Bug : la menace d'un partenaire",
    sujet="Cette fiche",
    but="mesurer la menace que fait peser une partie prenante, et la ranger "
        "dans sa zone",
    defaut="formule renversée : maturité et confiance au numérateur, "
           "dépendance et pénétration au dénominateur",
    dims=(("g", 0, 5),),
    derive=_profil,
    tpl="""# Fiche : menace de @pp@ (@nom@)
Dépendance  : @dep@
Pénétration : @pen@
Maturité    : @mat@
Confiance   : @conf@
Menace      = (Maturité × Confiance) / (Dépendance × Pénétration)
Zone        = danger si Menace ≥ 2,5, contrôle si ≥ 1, veille sinon""",
    attendu=lambda p: [_ligne_menace(
        menace(p["dep"], p["pen"], p["mat"], p["conf"]))],
    obtenu=lambda p: [_ligne_menace(
        menace(p["mat"], p["conf"], p["dep"], p["pen"]))],
    diagnostics=(
        ("a", "La formule est renversée : la dépendance et la pénétration "
              "vont au numérateur, la maturité et la confiance au "
              "dénominateur.",
         "Exact. Plus on dépend d'un partenaire et plus il entre dans le "
         "SI, plus il menace : ces deux critères font monter la menace. Sa "
         "maturité et la confiance qu'on lui accorde la font baisser. "
         "Renversée, la formule rassure sur les partenaires les plus "
         "exposés."),
        ("b", "Les seuils sont faux : la zone de danger commence à 1, pas à "
              "2,5.",
         "Non : les seuils sont les bons. Et l'écart ne porte pas que sur la "
         "zone : la valeur de la menace elle-même diffère entre les deux "
         "sorties."),
        ("c", "Les quatre critères se notent de 1 à 3, pas de 1 à 4.",
         "Non : dépendance, pénétration, maturité et confiance se notent "
         "bien de 1 à 4. Ce sont les couples SR/OV qui se notent de 1 à 3."),
        ("d", "La confiance devrait faire monter la menace : on ne surveille "
              "pas un partenaire de confiance.",
         "Le risque est réel, mais la formule ne le mesure pas ainsi : une "
         "confiance élevée réduit la menace. C'est la **pénétration**, ici "
         "mal placée, qui traduit l'accès du partenaire au SI."),
    ),
    bonne="a",
    level=3,
))


# Quatre valeurs métier, dont une qui n'en est pas une : un élément du SI.
VALEURS = (
    ("Payer les fournisseurs", "processus",
     "Directeur administratif et financier"),
    ("Données des porteurs de la carte de fidélité", "information",
     "Directeur marketing"),
    ("Approvisionner les magasins", "processus",
     "Directeur de la chaîne logistique"),
    ("Données de paie des salariés", "information",
     "Directeur des ressources humaines"),
)

INTRUS = (
    ("Le serveur qui dépose les virements à la banque", "processus",
     "Directeur administratif et financier"),
    ("L'entrepôt de données BigQuery de la fidélité", "information",
     "Directeur marketing"),
    ("Le logiciel de gestion d'entrepôt", "processus",
     "Directeur de la chaîne logistique"),
    ("L'application de paie en SaaS", "information",
     "Directeur des ressources humaines"),
)


def _valeurs(p):
    lignes = []
    for i in range(4):
        nom, nature, resp = INTRUS[i] if i == p["g"] else VALEURS[i]
        lignes.append("VM-%02d  %-49s %-12s %s" % (i + 1, nom, nature, resp))
    return {"faute": "VM-%02d" % (p["g"] + 1), "tableau": "\n".join(lignes)}


BUG_VALEURS = _diagnostic(debug_pattern(
    key="ebios_bug_valeurs",
    name="Bug : les valeurs métier",
    sujet="Cette fiche",
    but="recenser quatre valeurs métier d'Alcyon, chacune avec son "
        "responsable",
    defaut="une ligne désigne un élément du SI : c'est un bien support, pas "
           "une valeur métier",
    dims=(("g", 0, 3),),
    derive=_valeurs,
    tpl="""# Fiche : valeurs métier (atelier 1)
ID     Valeur métier                                     Nature       Responsable
@tableau@

Contrôle = chaque ligne est-elle une valeur métier ?""",
    attendu=lambda p: ["VM-%02d : valeur métier" % (i + 1) for i in range(4)],
    obtenu=lambda p: ["VM-%02d : %s" % (i + 1, "bien support"
                                        if i == p["g"] else "valeur métier")
                      for i in range(4)],
    diagnostics=(
        ("a", "La ligne refusée nomme un outil du système d'information : "
              "c'est un bien support, sur lequel repose une valeur métier.",
         "Exact. Une valeur métier est ce qu'on protège : un processus "
         "(payer, approvisionner) ou une information (les données des "
         "porteurs de carte). Un serveur, une base ou un logiciel sont les "
         "biens supports qui les portent, et ils vont à l'exercice suivant."),
        ("b", "Le responsable de la ligne refusée devrait être la DSI, qui "
              "gère cet outil.",
         "Non : le responsable d'une valeur métier est un rôle métier, celui "
         "qui subit l'impact et arbitre le risque, jamais la DSI. Ici il "
         "l'est déjà ; c'est la ligne elle-même qui n'est pas une valeur "
         "métier."),
        ("c", "Une valeur métier doit être une information, jamais un "
              "processus.",
         "Non : une valeur métier est un processus **ou** une information. "
         "Les processus de la fiche, comme « Payer les fournisseurs », "
         "passent d'ailleurs le contrôle."),
        ("d", "Il manque une valeur métier de nature « information ».",
         "C'est une bonne règle, mais elle est respectée : la fiche compte "
         "deux informations, et il en reste au moins une quand une ligne est "
         "refusée. L'écart, lui, ne porte que sur une ligne."),
    ),
    bonne="a",
    level=2,
))


# Trois événements redoutés, dont un noté sur la panne de son bien
# support plutôt que sur sa conséquence pour la valeur métier.
EVENEMENTS = (
    ("Payer les fournisseurs", "I",
     "Des virements partent vers des IBAN modifiés", 3,
     "2,4 M€ détournés"),
    ("Approvisionner les magasins", "D",
     "Les entrepôts ne livrent plus pendant une semaine", 3,
     "tous les magasins"),
    ("Données des porteurs de carte", "C",
     "L'historique d'achat est publié", 3, "notification à la CNIL"),
)

PANNES = (
    ("Payer les fournisseurs", "D",
     "Le serveur qui dépose les virements tombe", 3,
     "un seul serveur en panne"),
    ("Approvisionner les magasins", "D",
     "Le serveur de gestion d'entrepôt tombe", 3,
     "un seul serveur en panne"),
    ("Gérer le personnel", "I",
     "La base de l'application de paie est corrompue", 3,
     "une seule base touchée"),
)


def _evenements(p):
    lignes, notes = [], []
    for i in range(3):
        vm, crit, desc, grav, justif = (PANNES if i == p["g"]
                                        else EVENEMENTS)[i]
        note = 1 if i == p["g"] else grav
        notes.append(grav)
        lignes.append("ER-%02d  %-28s %-5s %-50s G%d  (%s)"
                      % (i + 1, vm, crit, desc, note, justif))
    return {"tableau": "\n".join(lignes), "graves": notes}


BUG_GRAVITE = _diagnostic(debug_pattern(
    key="ebios_bug_gravite",
    name="Bug : la gravité des événements redoutés",
    sujet="Cette fiche",
    but="noter la gravité de trois événements redoutés, de G1 à G4",
    defaut="un événement est formulé et noté sur la panne de son bien "
           "support, pas sur sa conséquence pour la valeur métier",
    dims=(("g", 0, 2),),
    derive=_evenements,
    tpl="""# Fiche : événements redoutés (atelier 1)
ID     Valeur métier                Crit. Événement redouté                                  Gravité
@tableau@

Échelle = G1 gêne interne, G2 moins de 1 M€, G3 de 1 à 50 M€ ou national,
          G4 plus de 50 M€ ou survie de l'enseigne""",
    attendu=lambda p: ["ER-%02d : G%d" % (i + 1, g)
                       for i, g in enumerate(p["graves"])],
    obtenu=lambda p: ["ER-%02d : G%d" % (i + 1, 1 if i == p["g"] else g)
                      for i, g in enumerate(p["graves"])],
    diagnostics=(
        ("a", "L'événement noté G1 décrit la panne d'un bien support, et sa "
              "gravité a été jugée sur ce seul bien. Il fallait la juger sur "
              "ce que la panne coûte à la valeur métier.",
         "Exact. « Un seul serveur » ne dit rien des conséquences : sans lui, "
         "ce sont les virements, les livraisons ou la paie de tout le groupe "
         "qui s'arrêtent ou deviennent faux. Un événement redouté se "
         "formule et se note du point de vue métier."),
        ("b", "Une atteinte à la disponibilité ne dépasse jamais la gravité "
              "2.",
         "Non : un arrêt de plusieurs jours peut coûter des dizaines de "
         "millions d'euros. La gravité dépend des conséquences, pas du "
         "critère atteint."),
        ("c", "Le critère de l'événement noté G1 est mal choisi : c'est lui "
              "qui fixe la gravité.",
         "Non : le critère dit ce qui est atteint (disponibilité, intégrité "
         "ou confidentialité) ; il ne fixe pas la gravité, qui mesure les "
         "conséquences."),
        ("d", "Tous les événements d'une même fiche doivent avoir la même "
              "gravité.",
         "Non : chaque événement a ses propres conséquences, et donc sa "
         "propre gravité. Une fiche où tout est G3 serait suspecte."),
    ),
    bonne="a",
    level=3,
))


# Le risque initial, et le résiduel tel qu'il aurait dû être noté
# (vraisemblance baissée) puis tel qu'il l'a été (gravité baissée).
RESIDUELS = ((4, 3, 1, 2), (4, 4, 2, 2), (3, 4, 1, 1), (4, 2, 1, 3))


def _residuel(p):
    g, v, bonne_v, fausse_g = RESIDUELS[p["g"]]
    return {"gi": g, "vi": v, "vr": bonne_v, "gf": fausse_g}


def _ligne_niveau(p, g, v):
    avant = p["gi"] * p["vi"]
    return "Niveau : %d (%s) puis %d (%s)" % (avant, couleur(avant), g * v,
                                              couleur(g * v))


BUG_RESIDUEL = _diagnostic(debug_pattern(
    key="ebios_bug_residuel",
    name="Bug : le risque résiduel",
    sujet="Cette fiche",
    but="mesurer ce que trois mesures font gagner sur le scénario de fraude "
        "au virement",
    defaut="les mesures réduisent la vraisemblance, mais c'est la gravité "
           "qui a été baissée",
    dims=(("g", 0, 3),),
    derive=_residuel,
    tpl="""# Fiche : scénario SS-01 et son traitement
Scénario : un fraudeur entre par le VPN avec le compte d'un intervenant
           parti, crée un compte d'administration et modifie les IBAN
           d'un fichier de virement.
Risque initial  : Gravité @gi@, Vraisemblance @vi@
Mesure M-01     : imposer le MFA sur le VPN des prestataires
Mesure M-02     : fermer le compte d'un intervenant dès son départ
Mesure M-03     : envoyer les journaux du VPN au SOC, surveillé la nuit
Risque résiduel : Gravité @gf@, Vraisemblance @vi@
Niveau  = Gravité × Vraisemblance
Couleur = rouge si Niveau ≥ 9, orange si ≥ 6, jaune si ≥ 3, vert sinon""",
    attendu=lambda p: ["Gravité : %d puis %d" % (p["gi"], p["gi"]),
                       "Vraisemblance : %d puis %d" % (p["vi"], p["vr"]),
                       _ligne_niveau(p, p["gi"], p["vr"])],
    obtenu=lambda p: ["Gravité : %d puis %d" % (p["gi"], p["gf"]),
                      "Vraisemblance : %d puis %d" % (p["vi"], p["vi"]),
                      _ligne_niveau(p, p["gf"], p["vi"])],
    diagnostics=(
        ("a", "Les trois mesures rendent l'attaque plus difficile ou plus "
              "vite repérée : elles baissent la vraisemblance. Un virement "
              "détourné coûterait toujours autant : la gravité ne bouge pas.",
         "Exact. La gravité est celle de l'événement redouté : 2,4 M€ "
         "détournés restent 2,4 M€. Le MFA, la fermeture des comptes et la "
         "surveillance de nuit rendent seulement ce scénario moins probable. "
         "Seule une mesure qui limite les conséquences, comme un contrôle "
         "des IBAN par la banque, ferait baisser la gravité."),
        ("b", "Le niveau se calcule Gravité + Vraisemblance, pas Gravité × "
              "Vraisemblance.",
         "Non : les deux sorties utilisent le même produit. L'écart vient "
         "des notes elles-mêmes, pas du calcul."),
        ("c", "Une mesure de détection, comme M-03, ne compte pas dans le "
              "risque résiduel.",
         "Non : repérer l'attaque à temps l'empêche d'aboutir, et réduit "
         "donc aussi la vraisemblance. Et retirer M-03 ne ferait pas baisser "
         "la gravité."),
        ("d", "Le risque résiduel doit rester égal au risque initial tant que "
              "les mesures ne sont pas en place.",
         "Non : la fiche évalue justement le risque **après** mesures, pour "
         "décider de les engager. L'attendu montre d'ailleurs un niveau "
         "plus bas que l'initial."),
    ),
    bonne="a",
    level=4,
))


# --------------------------------------------------------------------------
# Questions de cours
# --------------------------------------------------------------------------

# Chaque entrée : énoncé, propositions, rang de la bonne, niveau,
# explication. La bonne est écrite en premier, puis déplacée par
# `_tourner`.
QUESTIONS = (
    ("Que produit l'atelier 1 d'EBIOS RM ?",
     ("Le cadrage : valeurs métier, biens supports, événements redoutés et "
      "socle de sécurité",
      "Les couples source de risque / objectif visé",
      "Les scénarios opérationnels, avec les modes opératoires techniques",
      "Le plan de traitement du risque et le risque résiduel"),
     0, 1,
     "EBIOS RM compte cinq ateliers : 1 le cadrage et le socle de "
     "sécurité, 2 les sources de risque, 3 les scénarios stratégiques, "
     "4 les scénarios opérationnels, 5 le traitement du risque."),

    ("Qui est le bon responsable de la valeur métier « Payer les "
     "fournisseurs » ?",
     ("Le directeur administratif et financier",
      "Le directeur des systèmes d'information",
      "Le responsable de la sécurité des systèmes d'information",
      "L'éditeur de l'ERP"),
     0, 2,
     "Le responsable d'une valeur métier est le rôle métier qui subit "
     "l'impact et arbitre le risque. La DSI et le RSSI gèrent les biens "
     "supports et conseillent ; ils ne décident pas pour le métier."),

    ("Pourquoi un compte d'administration de prestataire est-il un bien "
     "support à part entière ?",
     ("Les valeurs métier reposent sur lui, et c'est par lui que "
      "l'attaquant peut passer",
      "Parce qu'il appartient au prestataire et non à l'organisation",
      "Parce qu'un compte est une information à protéger pour elle-même",
      "Il ne l'est pas : seuls les serveurs et les applications sont des "
      "biens supports"),
     0, 3,
     "Un bien support est tout ce sur quoi reposent les valeurs métier : "
     "serveurs et applications, mais aussi personnes, prestataires, locaux "
     "et identités. Un compte d'administration du domaine porte presque "
     "toutes les valeurs métier à la fois."),

    ("Qu'est-ce qui distingue un scénario stratégique d'un scénario "
     "opérationnel ?",
     ("Le stratégique décrit à haut niveau le chemin d'une source de "
      "risque vers un événement redouté, souvent par l'écosystème ; "
      "l'opérationnel détaille le mode opératoire technique",
      "Le stratégique concerne la direction générale, l'opérationnel le "
      "SOC",
      "Le stratégique porte sur les trois ans à venir, l'opérationnel sur "
      "l'année en cours",
      "Le stratégique ne passe jamais par une partie prenante, "
      "l'opérationnel toujours"),
     0, 4,
     "L'atelier 3 bâtit les scénarios stratégiques : source de risque, "
     "partie prenante traversée, bien support visé, événement redouté. "
     "L'atelier 4 les décline en scénarios opérationnels, étape par étape, "
     "avec leur vraisemblance."),

    ("Quelle fonction est apparue dans le NIST CSF avec sa version 2.0 ?",
     ("GV Gouverner",
      "ID Identifier",
      "DE Détecter",
      "RC Rétablir"),
     0, 3,
     "La version 2.0 ajoute Gouverner aux cinq fonctions historiques : "
     "politiques, rôles et responsabilités, et risque lié aux fournisseurs "
     "(GV.SC). Un contrat de prestataire sans clause de sécurité relève "
     "donc de GV."),
)


def _question(rang, question, choices, answer, level, explanation):
    choices, answer = _tourner(choices, answer, rang)
    return qcm_pattern("ebios_q%02d" % rang, rang, question, choices, answer,
                       level, explanation)


QCM = tuple(_question(number + 1, *entree)
            for number, entree in enumerate(QUESTIONS))


PATTERNS = one_line_per_blank((BRIQUES, DIC, ECHELLE)) + (
    SROV, MENACE, ZONES, CRITICITE,
    PREDIRE_SROV, PREDIRE_ZONES, PREDIRE_CRITICITE, PREDIRE_AUDIT,
    BUG_VALEURS, BUG_MENACE, BUG_GRAVITE, BUG_RESIDUEL) + QCM

MODULE = Module(
    key="cyber_ebios",
    title="EBIOS RM",
    level=3,
    summary="L'analyse de risque du Groupement Alcyon selon EBIOS RM : "
            "valeurs métier et biens supports, critères D, I, C et échelle "
            "de gravité, socle NIST CSF 2.0 et ISO 27001, couples SR/OV, "
            "menace des parties prenantes, niveau de risque avant et après "
            "mesures.",
    keys=tuple(p.key for p in PATTERNS),
)
