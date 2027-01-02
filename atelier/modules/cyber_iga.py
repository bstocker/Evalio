"""Module « Habilitations : construire le modèle », du chapitre Cybersécurité.

L'atelier S4 de la formation, toujours sur le Groupement Alcyon : IAM, IGA
et PAM, les mots de la gouvernance des droits (droit, rôle métier,
propriétaire, compte orphelin) et leurs équivalents dans SailPoint
IdentityIQ, la construction des rôles métier, la séparation des tâches
de la commande au paiement, les quatre causes d'un conflit et les
exceptions.

Les exercices sont des **fiches d'analyse**, comme ceux des modules
`cyber_ebios`, `cyber_iam` et `cyber_sso`, dont ils reprennent les
outils :

- des **fiches de classement** (une ligne par menu) ;
- des **fiches de règles** : trouver les conflits, construire un rôle,
  juger une exception, repérer les comptes orphelins. Les comptes et les
  droits changent d'un tirage à l'autre ;
- des **prédictions** et des **diagnostics** sur ces mêmes fiches ;
- des **questions de cours**.

Les personnes, les droits et les demandes sont inventés pour l'exercice :
on ne reprend ni les données ni les solutions de l'atelier.
"""

from ..engine import Module, Pattern, debug_pattern, one_line_per_blank, \
    qcm_pattern
from .cyber_ebios import CLASSEMENT, _choisir, _classement, _diagnostic, \
    _predire, lecon
from .cyber_iam import PREDIRE, _menu
from .qcm_docker import _tourner


# --------------------------------------------------------------------------
# Fiches de classement
# --------------------------------------------------------------------------

# Les quatre mots de base de la gouvernance des droits.
NOTION = {
    "droit": "la plus petite permission que l'on attribue",
    "rôle métier": "la liste des droits nécessaires pour faire un métier",
    "propriétaire": "la personne du métier qui décide qui peut avoir le "
                    "droit, et en répond",
    "compte orphelin": "un compte qui a encore des droits, mais plus "
                       "personne derrière lui",
}

# Lignes A à D : un propriétaire, un droit, un compte orphelin, un rôle.
EXEMPLES = (
    ("La directrice financière, qui décide qui peut lancer un paiement",
     "SAP-COMMANDE-CREER, dans SAP",
     "Le compte z-reprise, resté actif après une migration, dont personne "
     "ne sait à qui il est",
     "Acheteur : SAP-COMMANDE-CREER, SAP-CONSULTATION"),
    ("La responsable des stocks, qui accepte ou refuse chaque demande de "
     "GRP-WMS-CHEF",
     "GRP-BANQUE, le groupe qui ouvre l'outil de la banque",
     "Le compte SAP de Hugo, parti en décembre, qui peut encore saisir des "
     "factures",
     "Préparateur : GRP-WMS, SAP-CONSULTATION"),
    ("Le responsable des serveurs, qui répond de GRP-ADMIN-SERVEURS",
     "L'action « approuver une commande » dans SAP",
     "Le compte svc-export, toujours actif, dont le projet et le chef de "
     "projet ont disparu",
     "Comptable fournisseurs : SAP-FACTURE-SAISIR, SAP-CONSULTATION"),
)

_BLANKS, _ROWS = _classement(NOTION)

