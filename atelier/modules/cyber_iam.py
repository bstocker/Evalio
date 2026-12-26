"""Module « IAM et cycle de vie des identités », du chapitre Cybersécurité.

L'atelier S2 de la formation, sur le même Groupement Alcyon que l'atelier
EBIOS RM : le vocabulaire de l'identité (entité, identité, attribut,
compte), les sources qui font autorité selon la population, le modèle
arrivée / mutation / départ (JML), les droits par rôle et par attribut
(RBAC, ABAC), les prestataires et les magasins, la réconciliation.

Les exercices sont des **fiches d'analyse**, comme ceux du module
`cyber_ebios`, dont ils reprennent les outils : les lignes `nom : valeur`
sont les données, les lignes `nom = …` disent ce qu'on en tire. Les
scripts de l'atelier y deviennent des règles écrites en français, que les
profils qui ne programment pas lisent aussi bien que les autres :

- des **fiches de classement** (une ligne par menu) ;
- des **fiches de règles** : attribuer un uid, muter, faire partir,
  décider d'une demande de prestataire. Les personnes et les demandes
  changent d'un tirage à l'autre ;
- des **prédictions** et des **diagnostics** sur ces mêmes fiches ;
- des **questions de cours**.

Les personnes, les groupes et les demandes sont inventés pour
l'exercice : on ne reprend ni les données ni les solutions de l'atelier.
"""

from ..engine import Module, Pattern, _opts, debug_pattern, \
    one_line_per_blank, qcm_pattern
from .cyber_ebios import CLASSEMENT, _choisir, _classement, _diagnostic, \
    _predire, lecon
from .qcm_docker import _tourner

# Rappel des prédictions : celui d'EBIOS parle de nombres décimaux.
PREDIRE = (
    "Ne devinez pas : **appliquez la fiche**, règle par règle et ligne "
    "par ligne.",
    "Les espaces en fin de ligne sont ignorés.",
)


def _date(iso):
    """2027-01-14 -> 14/01/2027 : les fiches écrivent les dates à la
    française ; les règles, elles, comparent la forme ISO, qui se range
    dans l'ordre chronologique."""
    annee, mois, jour = iso.split("-")
    return "%s/%s/%s" % (jour, mois, annee)


# --------------------------------------------------------------------------
# Fiches de classement
# --------------------------------------------------------------------------

# Les quatre mots de base : on gère des identités, les comptes n'en sont
# que la conséquence.
NOTION = {
    "entité": "ce qui existe réellement : une personne, une machine, un "
              "service",
    "identité": "ce qu'on sait d'une entité dans un contexte précis, sous "
                "forme d'attributs",
    "attribut": "une seule caractéristique, comme le métier, le site ou la "
                "date de fin",
    "compte": "l'inscription technique d'une identité dans un système donné",
}

# Lignes A à D : un compte, une entité, un attribut, une identité.
EXEMPLES = (
    ("Le compte « hperrin » dans l'annuaire du siège",
     "Hugo Perrin, la personne elle-même",
     "Le site d'affectation de Hugo : SIEGE",
     "Hugo Perrin vu comme salarié d'Alcyon : matricule, métier, site"),
    ("Le compte client de Marc Leroy sur le site de commande en ligne",
     "Marc Leroy, la personne elle-même",
     "La date de fin de mission de Marc : 30/06/2027",
     "Marc Leroy vu comme intervenant d'un prestataire : contrat, sponsor, "
     "date de fin"),
    ("Le compte « svc-paie » dans l'annuaire",
     "Le traitement de paie qui tourne chaque nuit sur un serveur",
     "Le propriétaire du traitement : la DRH",
     "Le traitement de paie tel que le SI le décrit : nom, propriétaire, "
     "fiche application"),
)

_BLANKS, _ROWS = _classement(NOTION)