VOCABULAIRE = Pattern(
    key="iga_vocabulaire",
    name="Droit, rôle, propriétaire",
    brief="Ranger quatre éléments : droit, rôle métier, propriétaire ou "
          "compte orphelin ?",
    why="Un droit sans propriétaire est un droit que personne ne refusera "
        "jamais.",
    lesson=lecon(
        *CLASSEMENT,
        "On attribue **un métier**, jamais une liste de droits : le rôle "
        "métier regroupe les droits, le propriétaire répond de chacun.",
        "Un compte orphelin ne se voit pas à la connexion : personne ne "
        "s'en sert au grand jour. Seule la comparaison des comptes avec "
        "les personnes le révèle.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(EXEMPLES, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : les mots des habilitations
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Notion de A : @a@
Notion de B : @b@
Notion de C : @c@
Notion de D : @d@""",
    blanks=_BLANKS,
    ref={"a": "c", "b": "a", "c": "d", "d": "b"},
    rows=_ROWS,
    level=1,
)


# Trois questions différentes : entrer, garder un droit, s'en servir en
# administrateur.
FAMILLE = {
    "IAM": "cette personne peut-elle entrer ? La question se pose à chaque "
           "connexion",
    "IGA": "a-t-elle encore raison d'avoir ce droit ? Avant, puis tous les "
           "six ou douze mois",
    "PAM": "que fait-elle avec un compte d'administration ? À chaque "
           "session sensible",
}

# Lignes A à C : de l'IGA, du PAM, de l'IAM.
OUTILS = (
    ("Chaque semestre, le responsable des achats relit les droits de ses "
     "acheteurs",
     "La session d'un administrateur sur le serveur de paie est "
     "enregistrée",
     "Keycloak refuse la connexion d'un compte verrouillé"),
    ("Avant d'ouvrir GRP-BANQUE, l'outil demande l'accord du propriétaire "
     "et cherche les cumuls",
     "Le mot de passe du compte root sort du coffre pour une heure, puis "
     "change",
     "Le portail demande un second facteur à la connexion"),
    ("Chaque nuit, l'outil relit les droits de SAP et signale un cumul "
     "interdit",
     "Un prestataire passe par le bastion pour administrer la base des "
     "stocks",
     "L'annuaire vérifie le mot de passe d'Emma à son arrivée le matin"),
)

_BLANKS, _ROWS = _classement(FAMILLE, lettres="abc")

PANORAMA = Pattern(
    key="iga_panorama",
    name="IAM, IGA, PAM",
    brief="Ranger trois situations : relèvent-elles de l'IAM, de l'IGA ou "
          "du PAM ?",
    why="L'IGA décide, l'IAM applique, le PAM surveille les comptes les "
        "plus dangereux.",
    lesson=lecon(
        *CLASSEMENT,
        "L'**IGA** ne remplace ni l'annuaire ni le fournisseur d'identité : "
        "il les lit, les compare aux règles et leur demande des "
        "corrections.",
        "Repères : Keycloak ou Entra ID pour l'IAM, SailPoint IdentityIQ "
        "pour l'IGA, un coffre et un bastion pour le PAM.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(OUTILS, ("ea", "eb", "ec")),
    tpl="""# Fiche : trois questions différentes
A : @ea@
B : @eb@
C : @ec@

Famille de A : @a@
Famille de B : @b@
Famille de C : @c@""",
    blanks=_BLANKS,
    ref={"a": "b", "b": "c", "c": "a"},
    rows=_ROWS,
    level=1,
)


# Les mots de SailPoint IdentityIQ, et ce qu'ils désignent.
SAILPOINT = {
    "Entitlement": "un droit, la plus petite permission attribuée",
    "Business role": "un rôle métier, que le responsable du métier valide",
    "Policy": "une règle de séparation des tâches",
    "Certification": "une revue des droits, signée par un responsable",
}

# Lignes A à D : une Policy, une Certification, un Entitlement, un
# Business role.
OBJETS = (
    ("Créer un fournisseur et le payer : interdit au même compte",
     "En juin, le responsable de l'entrepôt 02 confirme ou retire les "
     "droits de son équipe",
     "SAP-PAIEMENT-LANCER",
     "Acheteur"),
    ("Saisir une facture et lancer son paiement : jamais pour la même "
     "personne",
     "Chaque semestre, la directrice financière relit la liste de ceux qui "
     "peuvent payer",
     "GRP-WMS-ENCADREMENT",
     "Comptable fournisseurs"),
    ("Passer une commande et l'approuver soi-même : interdit",
     "Le responsable des achats relit, un par un, les droits de ses "
     "acheteurs",
     "SAP-RECEPTION",
     "Réceptionnaire"),
)

_BLANKS, _ROWS = _classement(SAILPOINT)

VOCABULAIRE_SAILPOINT = Pattern(
    key="iga_sailpoint",
    name="Les mots de SailPoint",
    brief="Pour chaque objet d'Alcyon, quel est son nom dans SailPoint "
          "IdentityIQ ?",
    why="Les mêmes idées portent d'autres noms d'un outil à l'autre : les "
        "connaître évite de croire à des notions nouvelles.",
    lesson=lecon(
        *CLASSEMENT,
        "IdentityIQ nomme aussi **Identity** une personne et tous ses "
        "comptes, **IT role** un rôle technique (le paquet de droits d'une "
        "application) et **Aggregation** la lecture des applications, "
        "chaque nuit.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(OBJETS, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : les mots de SailPoint IdentityIQ
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Nom de A : @a@
Nom de B : @b@
Nom de C : @c@
Nom de D : @d@""",
    blanks=_BLANKS,
    ref={"a": "c", "b": "d", "c": "a", "d": "b"},
    rows=_ROWS,
    level=2,
)


# Même symptôme, quatre causes : chacune a son signe et son remède.
CAUSE = {
    "compte orphelin": "plus personne derrière le compte : le fermer",
    "besoin réel": "l'activité s'arrête si l'on sépare : exception "
                   "encadrée",
    "rôle mal conçu": "le cumul est écrit dans le rôle : corriger le rôle",
    "droit accumulé": "un remplacement jamais refermé : retirer le droit",
}

# Lignes A à D : un rôle mal conçu, un compte orphelin, un droit
# accumulé, un besoin réel.
CONFLITS_CAS = (
    ("Les sept comptables ont tous le même conflit : leur rôle contient la "
     "saisie des factures et le paiement",
     "Le compte z-reprise cumule la création des fournisseurs et le "
     "paiement ; personne ne sait à qui il est",
     "Une acheteuse garde SAP-PAIEMENT-LANCER depuis un remplacement en "
     "trésorerie, l'été dernier",
     "Les deux trésoriers lancent et déposent les virements : séparés, ils "
     "ne pourraient plus payer pendant les congés"),
    ("Tous les responsables d'entrepôt cumulent commande et réception : le "
     "rôle leur donne les deux",
     "Le compte SAP de Lucas, parti en novembre, cumule encore la création "
     "des fournisseurs et les commandes",
     "Un préparateur a gardé SAP-COMMANDE-CREER après un renfort de Noël",
     "Le dépôt de nuit n'a qu'une personne par équipe : elle reçoit les "
     "livraisons et les contrôle"),
    ("Le rôle responsable des achats contient la commande, son "
     "approbation et la création des fournisseurs",
     "Le compte svc-import, sans projet ni responsable, cumule la création "
     "des fournisseurs et le paiement",
     "Un comptable a reçu SAP-FOURNISSEUR-CREER pour une reprise de "
     "données ; on ne le lui a jamais retiré",
     "L'équipe de la paie compte deux personnes : séparer leurs tâches "
     "arrêterait la paie à la première absence"),
)

_BLANKS, _ROWS = _classement(CAUSE)

CAUSES = Pattern(
    key="iga_causes",
    name="Même conflit, quatre causes",
    brief="Pour chaque conflit de séparation des tâches, quelle est sa "
          "cause ?",
    why="Le remède dépend de la cause : retirer un droit à une personne ne "
        "répare pas un rôle mal conçu.",
    lesson=lecon(
        *CLASSEMENT,
        "Les questions se posent **dans l'ordre** : y a-t-il encore "
        "quelqu'un derrière le compte ? L'activité s'arrête-t-elle si l'on "
        "sépare ? Tout le métier a-t-il le conflit ? Sinon, le droit s'est "
        "accumulé.",
        "Un compte sans titulaire se ferme en premier : une personne "
        "identifiée est joignable, un compte orphelin ne l'est pas.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(CONFLITS_CAS, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : d'où vient chaque conflit ?
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Cause de A : @a@
Cause de B : @b@
Cause de C : @c@
Cause de D : @d@""",
    blanks=_BLANKS,
    ref={"a": "c", "b": "a", "c": "d", "d": "b"},
    rows=_ROWS,
    level=3,
)


# --------------------------------------------------------------------------
# Fiches de règles
# --------------------------------------------------------------------------

# Séparation des tâches : quatre règles, des rôles, puis six comptes (uid,
# titulaire, rôle, droits hors rôle). Chaque tirage compte un conflit qui
# naît d'un droit hors rôle, un qui est écrit dans le rôle, un compte au
# titulaire parti ou inconnu, et un compte qui n'a qu'une moitié de règle.
FC, PL = "SAP-FOURNISSEUR-CREER", "SAP-PAIEMENT-LANCER"
CC, CA = "SAP-COMMANDE-CREER", "SAP-COMMANDE-APPROUVER"
FS, RE = "SAP-FACTURE-SAISIR", "SAP-RECEPTION"

REGLES_SOD = (("R1", FC, PL), ("R2", CC, CA), ("R3", CC, RE),
              ("R4", FS, PL))

ROLES = {
    "acheteur": (CC, FC),
    "comptable": (FS,),
    "tresorier": (PL,),
    "resp-achats": (CA, CC),
    "receptionnaire": (RE,),
}

COMPTES_SOD = (
    (("kroux", "présent", "acheteur", (PL,)),
     ("nblanc", "présent", "comptable", ()),
     ("tperrin", "présent", "tresorier", (FS,)),
     ("z-reprise", "inconnu", None, (FC, PL)),
     ("adurand", "parti", "acheteur", (RE,)),
     ("mleclerc", "présent", "resp-achats", ())),
    (("lgiraud", "présent", "receptionnaire", (CC,)),
     ("bmasson", "parti", "comptable", (PL,)),
     ("ocarre", "présent", "resp-achats", ()),
     ("svc-import", "inconnu", None, (CC, CA)),
     ("fdelmas", "présent", "acheteur", ()),
     ("pnoel", "présent", "tresorier", (FC,))),
    (("cmartin", "présent", "comptable", (PL,)),
     ("hvidal", "présent", "receptionnaire", ()),
     ("jbrun", "parti", "tresorier", (FC,)),
     ("evincent", "présent", "acheteur", (RE,)),
     ("z-test", "inconnu", None, (FS, PL)),
     ("ylambert", "présent", "resp-achats", ())),
)


def _droits(droits):
    return ", ".join(droits) if droits else "-"


def _sod(p):
    return {
        "regles": "\n".join("%s : %s + %s" % r for r in REGLES_SOD),
        "roles": "\n".join("%-15s %s" % (role, _droits(droits))
                           for role, droits in ROLES.items()),
        "tableau": "\n".join("%-11s %-9s %-15s %s"
                             % (uid, titulaire, role or "-", _droits(hors))
                             for uid, titulaire, role, hors
                             in COMPTES_SOD[p["cas"]]),
    }


# Quand une règle est enfreinte.
ENFREINTE = {
    "les deux droits de la règle":
        lambda a, b, droits: a in droits and b in droits,
    "l'un des deux droits au moins":
        lambda a, b, droits: a in droits or b in droits,
}

# Quels droits compter.
COMPTES_DROITS = {
    "ceux du rôle et ceux hors rôle":
        lambda role, hors: set(role) | set(hors),
    "ceux du rôle seulement": lambda role, hors: set(role),
    "ceux hors rôle seulement": lambda role, hors: set(hors),
}

# Quels comptes contrôler.
CONTROLES = {
    "tous, quel que soit leur titulaire": lambda titulaire: True,
    "ceux dont le titulaire est présent": lambda titulaire:
        titulaire == "présent",
}


def conflits(cas, enfreinte, compter, controler):
    lignes = []
    for uid, titulaire, role, hors in COMPTES_SOD[cas]:
        if not CONTROLES[controler](titulaire):
            continue
        droits = COMPTES_DROITS[compter](ROLES.get(role, ()), hors)
        regles = [nom for nom, a, b in REGLES_SOD
                  if ENFREINTE[enfreinte](a, b, droits)]
        lignes.append("%s : %s" % (uid, ", ".join(regles) or
                                   "aucun conflit"))
    return lignes


CONFLITS = Pattern(
    key="iga_conflits",
    name="Trouver les cumuls interdits",
    brief="Choisir les règles qui trouvent, compte par compte, chaque "
          "cumul interdit.",
    why="Aucune des deux étapes n'est interdite : c'est le cumul qui l'est.",
    lesson=lecon(
        "Une règle de séparation des tâches, c'est **deux droits**, une "
        "fraude derrière, et un niveau : critique ou élevé.",
        "Un droit compte d'où qu'il vienne : du rôle, ou d'un remplacement "
        "jamais refermé. Un compte compte quel que soit son titulaire : "
        "parti ou inconnu, il garde ses droits.",
        "Le contrôle se fait avant (la demande est bloquée) et après "
        "(la lecture des applications trouve le cumul) : il faut les "
        "deux.",
    ),
    dims=(("cas", 0, 2),),
    derive=_sod,
    tpl="""# Fiche : séparation des tâches dans SAP
Règles :
@regles@

Rôle            Droits du rôle
@roles@

Compte      Titulaire Rôle            Droits hors rôle
@tableau@

Une règle est enfreinte si le compte a : @c1@
Droits comptés : @c2@
Comptes contrôlés : @c3@
Résultat = les règles enfreintes par chaque compte contrôlé""",
    blanks={
        "c1": ("Règle enfreinte", _menu(ENFREINTE)),
        "c2": ("Droits comptés", _menu(COMPTES_DROITS)),
        "c3": ("Comptes contrôlés", _menu(CONTROLES)),
    },
    ref={"c1": "a", "c2": "a", "c3": "a"},
    rows=lambda p, get: conflits(p["cas"], get("c1")(p), get("c2")(p),
                                 get("c3")(p)),
    level=3,
)


# Rôles : un métier, ses titulaires, et pour chaque droit le nombre de
# personnes qui l'ont et son origine. Chaque tirage compte un droit tenu
# par tous, un par presque tous, un par la moitié, un par quelques-uns,
# un du socle et un du site.
METIERS = (
    ("réceptionnaire", 10,
     (("GRP-WMS", 10, "-"), ("SAP-RECEPTION", 9, "-"),
      ("GRP-M365", 10, "socle"), ("GRP-SITE-ENT05", 6, "site"),
      ("SAP-COMMANDE-CREER", 5, "-"), ("SAP-CONSULTATION", 2, "-"))),
    ("comptable fournisseurs", 8,
     (("SAP-FACTURE-SAISIR", 8, "-"), ("SAP-CONSULTATION", 7, "-"),
      ("GRP-INTRANET", 8, "socle"), ("GRP-SITE-SIEGE", 8, "site"),
      ("SAP-PAIEMENT-LANCER", 4, "-"), ("SAP-FOURNISSEUR-CREER", 1, "-"))),
    ("préparateur", 20,
     (("GRP-WMS", 20, "-"), ("GRP-WMS-INVENTAIRE", 17, "-"),
      ("GRP-M365", 20, "socle"), ("GRP-SITE-ENT02", 12, "site"),
      ("SAP-RECEPTION", 10, "-"), ("GRP-WMS-ENCADREMENT", 3, "-"))),
)


def _metier(p):
    metier, effectif, droits = METIERS[p["cas"]]
    return {"metier": metier, "effectif": effectif,
            "tableau": "\n".join("%-22s %-11d %s" % d for d in droits)}


# Seuil d'entrée dans le rôle, en part des titulaires du métier.
SEUIL = {"80 %": 80, "50 %": 50, "100 %": 100}

# Ce que deviennent les droits du socle et du site.
SOCLE = {
    "hors du rôle : ils sont déjà donnés à tous": True,
    "traités comme les autres droits": False,
}

# Ce que deviennent les droits sous le seuil.
SOUS_SEUIL = {
    "à part, avec une date de fin": "à part, avec une date de fin",
    "retirés à tous": "retiré à tous",
    "ajoutés au rôle malgré tout": "dans le rôle",
}


def role(cas, seuil, socle, sous_seuil):
    _metier, effectif, droits = METIERS[cas]
    lignes = []
    for droit, titulaires, origine in droits:
        if SOCLE[socle] and origine != "-":
            place = "hors du rôle (%s)" % origine
        elif titulaires * 100 >= SEUIL[seuil] * effectif:
            place = "dans le rôle"
        else:
            place = SOUS_SEUIL[sous_seuil]
        lignes.append("%s : %s" % (droit, place))
    return lignes


ROLE = Pattern(
    key="iga_roles",
    name="Écrire un rôle métier",
    brief="Choisir les règles qui tirent le rôle d'un métier des droits "
          "que ses titulaires ont aujourd'hui.",
    why="Le bon rôle est celui que le responsable du métier reconnaît en "
        "le lisant : ni trop large, ni trop fin.",
    lesson=lecon(
        "La méthode : **presque tous l'ont ?** Il entre dans le rôle. "
        "**Seuls quelques-uns l'ont ?** Ce n'est sans doute pas le métier : "
        "le droit reste à part, avec une date de fin.",
        "Le site n'est pas un rôle mais un **attribut** : « entrepôt 05 » "
        "donne son groupe à tout le monde, quel que soit le métier. Le "
        "socle, lui, va à tous les salariés.",
        "Un pourcentage repère un droit habituel ; il ne dit pas s'il est "
        "légitime. L'informatique apporte les faits, le métier décide.",
    ),
    dims=(("cas", 0, 2),),
    derive=_metier,
    tpl="""# Fiche : le rôle « @metier@ », tiré des droits réels
Titulaires du métier : @effectif@

Droit                  Titulaires  Origine
@tableau@

Un droit entre dans le rôle s'il est tenu par au moins @t1@ des titulaires
Droits du socle et du site : @t2@
Droits sous le seuil : @t3@
Résultat = la place de chaque droit""",
    blanks={
        "t1": ("Seuil", _menu(SEUIL)),
        "t2": ("Socle et site", _menu(SOCLE)),
        "t3": ("Sous le seuil", _menu(SOUS_SEUIL)),
    },
    ref={"t1": "a", "t2": "a", "t3": "a"},
    rows=lambda p, get: role(p["cas"], get("t1")(p), get("t2")(p),
                             get("t3")(p)),
    level=3,
)


# Exceptions : six demandes (référence, règle, bénéficiaires, motif,
# contrôle compensatoire, approbateur, durée en mois). Chaque tirage
# compte une demande valable, puis une qui pèche par son motif, une par
# son contrôle, une par son approbateur, une trop longue et une sans
# date de fin.
EXCEPTIONS = (
    (("EXC-01", "R6", ("ilefort", "spetit"), "arrêt", "double signature",
      "cmoreau", 12),
     ("EXC-02", "R4", ("jcaron",), "confort", "relecture mensuelle",
      "cmoreau", 6),
     ("EXC-03", "R1", ("tperrin",), "arrêt", "rappel des règles",
      "cmoreau", 6),
     ("EXC-04", "R6", ("ilefort", "spetit"), "arrêt", "double signature",
      "ilefort", 12),
     ("EXC-05", "R3", ("hlemaire",), "arrêt", "relecture mensuelle",
      "oprigent", 18),
     ("EXC-06", "R2", ("mleclerc",), "arrêt", "double signature",
      "cmoreau", None)),
    (("EXC-11", "R3", ("dleroy",), "arrêt", "relecture mensuelle",
      "dleroy", 6),
     ("EXC-12", "R6", ("aroche", "mbailly"), "arrêt", "double signature",
      "nfabre", None),
     ("EXC-13", "R4", ("gmichel",), "arrêt", "rappel des règles",
      "nfabre", 12),
     ("EXC-14", "R1", ("cpons",), "arrêt", "double signature", "nfabre",
      9),
     ("EXC-15", "R2", ("lsimon",), "confort", "double signature",
      "nfabre", 3),
     ("EXC-16", "R3", ("thenry",), "arrêt", "relecture mensuelle",
      "rguillot", 24)),
    (("EXC-21", "R4", ("vperez",), "arrêt", "relecture mensuelle",
      "bclement", 15),
     ("EXC-22", "R6", ("kmorel", "ajoly"), "arrêt", "double signature",
      "ajoly", 12),
     ("EXC-23", "R2", ("srenaud",), "arrêt", "relecture mensuelle",
      "bclement", 12),
     ("EXC-24", "R1", ("pcolin",), "confort", "relecture mensuelle",
      "bclement", 6),
     ("EXC-25", "R3", ("mgarcia",), "arrêt", "double signature",
      "bclement", None),
     ("EXC-26", "R4", ("lbonnet",), "arrêt", "rappel des règles",
      "bclement", 6)),
)


def _duree(mois):
    return "%d mois" % mois if mois else "(aucune)"


def _exceptions(p):
    return {"tableau": "\n".join(
        "%-7s %-5s %-16s %-8s %-20s %-9s %s"
        % (ref, regle, ", ".join(qui), motif, controle, approbateur,
           _duree(mois))
        for ref, regle, qui, motif, controle, approbateur, mois
        in EXCEPTIONS[p["cas"]])}


# Critère 1 : le motif.
MOTIF = {
    "l'activité s'arrête si l'on sépare": lambda m: m == "arrêt",
    "tout motif écrit": lambda m: True,
}

# Critère 2 : le contrôle compensatoire.
CONTROLE = {
    "un contrôle qui bloque la fraude malgré tout": lambda c:
        c in ("double signature", "relecture mensuelle"),
    "tout contrôle écrit, même un simple rappel": lambda c: True,
}

# Critère 3 : l'approbateur.
APPROBATEUR = {
    "une personne qui n'en bénéficie pas": lambda a, qui: a not in qui,
    "n'importe quel responsable": lambda a, qui: True,
}

# Critère 4 : la durée.
DUREE = {
    "un an au plus": lambda mois: mois is not None and mois <= 12,
    "deux ans au plus": lambda mois: mois is not None and mois <= 24,
    "facultative": lambda mois: True,
}


def decisions(cas, motif, controle, approbateur, duree):
    lignes = []
    for ref, _regle, qui, m, c, a, mois in EXCEPTIONS[cas]:
        if not MOTIF[motif](m):
            decision = "refusée (motif)"
        elif not CONTROLE[controle](c):
            decision = "refusée (contrôle)"
        elif not APPROBATEUR[approbateur](a, qui):
            decision = "refusée (approbateur)"
        elif not DUREE[duree](mois):
            decision = "refusée (durée)"
        else:
            decision = "acceptée"
        lignes.append("%s : %s" % (ref, decision))
    return lignes


EXCEPTION = Pattern(
    key="iga_exceptions",
    name="Juger une exception",
    brief="Choisir les critères qui n'acceptent que les exceptions à la "
          "séparation des tâches vraiment encadrées.",
    why="Sans date de fin, une exception devient la règle.",
    lesson=lecon(
        "Une exception valable contient quatre choses : un **motif** (sans "
        "elle, l'activité s'arrête ; le confort ne suffit pas), une "
        "**compensation**, un **responsable** et une **date de fin**.",
        "La compensation doit bloquer la fraude malgré le cumul : double "
        "signature, relecture. Un rappel des règles ne bloque rien.",
        "Le responsable signe sans en profiter. La date de fin tombe dans "
        "l'année : ensuite, on se repose la question.",
    ),
    dims=(("cas", 0, 2),),
    derive=_exceptions,
    tpl="""# Fiche : demandes d'exception à la séparation des tâches
Motif : arrêt = l'activité s'arrête si l'on sépare ; confort = plus simple

Demande Règle Bénéficiaires    Motif    Contrôle             Approuvée Durée
@tableau@

Critère 1 : motif accepté = @x1@
Critère 2 : contrôle accepté = @x2@
Critère 3 : approbateur = @x3@
Critère 4 : durée = @x4@
Résultat = le premier critère manqué, ou acceptée""",
    blanks={
        "x1": ("Critère 1", _menu(MOTIF)),
        "x2": ("Critère 2", _menu(CONTROLE)),
        "x3": ("Critère 3", _menu(APPROBATEUR)),
        "x4": ("Critère 4", _menu(DUREE)),
    },
    ref={"x1": "a", "x2": "a", "x3": "a", "x4": "a"},
    rows=lambda p, get: decisions(p["cas"], get("x1")(p), get("x2")(p),
                                  get("x3")(p), get("x4")(p)),
    level=4,
)


# Comptes orphelins : les présents, les partis, puis les comptes de trois
# applications. Chaque tirage compte un compte sans titulaire hors de
# l'annuaire, et des partis dans l'annuaire et dans SAP : trois comptes
# à fermer.
ORPHELINS = (
    (("kroux", "nblanc", "tperrin"), ("hmarais", "lfaure"),
     (("annuaire", "kroux", "kroux"), ("annuaire", "hmarais", "hmarais"),
      ("SAP", "kroux", "kroux"), ("SAP", "lfaure", "lfaure"),
      ("SAP", "z-reprise", None), ("WMS", "tperrin", "tperrin"))),
    (("lgiraud", "ocarre", "fdelmas"), ("bmasson", "rpoirier"),
     (("annuaire", "lgiraud", "lgiraud"),
      ("annuaire", "rpoirier", "rpoirier"),
      ("WMS", "svc-inventaire", None), ("SAP", "ocarre", "ocarre"),
      ("SAP", "bmasson", "bmasson"), ("WMS", "fdelmas", "fdelmas"))),
    (("cmartin", "hvidal", "evincent"), ("jbrun", "aperret"),
     (("SAP", "cmartin", "cmartin"), ("SAP", "jbrun", "jbrun"),
      ("annuaire", "hvidal", "hvidal"), ("annuaire", "aperret", "aperret"),
      ("SAP", "z-test", None), ("WMS", "evincent", "evincent"))),
)


def _orphelins(p):
    presents, partis, comptes = ORPHELINS[p["cas"]]
    return {"presents": ", ".join(presents), "partis": ", ".join(partis),
            "tableau": "\n".join("%-12s %-16s %s"
                                 % (appli, compte, titulaire or "(aucun)")
                                 for appli, compte, titulaire in comptes)}


# Quelles applications lire.
LECTURE = {
    "toutes, SAP et WMS compris": lambda appli: True,
    "l'annuaire seulement": lambda appli: appli == "annuaire",
}

# Quels titulaires font un orphelin.
ORPHELIN = {
    "parti ou inconnu": ("inconnu", "parti"),
    "parti": ("parti",),
    "inconnu": ("inconnu",),
}

# Dans quel ordre fermer.
ORDRE = {
    "titulaire inconnu d'abord, puis parti": ("inconnu", "parti"),
    "titulaire parti d'abord, puis inconnu": ("parti", "inconnu"),
}


def fermetures(cas, lecture, orphelin, ordre):
    _presents, partis, comptes = ORPHELINS[cas]
    trouves = []
    for appli, compte, titulaire in comptes:
        etat = "inconnu" if titulaire is None else \
            "parti" if titulaire in partis else "présent"
        if LECTURE[lecture](appli) and etat in ORPHELIN[orphelin]:
            trouves.append((appli, compte, etat))
    trouves.sort(key=lambda t: ORDRE[ordre].index(t[2]))
    return ["%d. %s %s (titulaire %s)" % (rang, appli, compte, etat)
            for rang, (appli, compte, etat) in enumerate(trouves, 1)]


ORPHELINS_FICHE = Pattern(
    key="iga_orphelins",
    name="Les comptes orphelins",
    brief="Choisir les règles qui trouvent les comptes orphelins de toutes "
          "les applications, et l'ordre où les fermer.",
    why="Le départ coupe l'annuaire ; une application qui garde ses propres "
        "comptes, personne n'y pense.",
    lesson=lecon(
        "Un compte orphelin a encore des droits, mais plus personne "
        "derrière lui : son titulaire est **parti**, ou **inconnu**.",
        "Il faut lire **toutes** les applications : celle qui n'est pas "
        "raccordée à l'annuaire garde les comptes des partis.",
        "On ferme d'abord le compte dont personne ne sait à qui il est : "
        "une personne partie s'identifie, un compte inconnu, non.",
    ),
    dims=(("cas", 0, 2),),
    derive=_orphelins,
    tpl="""# Fiche : recherche des comptes orphelins
Présents : @presents@
Partis   : @partis@

Application  Compte           Titulaire
@tableau@

Applications lues : @o1@
Orphelin si le titulaire est : @o2@
Ordre de fermeture : @o3@, dans l'ordre du tableau
Résultat = les comptes à fermer, dans l'ordre""",
    blanks={
        "o1": ("Applications lues", _menu(LECTURE)),
        "o2": ("Orphelin", _menu(ORPHELIN)),
        "o3": ("Ordre de fermeture", _menu(ORDRE)),
    },
    ref={"o1": "a", "o2": "a", "o3": "a"},
    rows=lambda p, get: fermetures(p["cas"], get("o1")(p), get("o2")(p),
                                   get("o3")(p)),
    level=2,
)


# --------------------------------------------------------------------------
# Prédictions
# --------------------------------------------------------------------------

PREDIRE_CONFLITS = _predire(
    CONFLITS,
    key="iga_predire_conflits",
    name="Prédire : les cumuls interdits",
    why="Les droits du rôle, plus ceux hors rôle, comparés à chaque règle.",
    level=3,
    output_format=("compte : Rn, Rn, ou aucun conflit",) * 6,
    rappel=PREDIRE,
)

PREDIRE_ROLE = _predire(
    ROLE,
    key="iga_predire_roles",
    name="Prédire : le rôle métier",
    why="Le socle et le site d'abord, puis le seuil.",
    level=3,
    output_format=("DROIT : sa place",) * 6,
    rappel=PREDIRE,
)

PREDIRE_EXCEPTION = _predire(
    EXCEPTION,
    key="iga_predire_exceptions",
    name="Prédire : les exceptions",
    why="Les critères s'appliquent dans l'ordre : le premier manqué "
        "l'emporte.",
    level=4,
    output_format=("EXC-XX : acceptée, ou refusée (critère)",) * 6,
    rappel=PREDIRE,
)

PREDIRE_ORPHELINS = _predire(
    ORPHELINS_FICHE,
    key="iga_predire_orphelins",
    name="Prédire : les comptes à fermer",
    why="Toutes les applications, puis l'ordre de fermeture.",
    level=2,
    output_format=("N. application compte (titulaire XXXX)",) * 3,
    rappel=PREDIRE,
)


# --------------------------------------------------------------------------
# Diagnostics
# --------------------------------------------------------------------------

# Cumul ou étape : chaque tirage compte des comptes qui n'ont qu'un des
# deux droits d'une règle.
DROITS_SOD = (
    (("ilefort", (PL,)), ("kroux", (CC, FC, PL)), ("nblanc", (FS,)),
     ("mleclerc", (CA, CC))),
    (("pnoel", (PL, FS)), ("fdelmas", (CC,)), ("ocarre", (CA,)),
     ("lgiraud", (RE, CC))),
    (("cmartin", (FS,)), ("evincent", (CC, RE)), ("jbrun", (FC,)),
     ("hvidal", (RE,))),
)


def _droits_sod(p):
    return {"regles": "\n".join("%s : %s + %s" % r for r in REGLES_SOD),
            "tableau": "\n".join("%-10s %s" % (uid, ", ".join(droits))
                                 for uid, droits in DROITS_SOD[p["cas"]])}


def _cumuls(cas, cumul):
    lignes = []
    for uid, droits in DROITS_SOD[cas]:
        if cumul:
            regles = [nom for nom, a, b in REGLES_SOD
                      if a in droits and b in droits]
        else:
            regles = [nom for nom, a, b in REGLES_SOD
                      if a in droits or b in droits]
        lignes.append("%s : %s" % (uid, ", ".join(regles) or
                                   "aucun conflit"))
    return lignes


BUG_SOD = _diagnostic(debug_pattern(
    key="iga_bug_sod",
    name="Bug : les conflits signalés",
    sujet="Cette fiche",
    but="signaler chaque compte qui peut, seul, mener une fraude de la "
        "commande au paiement",
    defaut="la fiche signale un conflit dès qu'un compte a l'un des deux "
           "droits d'une règle",
    dims=(("cas", 0, 2),),
    derive=_droits_sod,
    tpl="""# Fiche : séparation des tâches dans SAP
Règles :
@regles@

Compte     Droits
@tableau@

Conflit = le compte a l'un des droits de la règle
Résultat = les règles en conflit pour chaque compte""",
    attendu=lambda p: _cumuls(p["cas"], True),
    obtenu=lambda p: _cumuls(p["cas"], False),
    diagnostics=(
        ("a", "La fiche signale un conflit dès qu'un compte a un seul des "
              "deux droits : elle interdit l'étape, pas le cumul.",
         "Exact. Aucune étape n'est interdite : une trésorière doit pouvoir "
         "payer. Le conflit naît quand le **même** compte a les deux "
         "droits de la règle. Une règle qui sonne pour chaque étape noie "
         "les vrais cumuls dans les alertes."),
        ("b", "Il faudrait une règle entre toutes les paires d'étapes de la "
              "chaîne.",
         "Non : chaque alerte doit être traitée par quelqu'un. Trop de "
         "règles, trop d'alertes, et plus personne ne les lit. Une règle "
         "s'appuie sur une fraude précise."),
        ("c", "SAP-CONSULTATION devrait entrer dans les règles.",
         "Non : regarder ne crée jamais de conflit. Et l'écart porte sur "
         "des comptes signalés à tort, pas sur des comptes oubliés."),
        ("d", "La fiche devrait ne compter que les droits venus des rôles.",
         "Non : un droit hors rôle, reste d'un remplacement, crée autant de "
         "risque qu'un autre. Et la fiche ne distingue pas l'origine des "
         "droits."),
    ),
    bonne="a",
    level=3,
))


# Remèdes : chaque tirage compte un conflit écrit dans le rôle, sans
# besoin réel, d'une personne présente.
CAS_REMEDES = (
    (("C-1", "R5", 6, "présent", False, True),
     ("C-2", "R1", 1, "inconnu", False, False),
     ("C-3", "R4", 1, "présent", False, False),
     ("C-4", "R6", 2, "présent", True, True)),
    (("C-1", "R3", 4, "présent", False, True),
     ("C-2", "R5", 1, "parti", False, True),
     ("C-3", "R1", 1, "présent", False, False),
     ("C-4", "R3", 1, "présent", True, False)),
    (("C-1", "R2", 1, "présent", False, True),
     ("C-2", "R6", 2, "présent", True, True),
     ("C-3", "R4", 1, "inconnu", False, False),
     ("C-4", "R4", 3, "présent", False, True)),
)


def _oui(valeur):
    return "oui" if valeur else "non"


def _cas_remedes(p):
    return {"tableau": "\n".join(
        "%-4s %-7s %-8d %-10s %-10s %s"
        % (ref, regle, n, titulaire, _oui(besoin), _oui(dans_role))
        for ref, regle, n, titulaire, besoin, dans_role
        in CAS_REMEDES[p["cas"]])}


def _remedes(cas, question_role):
    lignes = []
    for ref, _regle, _n, titulaire, besoin, dans_role in CAS_REMEDES[cas]:
        if titulaire != "présent":
            remede = "fermer le compte"
        elif besoin:
            remede = "exception encadrée"
        elif question_role and dans_role:
            remede = "corriger le rôle"
        else:
            remede = "retirer le droit à la personne"
        lignes.append("%s : %s" % (ref, remede))
    return lignes


BUG_REMEDE = _diagnostic(debug_pattern(
    key="iga_bug_remedes",
    name="Bug : le remède de chaque conflit",
    sujet="Cette fiche",
    but="choisir pour chaque conflit le remède qui le fait disparaître "
        "pour de bon, sans arrêter le métier",
    defaut="il manque la question du rôle : un cumul écrit dans le rôle "
           "reçoit le remède d'un droit accumulé",
    dims=(("cas", 0, 2),),
    derive=_cas_remedes,
    tpl="""# Fiche : remède de chaque conflit
Cas  Règle   Comptes  Titulaire  Séparer    Cumul écrit
                                 arrête     dans le rôle
                                 l'activité
@tableau@

Question 1 : titulaire parti ou inconnu ?   oui → fermer le compte
Question 2 : séparer arrête l'activité ?    oui → exception encadrée
Sinon : retirer le droit à la personne""",
    attendu=lambda p: _remedes(p["cas"], True),
    obtenu=lambda p: _remedes(p["cas"], False),
    diagnostics=(
        ("a", "Il manque une question : le cumul est-il écrit dans le "
              "rôle ? Un rôle mal conçu reçoit le remède d'un droit "
              "accumulé.",
         "Exact. Retirer le droit à chaque personne ne répare pas le rôle : "
         "la prochaine arrivée recevra le même conflit avec son rôle. Il "
         "faut corriger le rôle, une fois pour tout le métier."),
        ("b", "Il faudrait accorder une exception aux comptes dont le rôle "
              "porte le cumul.",
         "Non : une exception exige que l'activité s'arrête si l'on "
         "sépare, ce qui n'est pas le cas ici. Et une exception pour tout "
         "un métier est un rôle à corriger."),
        ("c", "La question 2 devrait venir avant la question 1.",
         "Non : un compte sans titulaire se ferme d'abord, quel que soit le "
         "besoin. Et l'écart ne porte pas sur un compte orphelin."),
        ("d", "Il faudrait fermer les comptes de tous les cas en conflit.",
         "Non : ces personnes sont présentes et font leur métier. Fermer "
         "leurs comptes arrêterait le travail sans corriger la cause."),
    ),
    bonne="a",
    level=4,
))


# « Comme Paul » : chaque tirage compte un collègue qui a gardé un droit
# d'un remplacement, et qui travaille sur un autre site.
SOCLE_GROUPES = ("GRP-INTRANET", "GRP-M365")

COPIES = (
    ("Léa Garnier", "acheteur", "ENT-02", "pnoel",
     ("GRP-INTRANET", "GRP-M365", "GRP-SITE-ENT05", CC, FC, PL)),
    ("Yanis Roux", "comptable", "SIEGE", "cmartin",
     ("GRP-INTRANET", "GRP-M365", "GRP-SITE-ENT02", FS, CC)),
    ("Inès Petit", "receptionnaire", "ENT-05", "hvidal",
     ("GRP-INTRANET", "GRP-M365", "GRP-SITE-ENT02", RE, CC)),
)


def _groupe_site(site):
    """ENT-02 -> GRP-SITE-ENT02 : le site donne son groupe à tous."""
    return "GRP-SITE-" + site.replace("-", "")


def _copie(p):
    nom, metier, site, collegue, droits = COPIES[p["cas"]]
    return {"nom": nom, "metier": metier, "site": site,
            "groupe_site": _groupe_site(site),
            "collegue": collegue, "droits": ", ".join(droits),
            "role": ", ".join(ROLES[metier]),
            "socle": ", ".join(SOCLE_GROUPES)}


def _droits_arrivee(cas, copier):
    _nom, metier, site, _collegue, droits = COPIES[cas]
    if copier:
        return sorted(droits)
    return sorted(SOCLE_GROUPES + ROLES[metier] + (_groupe_site(site),))


BUG_COPIE = _diagnostic(debug_pattern(
    key="iga_bug_copie",
    name="Bug : les droits d'une arrivée",
    sujet="Cette fiche",
    but="donner à une personne qui arrive exactement les droits de son "
        "métier et de son site",
    defaut="la fiche recopie les droits d'un collègue, avec ses restes de "
           "remplacement et son site",
    dims=(("cas", 0, 2),),
    derive=_copie,
    tpl="""# Fiche : une arrivée, @nom@ (rôle @metier@, site @site@)
Socle (tout salarié) : @socle@
Rôle @metier@ : @role@
Site @site@ : @groupe_site@
Collègue désigné par le manager : @collegue@
Droits actuels de @collegue@ : @droits@

Droits de l'arrivée = les droits actuels du collègue désigné
Résultat = les droits de l'arrivée, dans l'ordre alphabétique""",
    attendu=lambda p: _droits_arrivee(p["cas"], False),
    obtenu=lambda p: _droits_arrivee(p["cas"], True),
    diagnostics=(
        ("a", "La fiche recopie les droits d'un collègue : l'arrivée hérite "
              "de ses restes de remplacement et de son site.",
         "Exact. « Comme Paul » recopie aussi les erreurs de Paul. On "
         "attribue un métier, jamais une liste de droits : socle, rôle du "
         "métier, groupe du site de l'arrivée."),
        ("b", "Le manager a mal choisi : il fallait désigner le collègue le "
              "plus ancien.",
         "Non : plus un collègue est ancien, plus il a accumulé de droits. "
         "Aucun collègue n'est un modèle sûr."),
        ("c", "Il faudrait un rôle « acheteur de l'entrepôt 02 » pour chaque "
              "site.",
         "Non : le métier est le même partout. Le site est un attribut, qui "
         "donne déjà le bon groupe ; un rôle par site multiplierait les "
         "rôles."),
        ("d", "Il faudrait ajouter aussi les droits du manager.",
         "Non : le manager a les droits de son propre métier. L'arrivée en "
         "recevrait encore plus qu'aujourd'hui."),
    ),
    bonne="a",
    level=2,
))


# Propriétaires : chaque tirage compte des droits dont l'utilisateur
# principal n'est pas celui qui répond du risque.
PROPRIETAIRES = (
    ((PL, "ilefort, trésorière", "cmoreau, directrice financière"),
     (FC, "kroux, acheteur", "pgarnier, responsable du référentiel"),
     ("GRP-WMS-ENCADREMENT", "oprigent, responsable d'entrepôt",
      "oprigent, responsable d'entrepôt"),
     ("GRP-ADMIN-SERVEURS", "tlegrand, administrateur",
      "jroussel, responsable des serveurs")),
    ((FS, "nblanc, comptable", "cmoreau, directrice financière"),
     ("GRP-BANQUE", "spetit, trésorière", "cmoreau, directrice financière"),
     (CA, "mleclerc, responsable des achats",
      "mleclerc, responsable des achats"),
     (RE, "lgiraud, réceptionnaire", "hcarpentier, responsable d'entrepôt")),
    ((CC, "fdelmas, acheteur", "mleclerc, responsable des achats"),
     ("GRP-WMS", "hvidal, préparateur", "hcarpentier, responsable "
      "d'entrepôt"),
     ("GRP-ADMIN-SERVEURS", "jroussel, responsable des serveurs",
      "jroussel, responsable des serveurs"),
     (PL, "pnoel, trésorier", "cmoreau, directrice financière")),
)


def _proprietaires(p):
    return {"tableau": "\n\n".join(
        "%s\n  utilisé surtout par     : %s\n  répond en cas de fraude : %s"
        % ligne for ligne in PROPRIETAIRES[p["cas"]])}


def _nommes(cas, utilisateur):
    return ["%s : %s" % (droit, (qui if utilisateur else repond)
                         .split(",")[0])
            for droit, qui, repond in PROPRIETAIRES[cas]]


BUG_PROPRIETAIRE = _diagnostic(debug_pattern(
    key="iga_bug_proprietaires",
    name="Bug : un propriétaire pour chaque droit",
    sujet="Cette fiche",
    but="nommer pour chaque droit le propriétaire qui décidera qui peut "
        "l'avoir",
    defaut="la fiche nomme celui qui utilise le plus le droit, au lieu de "
           "celui qui répond du risque",
    dims=(("cas", 0, 2),),
    derive=_proprietaires,
    tpl="""# Fiche : propriétaires des droits
@tableau@

Propriétaire = la personne qui utilise le plus le droit
Résultat = le propriétaire de chaque droit""",
    attendu=lambda p: _nommes(p["cas"], False),
    obtenu=lambda p: _nommes(p["cas"], True),
    diagnostics=(
        ("a", "La fiche nomme propriétaire celui qui utilise le droit : il "
              "déciderait de ses propres accès.",
         "Exact. La question qui tranche : « si ce droit sert à frauder, "
         "qui devra s'expliquer ? » Une trésorière propriétaire du "
         "paiement s'autoriserait elle-même. Le propriétaire répond du "
         "risque, sans être juge et partie."),
        ("b", "Il faudrait nommer l'administrateur de l'application.",
         "Non : l'informatique sait qui a quoi, pas ce dont le métier a "
         "besoin. Propriétaire, elle dirait oui à tout."),
        ("c", "Il faudrait un seul propriétaire pour tous les droits d'une "
              "application.",
         "Non : la même personne ne répond pas de l'argent qui sort, des "
         "stocks et des serveurs. Chaque droit a son propriétaire."),
        ("d", "L'utilisateur principal convient, à condition d'avoir un "
              "suppléant.",
         "Un suppléant est utile, mais il ne règle rien ici : le "
         "propriétaire déciderait toujours de ses propres accès."),
    ),
    bonne="a",
    level=3,
))


# --------------------------------------------------------------------------
# Questions de cours
# --------------------------------------------------------------------------

# Chaque entrée : énoncé, propositions, rang de la bonne, niveau,
# explication. La bonne est écrite en premier, puis déplacée par
# `_tourner`.
QUESTIONS = (
    ("À quelle question l'IGA répond-elle ?",
     ("Cette personne a-t-elle encore raison d'avoir ce droit ?",
      "Cette personne peut-elle se connecter ce matin ?",
      "Que fait cet administrateur pendant sa session ?",
      "Ce mot de passe est-il assez long ?"),
     0, 1,
     "L'IGA gouverne les droits : qui a accès à quoi, pourquoi, avec "
     "l'accord de qui, et le prouver. La connexion relève de l'IAM, la "
     "session d'administration du PAM."),

    ("Deux rôles ont exactement les mêmes droits, mais l'un pour "
     "l'entrepôt 02, l'autre pour l'entrepôt 05. Que faire ?",
     ("Un seul rôle, et le site comme attribut",
      "Garder les deux : chaque site a son responsable",
      "Un rôle par personne, pour être précis",
      "Supprimer les deux et donner les droits à la demande"),
     0, 2,
     "Le métier est le même : un seul rôle. Le site est un attribut, qui "
     "donne déjà son groupe à tout le monde. Un rôle par site ou par "
     "personne donne vite plus de rôles que de salariés, et personne ne "
     "sait lequel demander."),

    ("Sur quoi une bonne règle de séparation des tâches s'appuie-t-elle ?",
     ("Une fraude précise, que deux droits réunis rendent possible",
      "Toutes les paires d'étapes de la chaîne, par prudence",
      "Le nombre d'utilisateurs de chaque droit",
      "La liste des droits jugés dangereux, chacun pris seul"),
     0, 3,
     "Une règle, c'est deux droits et l'histoire d'une fraude : créer un "
     "faux fournisseur et le payer, approuver sa propre commande. Aucune "
     "étape n'est interdite seule. Écrire une règle pour chaque paire "
     "noierait les vraies alertes."),

    ("La chaîne de la commande au paiement compte sept étapes, soit 21 "
     "paires possibles. Pourquoi n'écrire que quelques règles ?",
     ("Parce que chaque alerte doit être traitée par quelqu'un : trop "
      "d'alertes, et plus personne ne les lit",
      "Parce que SAP n'accepte qu'un petit nombre de règles",
      "Parce que les autres paires sont couvertes par le mot de passe",
      "Parce que les règles ne s'appliquent qu'aux comptes à privilèges"),
     0, 4,
     "Chaque règle produit des alertes, et chaque alerte demande une "
     "décision : corriger, retirer ou encadrer. On garde les paires "
     "derrière lesquelles il y a une fraude, avec un niveau critique ou "
     "élevé."),
)


def _question(rang, question, choices, answer, level, explanation):
    choices, answer = _tourner(choices, answer, rang)
    return qcm_pattern("iga_q%02d" % rang, rang, question, choices, answer,
                       level, explanation)


QCM = tuple(_question(number + 1, *entree)
            for number, entree in enumerate(QUESTIONS))


PATTERNS = one_line_per_blank((VOCABULAIRE, PANORAMA, VOCABULAIRE_SAILPOINT,
                               CAUSES)) + (
    CONFLITS, ROLE, EXCEPTION, ORPHELINS_FICHE,
    PREDIRE_CONFLITS, PREDIRE_ROLE, PREDIRE_EXCEPTION, PREDIRE_ORPHELINS,
    BUG_SOD, BUG_REMEDE, BUG_COPIE, BUG_PROPRIETAIRE) + QCM

MODULE = Module(
    key="cyber_iga",
    title="Habilitations : construire le modèle",
    level=3,
    summary="La gouvernance des droits du Groupement Alcyon : IAM, IGA et "
            "PAM, droits, rôles métier et propriétaires, mots de SailPoint, "
            "séparation des tâches de la commande au paiement, causes des "
            "conflits, exceptions et comptes orphelins.",
    keys=tuple(p.key for p in PATTERNS),
)