VOCABULAIRE = Pattern(
    key="iam_vocabulaire",
    name="Entité, identité, attribut, compte",
    brief="Ranger quatre éléments : entité, identité, attribut ou compte ?",
    why="Une personne peut avoir plusieurs identités, et une identité "
        "plusieurs comptes : on ne traite bien un départ qu'avec les bons "
        "mots.",
    lesson=lecon(
        *CLASSEMENT,
        "Une **même personne** peut avoir deux identités : salariée et "
        "titulaire de la carte de fidélité, par exemple. Chacune a ses "
        "comptes.",
        "Couper un compte n'est pas traiter un départ : il faut couper "
        "**tous** les comptes de l'identité concernée, et elle seule.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(EXEMPLES, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : les mots de l'identité
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Nature de A : @a@
Nature de B : @b@
Nature de C : @c@
Nature de D : @d@""",
    blanks=_BLANKS,
    ref={"a": "d", "b": "a", "c": "c", "d": "b"},
    rows=_ROWS,
    level=1,
)


# Qui apprend l'arrivée et le départ en premier, et à coup sûr ?
SOURCE = {
    "SIRH": "connaît chaque arrivée et chaque départ de salarié, et fournit "
            "le matricule",
    "contrat et sponsor": "fixent une date de fin, et désignent un interne "
                          "qui répond de la personne",
    "adhérent": "emploie lui-même le personnel de son magasin, et en crée "
                "les comptes par délégation",
    "propriétaire applicatif": "répond d'un compte technique, et tient la "
                               "fiche de l'application",
}

# Lignes A à D : un prestataire, un salarié, un compte de service, un
# salarié de magasin.
POPULATIONS = (
    ("Un technicien du mainteneur des caisses, en mission pour six mois",
     "Une comptable fournisseurs du siège",
     "Le compte technique du logiciel de sauvegarde",
     "Une vendeuse embauchée pour l'été dans un magasin de Rennes"),
    ("Une consultante d'un cabinet d'audit, venue pour trois semaines",
     "Un préparateur de commandes de l'entrepôt 05, salarié d'Alcyon",
     "Le compte qui alimente chaque nuit l'entrepôt de données",
     "Un caissier en CDI chez le patron d'un magasin adhérent"),
    ("Un développeur d'une société de services, sur un projet d'un an",
     "Une acheteuse de la centrale, salariée d'Alcyon",
     "Le compte qui dépose les fichiers de virement à la banque",
     "Un étudiant qui renforce l'équipe d'un magasin le samedi"),
)

_BLANKS, _ROWS = _classement(SOURCE)

SOURCES = Pattern(
    key="iam_sources",
    name="Qui fait autorité ?",
    brief="Pour chaque population d'Alcyon, quelle source fait autorité "
          "sur son arrivée et son départ ?",
    why="Le SIRH ne connaît que les salariés d'Alcyon : pour les autres, il "
        "faut une autre source, et un responsable.",
    lesson=lecon(
        *CLASSEMENT,
        "La question à poser : **qui apprend l'événement en premier, et à "
        "coup sûr ?** Ce n'est pas toujours le SIRH.",
        "Règle : pas de source ou pas de responsable, pas de compte. Un "
        "compte sans source ni responsable est un futur compte fantôme.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(POPULATIONS, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : les sources qui font autorité
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Source pour A : @a@
Source pour B : @b@
Source pour C : @c@
Source pour D : @d@""",
    blanks=_BLANKS,
    ref={"a": "b", "b": "a", "c": "d", "d": "c"},
    rows=_ROWS,
    level=2,
)


# D'où vient un droit ? Le socle, le métier, un attribut, ou rien du tout.
ORIGINE = {
    "socle": "donné à toute personne, quel que soit son poste",
    "rôle (RBAC)": "découle du métier exercé",
    "attribut (ABAC)": "découle d'un attribut comme le site, et suit ses "
                       "changements",
    "droit en trop": "ne découle d'aucune règle : la réconciliation le "
                     "signale",
}

# Lignes A à D : un attribut, le socle, un droit en trop, un rôle.
REGLES = (
    ("Site = ENT-05 → GRP-SITE-ENT05",
     "Tout salarié → GRP-M365 (messagerie)",
     "GRP-SAP-PAIEMENTS, donné à la main à une comptable « pour dépanner »",
     "Métier = acheteur → GRP-SAP-COMMANDES"),
    ("Site = SIEGE → GRP-SITE-SIEGE",
     "Tout salarié → GRP-INTRANET",
     "GRP-WMS-CHEF, resté à un préparateur après un remplacement",
     "Métier = préparateur → GRP-WMS"),
    ("Site = ENT-02 → les imprimantes de l'entrepôt 02",
     "Tout salarié → GRP-M365 (messagerie)",
     "GRP-BANQUE, copié à l'arrivée d'une assistante sur le profil d'un "
     "collègue",
     "Métier = trésorier → GRP-BANQUE"),
)

_BLANKS, _ROWS = _classement(ORIGINE)

DROITS = Pattern(
    key="iam_droits",
    name="Rôle, attribut, socle",
    brief="D'où vient chacun de ces droits : du socle, du rôle (RBAC), d'un "
          "attribut (ABAC), ou d'aucune règle ?",
    why="Les droits attendus d'une personne se calculent : socle + métier + "
        "site. Tout le reste est un écart.",
    lesson=lecon(
        *CLASSEMENT,
        "**RBAC** : le droit vient du rôle. Lisible et facile à auditer, "
        "mais les exceptions multiplient les rôles.",
        "**ABAC** : le droit vient d'attributs du sujet, de la ressource ou "
        "du contexte. Souple, mais il exige des attributs fiables.",
        "Copier les droits d'un collègue à l'arrivée est le piège classique "
        ": on hérite aussi de ses exceptions.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(REGLES, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : l'origine des droits
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Origine de A : @a@
Origine de B : @b@
Origine de C : @c@
Origine de D : @d@""",
    blanks=_BLANKS,
    ref={"a": "c", "b": "a", "c": "d", "d": "b"},
    rows=_ROWS,
    level=2,
)


# Hors du SIRH : à chaque population sa mesure.
MESURE = {
    "prestataire": "sponsor interne et date de fin obligatoires, expiration "
                   "automatique",
    "saisonnier": "compte nominatif créé par l'adhérent, durée courte, même "
                  "identifiant au retour",
    "caisse partagée": "session ouverte en continu, badge ou code personnel, "
                       "secret changé à chaque départ",
    "adhérent": "compte nominatif ou fédéré, protégé par une MFA",
}

# Lignes A à D : un saisonnier, une caisse partagée, un prestataire, un
# adhérent.
MAGASINS = (
    ("Léa, embauchée pour l'été au rayon fruits et légumes",
     "Le poste d'encaissement n°3, utilisé par toute l'équipe",
     "Le technicien qui dépanne les caisses pour le mainteneur",
     "Le patron du magasin de Rennes, membre du groupement"),
    ("Karim, qui revient chaque mois de décembre pour les fêtes",
     "Le poste de l'accueil, où les vendeurs se relaient pour les "
     "remboursements",
     "L'électricien d'une entreprise extérieure, qui intervient trois mois",
     "La gérante du magasin de Lyon, propriétaire de son fonds"),
    ("Tom, étudiant, en renfort pendant les soldes",
     "La caisse rapide, où les hôtesses se succèdent toute la journée",
     "Une consultante qui installe les nouvelles étiquettes électroniques",
     "L'adhérent qui dirige trois magasins en Bretagne"),
)

_BLANKS, _ROWS = _classement(MESURE)

MAGASIN = Pattern(
    key="iam_magasins",
    name="Prestataires et magasins",
    brief="Qui est chacune de ces personnes, ou chacun de ces postes, "
          "d'après la mesure qui lui convient ?",
    why="En magasin, une connexion doit prendre quelques secondes, sinon "
        "l'équipe contourne la règle : la sécurité se joue sur la durée de "
        "vie du compte et sur la trace.",
    lesson=lecon(
        *CLASSEMENT,
        "Pour chaque population, la question est : **qui préviendra du "
        "départ ?** Si personne ne le fera à coup sûr, c'est la date de fin "
        "qui protège.",
        "Un poste partagé doit dire **qui** a fait une opération, sans "
        "imposer une connexion complète à chaque client.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(MAGASINS, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : comptes hors du SIRH
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Population de A : @a@
Population de B : @b@
Population de C : @c@
Population de D : @d@""",
    blanks=_BLANKS,
    ref={"a": "b", "b": "c", "c": "a", "d": "d"},
    rows=_ROWS,
    level=2,
)


# --------------------------------------------------------------------------
# Fiches de règles
# --------------------------------------------------------------------------

# Arrivée : uid déjà pris, arrivées du jour dans l'ordre. Chaque tirage
# compte un homonyme d'un uid déjà numéroté (ce qui sépare « tant que » de
# « si ») et un homonyme d'une arrivée du jour (ce qui exige de tenir la
# liste à jour).
ARRIVEES = (
    (("lmartin", "lmartin2", "pnoel"),
     (("Lucie", "Martin"), ("Paul", "Noel"), ("Léo", "Martin"))),
    (("cmoreau", "ndiallo"),
     (("Chloé", "Moreau"), ("Nadia", "Diallo"), ("Camille", "Moreau"))),
    (("sblanc", "sblanc2", "tgarnier"),
     (("Tom", "Garnier"), ("Sarah", "Blanc"), ("Simon", "Blanc"))),
)


def _arrivees(p):
    pris, arrivees = ARRIVEES[p["cas"]]
    return {"pris": ", ".join(pris),
            "arrivees": ", ".join("%s %s" % a for a in arrivees)}


def uids(cas, boucle, depart, retenir):
    """Les uid attribués, selon la règle de numérotation choisie."""
    pris, arrivees = ARRIVEES[cas]
    pris = set(pris)
    lignes = []
    for prenom, nom in arrivees:
        base = (prenom[0] + nom).lower()
        uid, numero = base, depart
        if boucle == "tant que":
            while uid in pris:
                uid = "%s%d" % (base, numero)
                numero += 1
        elif uid in pris:
            uid = "%s%d" % (base, numero)
        if retenir:
            pris.add(uid)
        lignes.append("%s %s -> %s" % (prenom, nom, uid))
    return lignes


UID = Pattern(
    key="iam_uid",
    name="Un uid pour chaque arrivée",
    brief="Choisir les règles qui donnent à chaque arrivée un uid unique, "
          "même entre homonymes.",
    why="Le matricule identifie la personne ; l'uid n'est qu'un nom de "
        "connexion, mais deux personnes ne doivent jamais le partager.",
    lesson=lecon(
        "L'uid est **unique** dans l'annuaire : deux homonymes ne le "
        "partagent jamais, sans quoi l'un se connecte avec les droits de "
        "l'autre.",
        "Le lien avec le SIRH passe par le **matricule**, pas par le nom : "
        "les noms changent, se tapent mal et ont des homonymes.",
    ),
    dims=(("cas", 0, 2),),
    derive=_arrivees,
    tpl="""# Fiche : identifiants des arrivées du jour
Uid déjà pris : @pris@
Arrivées      : @arrivees@ (dans cet ordre)
Base          = initiale du prénom + nom, en minuscules
Uid           = la base ; @w1@
Numéros       = à partir de @w2@
Après chaque arrivée : @w3@""",
    blanks={
        "w1": ("Numérotation", _opts(
            ("a", "tant que l'uid est pris, essayer le numéro suivant",
             lambda p: "tant que"),
            ("b", "si l'uid est pris, lui ajouter un numéro",
             lambda p: "si"))),
        "w2": ("Premier numéro", _opts(
            ("a", "2", lambda p: 2),
            ("b", "1", lambda p: 1),
            ("c", "0", lambda p: 0))),
        "w3": ("Après chaque arrivée", _opts(
            ("a", "l'uid attribué rejoint les uid pris", lambda p: True),
            ("b", "les uid pris restent les mêmes", lambda p: False))),
    },
    ref={"w1": "a", "w2": "a", "w3": "a"},
    rows=lambda p, get: uids(p["cas"], get("w1")(p), get("w2")(p),
                             get("w3")(p)),
    level=3,
)


# Mutation : groupes actuels et groupes attendus du nouveau poste. Chaque
# tirage retire un groupe et en ajoute deux, autour d'un socle commun.
MUTATIONS = (
    ("Hugo Perrin", "comptable fournisseurs", "trésorier",
     ("GRP-M365", "GRP-INTRANET", "GRP-SITE-SIEGE", "GRP-SAP-FACTURES"),
     ("GRP-M365", "GRP-INTRANET", "GRP-SITE-SIEGE", "GRP-SAP-PAIEMENTS",
      "GRP-BANQUE")),
    ("Emma Roux", "préparatrice ENT-05", "cheffe d'équipe ENT-02",
     ("GRP-M365", "GRP-INTRANET", "GRP-WMS", "GRP-SITE-ENT05"),
     ("GRP-M365", "GRP-INTRANET", "GRP-WMS", "GRP-WMS-CHEF",
      "GRP-SITE-ENT02")),
    ("Yanis Petit", "acheteur", "contrôleur de gestion",
     ("GRP-M365", "GRP-INTRANET", "GRP-SITE-SIEGE", "GRP-SAP-COMMANDES"),
     ("GRP-M365", "GRP-INTRANET", "GRP-SITE-SIEGE", "GRP-SAP-REPORTING",
      "GRP-BI-LECTURE")),
)


def _mutation(table):
    def derive(p):
        nom, ancien, nouveau, actuels, attendus = table[p["cas"]]
        return {"nom": nom, "ancien": ancien, "nouveau": nouveau,
                "actuels": ", ".join(actuels),
                "attendus": ", ".join(attendus)}
    return derive


# Les trois opérations entre deux listes de groupes.
OPERATIONS = {
    "privés des": lambda x, y: x - y,
    "communs avec les": lambda x, y: x & y,
    "réunis avec les": lambda x, y: x | y,
}


def _operations():
    return _opts(*[(chr(ord("a") + i), mot, (lambda m: lambda p: m)(mot))
                   for i, mot in enumerate(OPERATIONS)])


def mouvements(cas, op_retirer, op_ajouter, ordre):
    _nom, _ancien, _nouveau, actuels, attendus = MUTATIONS[cas]
    actuels, attendus = set(actuels), set(attendus)
    retirer = ["retirer %s" % g
               for g in sorted(OPERATIONS[op_retirer](actuels, attendus))]
    ajouter = ["ajouter %s" % g
               for g in sorted(OPERATIONS[op_ajouter](attendus, actuels))]
    if ordre == "retirer":
        return retirer + ajouter
    if ordre == "ajouter":
        return ajouter + retirer
    return ajouter


MUTATION = Pattern(
    key="iam_mutation",
    name="Changer de poste",
    brief="Choisir les règles qui font passer les droits d'une personne de "
          "son ancien poste au nouveau.",
    why="La mutation est l'événement le plus négligé : personne ne se "
        "plaint d'avoir trop de droits.",
    lesson=lecon(
        "« A privés des B » : les éléments de A absents de B. « A communs "
        "avec les B » : ceux qui sont dans les deux. « A réunis avec les B » "
        ": tous ceux de A et de B.",
        "Une mutation garde **le même compte et le même identifiant** : "
        "seuls les droits changent.",
        "Si l'on ajoute sans retirer, la même personne finit par saisir une "
        "facture et lancer son paiement : le cumul naît d'une mutation, pas "
        "d'une attaque.",
    ),
    dims=(("cas", 0, 2),),
    derive=_mutation(MUTATIONS),
    tpl="""# Fiche : mutation de @nom@, @ancien@ → @nouveau@
Groupes actuels  : @actuels@
Groupes attendus : @attendus@
À retirer = groupes actuels @m1@ groupes attendus
À ajouter = groupes attendus @m2@ groupes actuels
Ordre     = @m3@""",
    blanks={
        "m1": ("Groupes à retirer", _operations()),
        "m2": ("Groupes à ajouter", _operations()),
        "m3": ("Ordre des opérations", _opts(
            ("a", "retirer, puis ajouter", lambda p: "retirer"),
            ("b", "ajouter, puis retirer", lambda p: "ajouter"),
            ("c", "ajouter seulement", lambda p: "seulement"))),
    },
    ref={"m1": "a", "m2": "a", "m3": "a"},
    rows=lambda p, get: mouvements(p["cas"], get("m1")(p), get("m2")(p),
                                   get("m3")(p)),
    level=3,
)


# Départ : quatre étapes à ordonner, et une à ne jamais faire.
DEPARTS = (("Sofia Lambert", "slambert", "15/01/2027"),
           ("Bruno Caron", "bcaron", "22/01/2027"),
           ("Jade Moulin", "jmoulin", "29/01/2027"))

ETAPES = {
    "verrouiller le compte": "verrou",
    "retirer tous ses groupes": "groupes",
    "inscrire la date de désactivation": "date",
    "le déplacer dans ou=Desactives": "branche",
    "supprimer le compte": "suppression",
}


def _depart(p):
    nom, uid, jour = DEPARTS[p["cas"]]
    return {"nom": nom, "uid": uid, "jour": jour}


def _groupes(n):
    return "%d groupe%s" % (n, "s" if n > 1 else "")


def etats(p, etapes):
    """L'état du compte après chaque étape, dans l'ordre choisi."""
    connexion, groupes, date, branche = "ouverte", p["n"], "sans date", \
        "ou=Personnes"
    supprime = False
    lignes = []
    for rang, etape in enumerate(etapes, 1):
        if etape == "suppression":
            supprime = True
        elif etape == "verrou":
            connexion = "refusée"
        elif etape == "groupes":
            groupes = 0
        elif etape == "date":
            date = "daté du %s" % p["jour"]
        else:
            branche = "ou=Desactives"
        if supprime:
            lignes.append("Après l'étape %d : compte supprimé" % rang)
        else:
            lignes.append("Après l'étape %d : connexion %s · %s · %s · %s"
                          % (rang, connexion, _groupes(groupes), date,
                             branche))
    return lignes


def _etapes():
    return _opts(*[(chr(ord("a") + i), texte, (lambda e: lambda p: e)(e))
                   for i, (texte, e) in enumerate(ETAPES.items())])


DEPART = Pattern(
    key="iam_depart",
    name="Le départ d'un salarié",
    brief="Ordonner les étapes du départ : l'état du compte après chaque "
          "étape doit reproduire la cible.",
    why="Au départ, on coupe d'abord, puis on range ; et l'on garde la "
        "trace.",
    lesson=lecon(
        "Si le traitement s'arrête en route, ce qui est déjà fait doit "
        "**déjà protéger** : la première étape compte plus que les autres.",
        "On ne supprime pas un compte au départ : un compte désactivé garde "
        "la trace, et les journaux désignent encore quelqu'un.",
    ),
    dims=(("cas", 0, 2), ("n", 3, 6)),
    derive=_depart,
    tpl="""# Fiche : départ de @nom@ (@uid@), connu le @jour@
État de départ : connexion ouverte · @n@ groupes · sans date · ou=Personnes
Étape 1 : @e1@
Étape 2 : @e2@
Étape 3 : @e3@
Étape 4 : @e4@
Résultat = l'état du compte après chaque étape""",
    blanks={e: ("Étape %s" % e[1], _etapes())
            for e in ("e1", "e2", "e3", "e4")},
    ref={"e1": "a", "e2": "b", "e3": "c", "e4": "d"},
    rows=lambda p, get: etats(p, [get(e)(p)
                                  for e in ("e1", "e2", "e3", "e4")]),
    level=2,
)


# Prestataires : sponsors encore présents, puis six demandes (référence,
# sponsor, fin de mission). Chaque tirage compte une demande acceptée à la
# date maximale exacte, un sponsor absent et un sponsor parti.
DATE_MAX = "2027-12-31"

DEMANDES = (
    (("lmercier", "nfaure", "obarre"),
     (("P-0101", "lmercier", "2027-06-30"), ("P-0102", "obarre", None),
      ("P-0103", None, "2027-03-31"), ("P-0104", "nfaure", "2028-09-30"),
      ("P-0105", "jcolas", "2027-04-30"),
      ("P-0106", "obarre", "2027-12-31"))),
    (("abrun", "csimon", "rvidal"),
     (("P-0211", "gperrot", "2027-05-31"),
      ("P-0212", "csimon", "2027-12-31"), ("P-0213", "rvidal", None),
      ("P-0214", None, "2027-02-28"), ("P-0215", "abrun", "2029-01-31"),
      ("P-0216", "rvidal", "2027-09-30"))),
    (("dkhelifi", "mbonnet", "stexier"),
     (("P-0321", None, "2027-07-31"), ("P-0322", "mbonnet", "2028-03-31"),
      ("P-0323", "stexier", "2027-12-31"),
      ("P-0324", "pmarchal", "2027-06-30"), ("P-0325", "dkhelifi", None),
      ("P-0326", "mbonnet", "2027-04-30"))),
)


def _tableau(demandes):
    return "\n".join("%-8s %-10s %s" % (ref, sponsor or "(aucun)",
                                        _date(fin) if fin else "(aucune)")
                     for ref, sponsor, fin in demandes)


def _demandes(table):
    def derive(p):
        actifs, demandes = table[p["cas"]]
        return {"actifs": ", ".join(actifs), "tableau": _tableau(demandes)}
    return derive


# Règle 1 : quels sponsors refuser.
SPONSOR = {
    "absent ou parti": lambda s, actifs: s not in actifs,
    "absent": lambda s, actifs: s is None,
    "encore présent": lambda s, actifs: s in actifs,
    "parti": lambda s, actifs: s is not None and s not in actifs,
}

# Règle 2 : quelles dates de fin refuser.
FIN = {
    "absente": lambda f: f is None,
    "renseignée": lambda f: f is not None,
    "dépassée": lambda f: f is not None and f < "2027-01-14",
}

# Règle 3 : quelles dates refuser par rapport à la date maximale.
LIMITE = {
    "postérieure à": lambda f: f > DATE_MAX,
    "antérieure à": lambda f: f < DATE_MAX,
    "égale ou postérieure à": lambda f: f >= DATE_MAX,
}


def _menu(table):
    return _opts(*[(chr(ord("a") + i), mot, (lambda m: lambda p: m)(mot))
                   for i, mot in enumerate(table)])


def decisions(cas, sponsor, fin, limite):
    actifs, demandes = DEMANDES[cas]
    lignes = []
    for ref, qui, date in demandes:
        if SPONSOR[sponsor](qui, actifs):
            decision = "refusée (règle 1)"
        elif FIN[fin](date):
            decision = "refusée (règle 2)"
        elif date is not None and LIMITE[limite](date):
            decision = "refusée (règle 3)"
        else:
            decision = "acceptée"
        lignes.append("%s : %s" % (ref, decision))
    return lignes


PRESTATAIRE = Pattern(
    key="iam_prestataire",
    name="Les demandes des prestataires",
    brief="Choisir les règles qui acceptent ou refusent les demandes de "
          "comptes de prestataires.",
    why="Pour un prestataire, ce n'est pas le SIRH qui préviendra du départ "
        ": il faut un responsable, et une date qui coupe d'elle-même.",
    lesson=lecon(
        "La source qui fait autorité pour un prestataire est son **contrat**"
        ", porté par un **sponsor interne** qui répond de lui.",
        "Un sponsor qui a quitté Alcyon ne préviendra plus personne : il ne "
        "vaut pas mieux qu'aucun sponsor.",
        "Une date de fin est obligatoire, et plafonnée : c'est elle qui "
        "protège si personne ne signale la fin de mission.",
    ),
    dims=(("cas", 0, 2),),
    derive=_demandes(DEMANDES),
    tpl="""# Fiche : demandes de comptes de prestataires, le 14/01/2027
Sponsors internes encore présents : @actifs@
Date de fin maximale              : 31/12/2027

Demande  Sponsor    Fin de mission
@tableau@

Règle 1 : refuser si le sponsor est @p1@
Règle 2 : refuser si la date de fin est @p2@
Règle 3 : refuser si la date de fin est @p3@ la date maximale
Règle 4 : accepter sinon""",
    blanks={
        "p1": ("Règle 1", _menu(SPONSOR)),
        "p2": ("Règle 2", _menu(FIN)),
        "p3": ("Règle 3", _menu(LIMITE)),
    },
    ref={"p1": "a", "p2": "a", "p3": "a"},
    rows=lambda p, get: decisions(p["cas"], get("p1")(p), get("p2")(p),
                                  get("p3")(p)),
    level=4,
)


# --------------------------------------------------------------------------
# Prédictions
# --------------------------------------------------------------------------

PREDIRE_UID = _predire(
    UID,
    key="iam_predire_uid",
    name="Prédire : les uid des arrivées",
    why="Chaque arrivée prend le premier uid libre, et le rend pris pour "
        "les suivantes.",
    level=3,
    output_format=("Prénom Nom -> uid",) * 3,
    rappel=PREDIRE,
)

PREDIRE_MUTATION = _predire(
    MUTATION,
    key="iam_predire_mutation",
    name="Prédire : les droits d'une mutation",
    why="Deux différences, dans un ordre donné.",
    level=3,
    output_format=("retirer GRP-XXXX", "ajouter GRP-XXXX",
                   "ajouter GRP-XXXX"),
    rappel=PREDIRE,
)

PREDIRE_DEPART = _predire(
    DEPART,
    key="iam_predire_depart",
    name="Prédire : l'état du compte au départ",
    why="Chaque étape change une seule chose ; les autres restent.",
    level=2,
    output_format=("Après l'étape N : connexion XXXX · N groupes · XXXX · "
                   "ou=XXXX",) * 4,
    rappel=PREDIRE,
)

PREDIRE_PRESTATAIRE = _predire(
    PRESTATAIRE,
    key="iam_predire_prestataire",
    name="Prédire : les demandes des prestataires",
    why="Les règles s'appliquent dans l'ordre : la première qui refuse "
        "l'emporte.",
    level=4,
    output_format=("P-XXXX : acceptée, ou refusée (règle N)",) * 6,
    rappel=PREDIRE,
)


# --------------------------------------------------------------------------
# Diagnostics
# --------------------------------------------------------------------------

# Expiration : un contrôle par nuit ; chaque tirage compte une mission qui
# finit le jour même.
EXPIRATIONS = (
    ("2027-01-14",
     (("ext-ldurand", "2026-12-31"), ("ext-mrey", "2027-01-14"),
      ("ext-agomez", "2027-03-31"), ("ext-pbailly", "2027-06-30"))),
    ("2027-02-26",
     (("ext-cfaure", "2027-02-26"), ("ext-hblin", "2027-01-31"),
      ("ext-tsalle", "2027-05-31"), ("ext-nroy", "2027-02-27"))),
    ("2027-03-31",
     (("ext-vlopez", "2027-04-01"), ("ext-jtissot", "2027-03-31"),
      ("ext-eklein", "2027-03-30"), ("ext-bmorin", "2027-09-30"))),
)


def _expiration(p):
    jour, missions = EXPIRATIONS[p["cas"]]
    return {"jour": _date(jour),
            "tableau": "\n".join("%-12s %s" % (uid, _date(fin))
                                 for uid, fin in missions)}


def _expirer(cas, coupe):
    jour, missions = EXPIRATIONS[cas]
    return ["%s : %s" % (uid, "désactivé" if coupe(fin, jour) else "actif")
            for uid, fin in missions]


BUG_EXPIRATION = _diagnostic(debug_pattern(
    key="iam_bug_expiration",
    name="Bug : l'expiration des missions",
    sujet="Cette fiche",
    but="désactiver chaque nuit les comptes des prestataires dont la "
        "mission est finie",
    defaut="« ≤ aujourd'hui » coupe le dernier jour de mission ; il faut "
           "« < aujourd'hui »",
    dims=(("cas", 0, 2),),
    derive=_expiration,
    tpl="""# Fiche : expiration des missions, contrôle du @jour@
Compte       Fin de mission
@tableau@

Désactiver si la fin de mission ≤ aujourd'hui
Laisser actif sinon""",
    attendu=lambda p: _expirer(p["cas"], lambda fin, jour: fin < jour),
    obtenu=lambda p: _expirer(p["cas"], lambda fin, jour: fin <= jour),
    diagnostics=(
        ("a", "La règle « ≤ aujourd'hui » coupe aussi la mission qui finit "
              "aujourd'hui, alors que la personne travaille encore ce "
              "jour-là.",
         "Exact. La date de fin est le dernier jour de mission : le compte "
         "reste ouvert jusqu'au soir et se coupe au contrôle suivant. La "
         "règle juste est « < aujourd'hui ». Couper un jour trop tôt, c'est "
         "l'irritant du compte désactivé sans prévenir."),
        ("b", "Un compte de prestataire ne devrait jamais expirer seul : "
              "c'est au sponsor de demander la coupure.",
         "Non : l'expiration automatique est justement ce qui protège quand "
         "personne ne signale la fin de mission. Et l'écart ne porte que "
         "sur un compte."),
        ("c", "Il faudrait supprimer les comptes au lieu de les désactiver.",
         "Non : désactiver garde la trace et permet de corriger une erreur. "
         "L'écart ne porte d'ailleurs pas sur la façon de couper, mais sur "
         "un compte coupé alors qu'il devait rester actif."),
        ("d", "La règle devrait comparer la fin de mission à la date de fin "
              "maximale autorisée.",
         "Non : la date maximale sert à l'arrivée, pour refuser une mission "
         "trop longue. À l'expiration, c'est bien à aujourd'hui qu'on "
         "compare."),
    ),
    bonne="a",
    level=3,
))


# Sponsor : chaque tirage compte une demande dont le sponsor est parti.
DEMANDES_SPONSOR = (
    (("kgirard", "lmercier", "sfontaine"),
     (("P-0141", "kgirard", "2027-05-31"), ("P-0142", "jcolas", "2027-04-30"),
      ("P-0143", None, "2027-06-30"), ("P-0144", "sfontaine", None))),
    (("abrun", "csimon", "ylebon"),
     (("P-0251", "fdumas", "2027-03-31"), ("P-0252", "ylebon", None),
      ("P-0253", "csimon", "2027-08-31"), ("P-0254", None, "2027-02-28"))),
    (("dkhelifi", "mbonnet", "ochevalier"),
     (("P-0361", "ochevalier", "2027-10-31"), ("P-0362", None, None),
      ("P-0363", "rpasquier", "2027-05-31"),
      ("P-0364", "mbonnet", "2027-07-31"))),
)


def _sponsors(cas, refuse):
    actifs, demandes = DEMANDES_SPONSOR[cas]
    lignes = []
    for ref, qui, fin in demandes:
        if refuse(qui, actifs):
            decision = "refusée (règle 1)"
        elif fin is None:
            decision = "refusée (règle 2)"
        else:
            decision = "acceptée"
        lignes.append("%s : %s" % (ref, decision))
    return lignes


BUG_SPONSOR = _diagnostic(debug_pattern(
    key="iam_bug_sponsor",
    name="Bug : le sponsor d'un prestataire",
    sujet="Cette fiche",
    but="refuser toute demande de compte de prestataire dont personne, à "
        "Alcyon, ne répond",
    defaut="la règle 1 vérifie qu'un sponsor est indiqué, pas qu'il est "
           "encore présent",
    dims=(("cas", 0, 2),),
    derive=_demandes(DEMANDES_SPONSOR),
    tpl="""# Fiche : demandes de comptes de prestataires
Sponsors internes encore présents : @actifs@

Demande  Sponsor    Fin de mission
@tableau@

Règle 1 : refuser si aucun sponsor n'est indiqué
Règle 2 : refuser si la date de fin est absente
Règle 3 : accepter sinon""",
    attendu=lambda p: _sponsors(p["cas"], lambda s, a: s not in a),
    obtenu=lambda p: _sponsors(p["cas"], lambda s, a: s is None),
    diagnostics=(
        ("a", "La règle 1 vérifie qu'un sponsor est indiqué, pas qu'il est "
              "encore présent à Alcyon.",
         "Exact. Le sponsor répond du prestataire : c'est lui qui "
         "signalera la fin de mission. S'il est parti, personne ne le fera. "
         "La règle doit refuser un sponsor absent **ou** parti, et la liste "
         "des sponsors présents est là pour cela."),
        ("b", "Les règles sont dans le mauvais ordre : il faut tester la "
              "date de fin avant le sponsor.",
         "Non : l'ordre ne change rien ici, la demande en écart a une date "
         "de fin valable."),
        ("c", "La liste des sponsors devrait comprendre les prestataires "
              "eux-mêmes.",
         "Non : un sponsor est un interne, qui répond de la personne. Un "
         "prestataire ne peut pas être son propre garant."),
        ("d", "La règle 1 est trop stricte : une mission courte n'a pas "
              "besoin de sponsor.",
         "Non : pas de source ou pas de responsable, pas de compte. La date "
         "de fin protège si personne ne signale le départ, mais il faut "
         "aussi quelqu'un qui réponde de la personne."),
    ),
    bonne="a",
    level=4,
))


# Mutation sans retrait : d'autres personnes que dans la fiche de règles.
MUTATIONS_CUMUL = (
    ("Clara Benoit", "comptable fournisseurs", "trésorière",
     ("GRP-M365", "GRP-INTRANET", "GRP-SITE-SIEGE", "GRP-SAP-FACTURES"),
     ("GRP-M365", "GRP-INTRANET", "GRP-SITE-SIEGE", "GRP-SAP-PAIEMENTS")),
    ("Malik Henry", "préparateur ENT-05", "préparateur ENT-02",
     ("GRP-M365", "GRP-INTRANET", "GRP-WMS", "GRP-SITE-ENT05"),
     ("GRP-M365", "GRP-INTRANET", "GRP-WMS", "GRP-SITE-ENT02")),
    ("Lou Garnier", "acheteuse", "comptable fournisseurs",
     ("GRP-M365", "GRP-INTRANET", "GRP-SITE-SIEGE", "GRP-SAP-COMMANDES"),
     ("GRP-M365", "GRP-INTRANET", "GRP-SITE-SIEGE", "GRP-SAP-FACTURES")),
)


def _apres(cas, garder_anciens):
    _nom, _ancien, _nouveau, actuels, attendus = MUTATIONS_CUMUL[cas]
    groupes = set(attendus) | (set(actuels) if garder_anciens else set())
    return sorted(groupes)


BUG_CUMUL = _diagnostic(debug_pattern(
    key="iam_bug_cumul",
    name="Bug : les droits après une mutation",
    sujet="Cette fiche",
    but="donner à une personne mutée exactement les groupes de son nouveau "
        "poste",
    defaut="la fiche ajoute les nouveaux groupes sans retirer les anciens",
    dims=(("cas", 0, 2),),
    derive=_mutation(MUTATIONS_CUMUL),
    tpl="""# Fiche : mutation de @nom@, @ancien@ → @nouveau@
Groupes actuels  : @actuels@
Groupes attendus : @attendus@
À ajouter        = groupes attendus privés des groupes actuels
Groupes après    = groupes actuels réunis avec les groupes à ajouter""",
    attendu=lambda p: _apres(p["cas"], False),
    obtenu=lambda p: _apres(p["cas"], True),
    diagnostics=(
        ("a", "La fiche ajoute les nouveaux groupes sans retirer les "
              "anciens : la personne garde les droits de son ancien poste.",
         "Exact. Il manque « À retirer = groupes actuels privés des groupes "
         "attendus », appliqué avant l'ajout. Personne ne signale qu'il a "
         "trop de droits : le cumul naît d'une mutation, pas d'une "
         "attaque."),
        ("b", "« À ajouter » est inversé : il faudrait les groupes actuels "
              "privés des groupes attendus.",
         "Non : « attendus privés des actuels » donne bien les groupes à "
         "ajouter, et ils figurent tous dans le résultat. L'écart vient de "
         "groupes en plus."),
        ("c", "Une mutation demande un nouveau compte : on ne réutilise pas "
              "l'ancien.",
         "Non : même personne, même compte, même identifiant. Un nouveau "
         "compte laisserait l'ancien actif, avec tous ses droits."),
        ("d", "Les groupes du socle (messagerie, intranet) devraient être "
              "retirés, puis redonnés.",
         "Inutile : la personne les garde d'un poste à l'autre. Les retirer "
         "lui couperait sa messagerie un instant, sans rien corriger de "
         "l'écart."),
    ),
    bonne="a",
    level=3,
))


# Réconciliation : matricules présents au SIRH, matricules des comptes
# actifs. Chaque tirage compte des partis encore actifs et des présents
# sans compte, jamais les mêmes.
ETATS = (
    ("2027-01-29",
     ("A00101", "A00102", "A00104", "A00107", "A00109"),
     ("A00101", "A00102", "A00103", "A00104", "A00106")),
    ("2027-02-26",
     ("A00211", "A00212", "A00213", "A00215"),
     ("A00211", "A00213", "A00214", "A00215")),
    ("2027-03-31",
     ("A00320", "A00321", "A00323", "A00324", "A00326"),
     ("A00320", "A00322", "A00323", "A00324", "A00325", "A00326")),
)


def _etats(p):
    jour, presents, actifs = ETATS[p["cas"]]
    return {"jour": _date(jour), "presents": ", ".join(presents),
            "actifs": ", ".join(actifs)}


def _partis(cas, inverse):
    _jour, presents, actifs = ETATS[cas]
    ecart = set(presents) - set(actifs) if inverse \
        else set(actifs) - set(presents)
    return ["Parti encore actif : %s" % m for m in sorted(ecart)]


BUG_RECONCILIATION = _diagnostic(debug_pattern(
    key="iam_bug_reconciliation",
    name="Bug : les partis encore actifs",
    sujet="Cette fiche",
    but="trouver les comptes encore actifs de personnes qui ont quitté "
        "Alcyon, même quand personne n'a signalé leur départ",
    defaut="la différence est prise à l'envers : elle donne les présents "
           "sans compte",
    dims=(("cas", 0, 2),),
    derive=_etats,
    tpl="""# Fiche : réconciliation de l'annuaire avec le SIRH, le @jour@
Présents au SIRH : @presents@
Comptes actifs   : @actifs@
Partis encore actifs = présents au SIRH privés des comptes actifs""",
    attendu=lambda p: _partis(p["cas"], False),
    obtenu=lambda p: _partis(p["cas"], True),
    diagnostics=(
        ("a", "La différence est prise à l'envers : elle donne les "
              "personnes présentes qui n'ont pas de compte, pas les partis.",
         "Exact. Les partis encore actifs sont les comptes actifs privés "
         "des présents au SIRH. La fiche a trouvé l'autre écart : des "
         "arrivées jamais traitées. Les deux se cherchent, chacun dans son "
         "sens."),
        ("b", "Il faudrait les matricules communs aux deux listes.",
         "Non : un matricule commun est la situation normale, une personne "
         "présente qui a son compte. Ce n'est pas un écart."),
        ("c", "Il faudrait comparer les noms, pas les matricules.",
         "Non : le matricule est justement le lien stable. Les noms "
         "changent, se tapent mal et ont des homonymes."),
        ("d", "Une réconciliation ne peut pas trouver un départ que "
              "personne n'a signalé.",
         "Au contraire, c'est son intérêt : un événement perdu ne laisse "
         "aucune trace, mais un écart entre deux états, si. Un compte actif "
         "sans titulaire au SIRH se voit."),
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
    ("Au départ d'un salarié, pourquoi désactiver son compte plutôt que le "
     "supprimer ?",
     ("Pour garder la trace : les journaux désignent encore quelqu'un, et "
      "une erreur se corrige",
      "Pour pouvoir redonner le compte à son remplaçant",
      "Parce qu'un annuaire LDAP interdit de supprimer un compte",
      "Pour économiser une licence de messagerie"),
     0, 1,
     "Supprimer rend les journaux muets : on ne sait plus qui a fait quoi. "
     "Désactiver coupe l'accès tout en gardant la trace, et se corrige si "
     "le départ était une erreur. Redonner un compte à quelqu'un d'autre "
     "mélangerait deux personnes dans les mêmes traces."),

    ("Un traitement de provisioning est dit idempotent. Qu'est-ce que cela "
     "garantit ?",
     ("Le relancer ne change rien de plus : il peut tourner chaque nuit "
      "sans risque",
      "Il ne s'exécute qu'une seule fois",
      "Il ne peut jamais échouer",
      "Il chiffre les comptes qu'il crée"),
     0, 2,
     "Un traitement idempotent amène l'annuaire à l'état attendu ; relancé, "
     "il constate que tout est fait et ne crée pas de doublon. On le veut "
     "aussi traçable (chaque action laisse une preuve) et réversible (on "
     "désactive avant de supprimer)."),

    ("En magasin, un poste de caisse utilise un compte partagé. Que "
     "demande le ReCyF de l'ANSSI ?",
     ("C'est une exception, admise si un compte individuel est impossible, "
      "avec un suivi de qui l'utilise et un secret renouvelé à chaque "
      "départ",
      "C'est interdit dans tous les cas",
      "C'est libre : les magasins sortent du périmètre du référentiel",
      "C'est admis si le mot de passe compte au moins 16 caractères"),
     0, 3,
     "Objectif 10 du ReCyF : un compte par utilisateur (10.A.1) ; le compte "
     "partagé reste une exception, avec un suivi de qui l'utilise "
     "(10.A.3) ; son secret change au départ de l'un de ses utilisateurs "
     "(10.B.3). En magasin, la sécurité se joue sur la trace et la durée "
     "de vie du compte, pas sur la longueur du mot de passe."),

    ("Marc, intervenant d'un prestataire, est aussi titulaire de la carte de "
     "fidélité. À la fin de sa mission, son compte de l'annuaire principal "
     "est coupé. Son départ est-il traité ?",
     ("Non : il faut couper tous les comptes de son identité d'intervenant, "
      "VPN et autres annuaires compris, mais pas son compte client",
      "Oui : les autres annuaires se synchronisent d'eux-mêmes sur "
      "l'annuaire principal",
      "Non : il faut aussi couper son compte client, puisque c'est la même "
      "personne",
      "Oui, à condition de supprimer le compte plutôt que de le désactiver"),
     0, 2,
     "Une personne, deux identités : intervenant et client. Le départ "
     "concerne l'identité d'intervenant, donc tous ses comptes, où qu'ils "
     "soient ; le compte client relève d'une autre identité, qui n'a pas "
     "changé."),
)


def _question(rang, question, choices, answer, level, explanation):
    choices, answer = _tourner(choices, answer, rang)
    return qcm_pattern("iam_q%02d" % rang, rang, question, choices, answer,
                       level, explanation)


QCM = tuple(_question(number + 1, *entree)
            for number, entree in enumerate(QUESTIONS))


PATTERNS = one_line_per_blank((VOCABULAIRE, SOURCES, DROITS, MAGASIN)) + (
    UID, MUTATION, DEPART, PRESTATAIRE,
    PREDIRE_UID, PREDIRE_MUTATION, PREDIRE_DEPART, PREDIRE_PRESTATAIRE,
    BUG_EXPIRATION, BUG_CUMUL, BUG_SPONSOR, BUG_RECONCILIATION) + QCM

MODULE = Module(
    key="cyber_iam",
    title="IAM et cycle de vie des identités",
    level=3,
    summary="La gestion des identités du Groupement Alcyon : entité, "
            "identité et compte, sources qui font autorité, arrivée, "
            "mutation et départ, RBAC et ABAC, prestataires et magasins, "
            "réconciliation avec le SIRH.",
    keys=tuple(p.key for p in PATTERNS),
)
