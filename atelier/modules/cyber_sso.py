"""Module « Authentification, SSO et fédération », du chapitre Cybersécurité.

L'atelier S3 de la formation, toujours sur le Groupement Alcyon : les mots
de l'authentification, les facteurs face au faux site, les mots de passe
selon le NIST de 2025, OAuth 2.0, OpenID Connect et SAML, la lecture et la
vérification d'un jeton JWT, la durée de vie des sessions au départ d'un
salarié, le second facteur conditionnel et la fédération d'un partenaire.

Les exercices sont des **fiches d'analyse**, comme ceux des modules
`cyber_ebios` et `cyber_iam`, dont ils reprennent les outils. Les réglages
de Keycloak que l'atelier fait saisir y deviennent des règles écrites en
français, que les profils qui n'administrent pas Keycloak lisent aussi bien
que les autres :

- des **fiches de classement** (une ligne par menu) ;
- des **fiches de règles** : contrôler un jeton, dater la fin d'un accès,
  exiger un second facteur, juger un mot de passe. Les comptes et les
  jetons changent d'un tirage à l'autre ;
- des **prédictions** et des **diagnostics** sur ces mêmes fiches ;
- des **questions de cours**.

Les personnes, les jetons et les réglages sont inventés pour l'exercice :
on ne reprend ni les données ni les solutions de l'atelier.
"""

from ..engine import Module, Pattern, debug_pattern, one_line_per_blank, \
    qcm_pattern
from .cyber_ebios import CLASSEMENT, _choisir, _classement, _diagnostic, \
    _predire, lecon
from .cyber_iam import PREDIRE, _menu
from .qcm_docker import _tourner


def _h(texte):
    """« 14:05 » -> 845 : les règles comptent en minutes depuis minuit."""
    heures, minutes = texte.split(":")
    return int(heures) * 60 + int(minutes)


def _heure(minutes):
    """845 -> « 14 h 05 » : les fiches écrivent l'heure à la française."""
    return "%d h %02d" % divmod(minutes, 60)


# --------------------------------------------------------------------------
# Fiches de classement
# --------------------------------------------------------------------------

# Les quatre mots de base : qui l'on est, ce que l'on peut faire, une
# connexion pour plusieurs applications, une identité vérifiée ailleurs.
NOTION = {
    "authentification": "prouver que l'on est bien la personne que l'on dit "
                        "être",
    "autorisation": "décider de ce que cette personne a le droit de faire",
    "SSO": "une seule connexion ouvre plusieurs applications",
    "fédération": "accepter l'identité vérifiée par une autre organisation",
}

# Lignes A à D : un SSO, une authentification, une fédération, une
# autorisation.
EXEMPLES = (
    ("Inès ouvre le portail des paiements, puis l'entrepôt de données, sans "
     "retaper son mot de passe",
     "Keycloak vérifie le mot de passe de Paul dans l'annuaire, puis son "
     "second facteur",
     "Le portail laisse entrer un chauffeur de Logivia, dont le transporteur "
     "a lui-même vérifié l'identité",
     "Le portail refuse à un acheteur l'écran de validation des virements"),
    ("Le matin, une seule connexion donne à Hugo sa messagerie, l'intranet "
     "et le logiciel de paie",
     "Une trésorière pose son doigt sur le lecteur pour déverrouiller sa "
     "passkey",
     "Un auditeur entre avec le compte de son cabinet, que le portail "
     "d'Alcyon accepte",
     "Seul le groupe GRP-SAP-PAIEMENTS ouvre l'écran des virements"),
    ("Après sa connexion au portail, Emma ouvre le WMS sans qu'on lui "
     "redemande rien",
     "Le portail demande à Karim son mot de passe, puis les 6 chiffres de "
     "son application",
     "Le gérant d'un magasin entre avec le compte que lui a remis son "
     "second réseau",
     "Le WMS montre à un préparateur ses commandes, mais pas les écrans du "
     "chef d'équipe"),
)

_BLANKS, _ROWS = _classement(NOTION)

VOCABULAIRE = Pattern(
    key="sso_vocabulaire",
    name="Authentifier, autoriser, fédérer",
    brief="Ranger quatre situations : authentification, autorisation, SSO "
          "ou fédération ?",
    why="L'authentification dit qui vous êtes, l'autorisation dit ce que "
        "vous pouvez faire : les confondre, c'est donner des droits à une "
        "simple connexion.",
    lesson=lecon(
        *CLASSEMENT,
        "Le **SSO** évite de retaper son mot de passe d'une application à "
        "l'autre ; la **fédération** fait confiance à l'identité vérifiée "
        "par une autre organisation.",
        "Une connexion réussie ne donne aucun droit : les droits viennent "
        "des groupes et des rôles, décidés par Alcyon.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(EXEMPLES, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : les mots de l'authentification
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


# Ce qu'un faux site, qui relaie la saisie en direct au vrai, obtient de
# chaque facteur.
FACTEUR = {
    "mot de passe seul": "capturé par le faux site : à réserver aux comptes "
                         "à faible risque",
    "code par SMS": "capturé par le faux site, ou volé en détournant la "
                    "ligne : à remplacer",
    "code TOTP": "capturé par le faux site, valable 30 secondes : "
                 "l'attaquant entre s'il est rapide",
    "passkey ou clé FIDO2": "liée à l'adresse du vrai site : sur le faux, "
                            "elle ne répond pas",
}

# Lignes A à D : un code TOTP, une passkey ou une clé FIDO2, un mot de
# passe seul, un code par SMS.
CONNEXIONS = (
    ("Paul recopie les 6 chiffres que l'application de son téléphone "
     "renouvelle toutes les 30 secondes",
     "Une administratrice branche une YubiKey, puis la touche",
     "Un client entre sur le site de la carte de fidélité avec son "
     "identifiant et une phrase de passe",
     "Un adhérent reçoit 6 chiffres par message sur son téléphone, puis les "
     "saisit"),
    ("Le gérant ouvre son application d'authentification et recopie le "
     "nombre affiché",
     "Une trésorière déverrouille son ordinateur avec Windows Hello, sans "
     "rien taper d'autre",
     "Un préparateur entre sur l'intranet avec son mot de passe de 15 "
     "caractères, rien de plus",
     "Une acheteuse attend le message qui lui apporte 6 chiffres"),
    ("Le technicien du mainteneur saisit le nombre que son application "
     "change toutes les 30 secondes",
     "Un administrateur approche sa clé NFC du téléphone",
     "Une hôtesse ouvre son planning avec son mot de passe, sans autre "
     "vérification",
     "Un caissier tape les chiffres reçus par message sur son portable"),
)

_BLANKS, _ROWS = _classement(FACTEUR)

FACTEURS = Pattern(
    key="sso_facteurs",
    name="Le faux site",
    brief="Pour chaque connexion, quel facteur est en jeu, d'après ce qu'en "
          "obtient un faux site ?",
    why="Le faux site relaie en direct au vrai tout ce qu'on lui tape : "
        "seul un facteur lié à l'adresse du site lui résiste.",
    lesson=lecon(
        *CLASSEMENT,
        "Un **code TOTP** se calcule avec l'heure et une clé partagée par "
        "le téléphone et le serveur : un faux site le capture et le rejoue "
        "aussitôt.",
        "Avec **FIDO2**, le secret ne sort jamais de l'appareil, et la "
        "preuve est liée à l'adresse du site : on ne peut pas la donner au "
        "mauvais site. Une passkey est la même technique, gardée par le "
        "téléphone ou l'ordinateur.",
        "Tout second facteur vaut mieux que rien ; parmi eux, seul FIDO2 "
        "arrête le faux site.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(CONNEXIONS, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : les facteurs face au faux site
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Facteur de A : @a@
Facteur de B : @b@
Facteur de C : @c@
Facteur de D : @d@""",
    blanks=_BLANKS,
    ref={"a": "c", "b": "d", "c": "a", "d": "b"},
    rows=_ROWS,
    level=2,
)


# Ce qui circule, et pour qui.
PROTOCOLE = {
    "SAML 2.0": "une assertion XML signée, pour l'application qui ne connaît "
                "que lui",
    "OAuth 2.0, avec l'accord de l'utilisateur": "un access token : "
                                                 "l'application agit pour "
                                                 "lui, sans savoir qui est "
                                                 "devant l'écran",
    "OpenID Connect": "un ID token au format JWT : l'application sait qui "
                      "est connecté",
    "OAuth 2.0, client credentials": "un jeton court, obtenu avec le seul "
                                     "secret du client : aucun utilisateur",
}

# Lignes A à D : OpenID Connect, SAML, client credentials, OAuth 2.0 avec
# accord.
USAGES = (
    ("Le nouveau Portail Paiements, qui affiche le nom de la personne "
     "connectée",
     "Un progiciel de paie installé il y a quinze ans, dont l'éditeur ne "
     "propose ni OAuth ni OpenID Connect",
     "L'assistant d'IA qui lit les commandes chaque nuit, sans personne "
     "derrière",
     "Une application de notes de frais qui lit l'agenda d'un salarié, "
     "après qu'il a cliqué « Autoriser »"),
    ("Le bouton « Se connecter avec le compte Alcyon » du nouveau portail "
     "fournisseurs",
     "Le logiciel de trésorerie, dont la seule connexion unique possible "
     "date de 2005",
     "Le traitement qui envoie chaque soir les ventes des magasins à "
     "l'entrepôt de données",
     "Un tableur en ligne qui dépose un fichier dans l'espace de stockage "
     "d'un salarié, avec son accord"),
    ("Le nouveau WMS mobile, qui affiche le prénom du préparateur connecté",
     "Le logiciel de gestion des congés, dont l'éditeur ne propose ni OAuth "
     "ni OpenID Connect",
     "Le robot qui relève chaque heure les stocks par une API, sans "
     "utilisateur",
     "Une application de signature qui envoie un document depuis la "
     "messagerie d'un salarié, après son accord"),
)

_BLANKS, _ROWS = _classement(PROTOCOLE)

PROTOCOLES = Pattern(
    key="sso_protocoles",
    name="SAML, OAuth 2.0, OpenID Connect",
    brief="Pour chaque application, quel protocole, ou quel flux, choisir ?",
    why="L'erreur classique : se servir d'OAuth 2.0 seul pour savoir qui "
        "est connecté.",
    lesson=lecon(
        *CLASSEMENT,
        "**OAuth 2.0** autorise une application à agir, sans lui donner le "
        "mot de passe ; il ne dit pas qui est devant l'écran.",
        "**OpenID Connect** ajoute l'identité à OAuth 2.0 : c'est le choix "
        "de tout nouveau projet. **SAML** reste pour les progiciels qui ne "
        "connaissent que lui.",
        "Quand aucun utilisateur n'est là, le flux **client credentials** "
        "donne au traitement un jeton court, à ses propres droits, jamais "
        "le compte d'une personne.",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(USAGES, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : un protocole pour chaque application
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Protocole de A : @a@
Protocole de B : @b@
Protocole de C : @c@
Protocole de D : @d@""",
    blanks=_BLANKS,
    ref={"a": "c", "b": "a", "c": "d", "d": "b"},
    rows=_ROWS,
    level=2,
)


# Les jetons d'une connexion OpenID Connect, et le ticket qui les précède.
JETON = {
    "ID token": "dit à l'application qui est connecté",
    "access token": "dit à l'API ce que l'application peut faire, pour "
                    "quelques minutes",
    "refresh token": "en obtient de nouveaux sans redemander le mot de "
                     "passe",
    "code d'autorisation": "ticket à usage unique, valable une minute, "
                           "inutile sans le secret du client",
}

# Lignes A à D : le code d'autorisation, l'ID token, le refresh token,
# l'access token.
MOMENTS = (
    ("Ce que le navigateur d'Inès rapporte au portail, juste après sa "
     "saisie chez Keycloak",
     "Ce qui permet au portail d'afficher « Bonjour Inès »",
     "Ce que le portail présente à Keycloak quand son jeton d'accès arrive "
     "à expiration",
     "Ce que le portail joint à chaque appel à l'API des paiements"),
    ("Le ticket que Keycloak remet au navigateur, et que le portail échange "
     "aussitôt",
     "Le jeton où le portail lit le nom et l'identifiant de la personne",
     "Le jeton qui évite de retaper son mot de passe toutes les deux "
     "minutes",
     "Le jeton que l'API des virements contrôle avant d'exécuter une "
     "demande"),
    ("Ce qui arrive au WMS dans l'adresse de retour, après la connexion "
     "chez Keycloak",
     "Ce que le WMS lit pour savoir qu'Emma est connectée",
     "Ce que le WMS échange, sans rien demander à Emma, contre un nouveau "
     "jeton d'accès",
     "Ce que le WMS envoie à l'API des stocks pour lire les commandes"),
)

_BLANKS, _ROWS = _classement(JETON)

JETONS = Pattern(
    key="sso_jetons",
    name="Trois jetons et un ticket",
    brief="Une connexion en OpenID Connect : à chaque moment, quel jeton, "
          "ou quel ticket, circule ?",
    why="Le portail ne voit jamais le mot de passe : il ne reçoit que des "
        "jetons, chacun avec son usage.",
    lesson=lecon(
        *CLASSEMENT,
        "Le navigateur rapporte au portail un **code d'autorisation** ; le "
        "portail l'échange chez Keycloak, en direct, avec son propre "
        "secret. Volé seul, ce ticket ne sert à rien.",
        "En échange, Keycloak remet trois jetons : l'**ID token** (qui est "
        "connecté), l'**access token** (ce que l'on peut faire) et le "
        "**refresh token** (en obtenir de nouveaux).",
    ),
    dims=(("cas", 0, 2),),
    derive=_choisir(MOMENTS, ("ea", "eb", "ec", "ed")),
    tpl="""# Fiche : une connexion en OpenID Connect
A : @ea@
B : @eb@
C : @ec@
D : @ed@

Ce qui circule en A : @a@
Ce qui circule en B : @b@
Ce qui circule en C : @c@
Ce qui circule en D : @d@""",
    blanks=_BLANKS,
    ref={"a": "d", "b": "a", "c": "c", "d": "b"},
    rows=_ROWS,
    level=2,
)


# --------------------------------------------------------------------------
# Fiches de règles
# --------------------------------------------------------------------------

# Contrôle des jetons : heure du contrôle, puis six jetons (référence,
# signature, émetteur, destinataire, expiration). Chaque tirage compte une
# signature invalide, une absente, un émetteur seul faux, un destinataire
# seul faux et un jeton qui expire à l'heure exacte du contrôle.
EMETTEUR = "realms/alcyon"
DESTINATAIRE = "portail-paiements"

CONTROLES = (
    ("14:00",
     (("J-01", "valide", EMETTEUR, DESTINATAIRE, "14:04"),
      ("J-02", "absente", EMETTEUR, DESTINATAIRE, "14:03"),
      ("J-03", "valide", "realms/master", DESTINATAIRE, "14:05"),
      ("J-04", "invalide", EMETTEUR, DESTINATAIRE, "14:02"),
      ("J-05", "valide", EMETTEUR, "portail-wms", "14:05"),
      ("J-06", "valide", EMETTEUR, DESTINATAIRE, "14:00"))),
    ("09:30",
     (("J-11", "invalide", EMETTEUR, DESTINATAIRE, "09:31"),
      ("J-12", "valide", EMETTEUR, DESTINATAIRE, "09:30"),
      ("J-13", "valide", EMETTEUR, "portail-wms", "09:34"),
      ("J-14", "valide", EMETTEUR, DESTINATAIRE, "09:33"),
      ("J-15", "absente", EMETTEUR, DESTINATAIRE, "09:35"),
      ("J-16", "valide", "realms/master", DESTINATAIRE, "09:32"))),
    ("17:15",
     (("J-21", "valide", "realms/master", DESTINATAIRE, "17:18"),
      ("J-22", "valide", EMETTEUR, DESTINATAIRE, "17:15"),
      ("J-23", "absente", EMETTEUR, DESTINATAIRE, "17:16"),
      ("J-24", "valide", EMETTEUR, "portail-wms", "17:19"),
      ("J-25", "valide", EMETTEUR, DESTINATAIRE, "17:17"),
      ("J-26", "invalide", EMETTEUR, DESTINATAIRE, "17:20"))),
)


def _tableau_jetons(jetons):
    return "\n".join("%-6s %-10s %-15s %-18s %s"
                     % (ref, signature, iss, aud, _heure(_h(exp)))
                     for ref, signature, iss, aud, exp in jetons)


def _controle(table):
    def derive(p):
        maintenant, jetons = table[p["cas"]]
        return {"maintenant": _heure(_h(maintenant)),
                "tableau": _tableau_jetons(jetons)}
    return derive


# Règle 1 : quelles signatures refuser.
SIGNATURE = {
    "invalide ou absente": lambda s: s != "valide",
    "invalide": lambda s: s == "invalide",
    "absente": lambda s: s == "absente",
}

# Règle 2 : quels champs comparer à ce qui est attendu.
CHAMPS = {
    "l'émetteur ou le destinataire n'est pas celui attendu":
        lambda iss, aud: iss != EMETTEUR or aud != DESTINATAIRE,
    "l'émetteur n'est pas celui attendu": lambda iss, aud: iss != EMETTEUR,
    "le destinataire n'est pas celui attendu":
        lambda iss, aud: aud != DESTINATAIRE,
}

# Règle 3 : quelles heures d'expiration refuser.
EXPIRATION = {
    "antérieure ou égale à": lambda exp, t: exp <= t,
    "antérieure à": lambda exp, t: exp < t,
    "postérieure à": lambda exp, t: exp > t,
}


def verdicts(cas, signature, champs, expiration):
    maintenant, jetons = CONTROLES[cas]
    lignes = []
    for ref, sig, iss, aud, exp in jetons:
        if SIGNATURE[signature](sig):
            verdict = "refusé (règle 1)"
        elif CHAMPS[champs](iss, aud):
            verdict = "refusé (règle 2)"
        elif EXPIRATION[expiration](_h(exp), _h(maintenant)):
            verdict = "refusé (règle 3)"
        else:
            verdict = "accepté"
        lignes.append("%s : %s" % (ref, verdict))
    return lignes


JWT = Pattern(
    key="sso_jwt",
    name="Contrôler un jeton",
    brief="Choisir les règles qui font accepter au portail les seuls jetons "
          "qui lui sont vraiment destinés.",
    why="Un JWT est lisible par tous : l'application qui le reçoit doit le "
        "vérifier, pas seulement le lire.",
    lesson=lecon(
        "Un JWT est **signé, pas chiffré** : tout le monde lit son contenu, "
        "mais une modification casse la signature. Un jeton « sans "
        "signature » (alg: none) ne prouve rien.",
        "L'application vérifie la signature avec la clé publique de "
        "Keycloak, puis l'**émetteur** (iss), le **destinataire** (aud) et "
        "l'**heure d'expiration** (exp).",
        "Un jeton n'est valable qu'**avant** son heure d'expiration.",
    ),
    dims=(("cas", 0, 2),),
    derive=_controle(CONTROLES),
    tpl="""# Fiche : jetons reçus par le portail, contrôle de @maintenant@
Émetteur attendu     : realms/alcyon
Destinataire attendu : portail-paiements

Jeton  Signature  Émetteur        Destinataire       Expire à
@tableau@

Règle 1 : refuser si la signature est @j1@
Règle 2 : refuser si @j2@
Règle 3 : refuser si l'heure d'expiration est @j3@ l'heure du contrôle
Règle 4 : accepter sinon""",
    blanks={
        "j1": ("Règle 1", _menu(SIGNATURE)),
        "j2": ("Règle 2", _menu(CHAMPS)),
        "j3": ("Règle 3", _menu(EXPIRATION)),
    },
    ref={"j1": "a", "j2": "a", "j3": "a"},
    rows=lambda p, get: verdicts(p["cas"], get("j1")(p), get("j2")(p),
                                 get("j3")(p)),
    level=3,
)


# Fin d'un accès : durées du realm, puis quatre départs (compte, ouverture
# de la session, dernière activité, verrouillage, révocation). Chaque
# tirage compte une session qui finit à sa durée maximale, une qui finit
# par inactivité, une révoquée en cours et une déjà finie avant sa
# révocation.
JETON_MIN, INACTIVE_MIN, MAXIMALE_MIN = 2, 30, 8 * 60

FINS = (
    ("29/01/2027",
     (("pgarnier", "08:00", "18:00", "14:01", None),
      ("slefevre", "13:10", "13:40", "14:01", None),
      ("abenoit", "09:30", "20:00", "14:05", "14:06"),
      ("fcolin", "07:00", "12:00", "14:10", "14:12"))),
    ("26/02/2027",
     (("mrobin", "06:30", "09:00", "11:00", "11:02"),
      ("cdumont", "10:15", "23:00", "15:00", None),
      ("lgautier", "14:20", "15:10", "15:00", None),
      ("ybernard", "08:45", "19:30", "16:30", "16:31"))),
    ("31/03/2027",
     (("nperret", "12:00", "12:40", "13:00", None),
      ("tmasson", "11:00", "13:50", "13:45", "13:48"),
      ("jfabre", "05:50", "16:00", "13:00", None),
      ("ehuet", "09:00", "21:00", "13:30", "13:35"))),
)


def _tableau_fins(departs):
    return "\n".join("%-10s %-10s %-17s %-13s %s"
                     % (uid, _heure(_h(o)), _heure(_h(a)), _heure(_h(v)),
                        _heure(_h(r)) if r else "(aucune)")
                     for uid, o, a, v, r in departs)


def _fins(table):
    def derive(p):
        jour, departs = table[p["cas"]]
        return {"jour": jour, "tableau": _tableau_fins(departs)}
    return derive


# Ce que fait le verrouillage du compte à une session déjà ouverte.
VERROU = {
    "ne coupe pas la session déjà ouverte": None,
    "coupe la session au renouvellement suivant du jeton": JETON_MIN,
}

# Ce qui reste d'accès après la révocation.
APRES = {
    "la durée du jeton d'accès, au plus": JETON_MIN,
    "la durée de la session inactive, au plus": INACTIVE_MIN,
    "rien : il s'arrête aussitôt": 0,
}

# Sans révocation : quelle limite arrête la session.
LIMITES = {
    "la plus proche des deux : activité + session inactive, ouverture + "
    "session maximale":
        lambda o, a: min(a + INACTIVE_MIN, o + MAXIMALE_MIN),
    "ouverture + session maximale": lambda o, a: o + MAXIMALE_MIN,
    "activité + session inactive": lambda o, a: a + INACTIVE_MIN,
}


def fin_acces(departs, verrou, apres, limite):
    """L'heure, au plus tard, où chaque accès s'arrête."""
    lignes = []
    for uid, o, a, v, r in departs:
        fins = [LIMITES[limite](_h(o), _h(a))]
        if VERROU[verrou] is not None:
            fins.append(_h(v) + VERROU[verrou])
        if r:
            fins.append(_h(r) + APRES[apres])
        lignes.append("%s : accès jusqu'à %s" % (uid, _heure(min(fins))))
    return lignes


SESSION = Pattern(
    key="sso_session",
    name="Compte coupé, session vivante",
    brief="Choisir les règles qui donnent, pour chaque départ, l'heure où "
          "l'accès au portail s'arrête au plus tard.",
    why="Le compte est verrouillé, mais le navigateur est resté ouvert : "
        "l'accès dure tant que la session vit.",
    lesson=lecon(
        "Au renouvellement du jeton d'accès, Keycloak ne redemande pas le "
        "mot de passe : il se sert de la fiche qu'il garde en mémoire. Le "
        "verrouillage du compte n'y change rien.",
        "« Activité jusqu'à » : la dernière fois que le navigateur, resté "
        "ouvert, se sert du portail. La session s'arrête après 30 minutes "
        "sans activité, et 8 heures après son ouverture quoi qu'il arrive.",
        "La **révocation** coupe la session ; le jeton d'accès déjà remis "
        "reste valable jusqu'à son expiration : un jeton court, c'est une "
        "révocation qui agit vite.",
    ),
    dims=(("cas", 0, 2),),
    derive=_fins(FINS),
    tpl="""# Fiche : départs du @jour@, accès au portail
Jeton d'accès : 2 min · Session inactive : 30 min · Session maximale : 8 h

Compte     Ouverture  Activité jusqu'à  Verrouillé à  Sessions révoquées à
@tableau@

Le verrouillage du compte              : @k1@
Après la révocation, l'accès dure      : @k2@
Sans révocation, la session s'arrête à : @k3@
Résultat = pour chaque compte, l'heure où l'accès s'arrête au plus tard""",
    blanks={
        "k1": ("Verrouillage", _menu(VERROU)),
        "k2": ("Après la révocation", _menu(APRES)),
        "k3": ("Sans révocation", _menu(LIMITES)),
    },
    ref={"k1": "a", "k2": "a", "k3": "a"},
    rows=lambda p, get: fin_acces(FINS[p["cas"]][1], get("k1")(p),
                                  get("k2")(p), get("k3")(p)),
    level=3,
)


# Second facteur : la personne en poste à la trésorerie, puis cinq comptes
# (uid, groupe, code TOTP déjà enregistré). Chaque tirage compte un
# nouvel arrivant du groupe des paiements sans code, un autre membre de ce
# groupe avec un code, et un compte hors du groupe qui a un code.
PAIEMENTS = "GRP-SAP-PAIEMENTS"

SECONDS = (
    ("ilefort",
     (("ilefort", PAIEMENTS, True), ("mduval", PAIEMENTS, False),
      ("tleroy", "GRP-SAP-COMMANDES", True), ("abesson", PAIEMENTS, True),
      ("rmarin", "GRP-SAP-FACTURES", False))),
    ("gcharpentier",
     (("nvasseur", PAIEMENTS, True), ("gcharpentier", PAIEMENTS, True),
      ("lpicard", "GRP-WMS", False), ("bmeunier", PAIEMENTS, False),
      ("osanchez", "GRP-SAP-FACTURES", True))),
    ("hjacob",
     (("dlemoine", "GRP-SAP-COMMANDES", True), ("kroger", PAIEMENTS, False),
      ("hjacob", PAIEMENTS, True), ("vcolas", "GRP-INTRANET", False),
      ("wfleury", PAIEMENTS, True))),
)


def _tableau_seconds(comptes):
    return "\n".join("%-13s %-18s %s" % (uid, groupe, "oui" if code else "non")
                     for uid, groupe, code in comptes)


def _seconds(table):
    def derive(p):
        tresoriere, comptes = table[p["cas"]]
        return {"tresoriere": tresoriere,
                "tableau": _tableau_seconds(comptes)}
    return derive


# À qui le rôle mfa-obligatoire est donné.
ROLE = {
    "au groupe GRP-SAP-PAIEMENTS": lambda uid, groupe, tresoriere:
        groupe == PAIEMENTS,
    "à la personne en poste à la trésorerie": lambda uid, groupe, tresoriere:
        uid == tresoriere,
    "à tous les utilisateurs": lambda uid, groupe, tresoriere: True,
}

# Réglage de « Condition - user configured ».
CONFIGURE = {"Disabled": False, "Required": True}

# Flux de connexion actif.
FLUX = {"browser-mfa-paiements": True, "browser, le flux d'origine": False}


def connexions(cas, role, configure, flux):
    tresoriere, comptes = SECONDS[cas]
    lignes = []
    for uid, groupe, code in comptes:
        if not FLUX[flux] or not ROLE[role](uid, groupe, tresoriere) \
                or (CONFIGURE[configure] and not code):
            demande = "mot de passe seul"
        elif code:
            demande = "mot de passe, puis code TOTP"
        else:
            demande = "mot de passe, puis enregistrement d'un code TOTP"
        lignes.append("%s : %s" % (uid, demande))
    return lignes


MFA = Pattern(
    key="sso_mfa",
    name="Un second facteur pour payer",
    brief="Choisir les réglages qui exigent un second facteur de toute "
          "personne qui peut valider un paiement, et d'elle seule.",
    why="Le second facteur suit le risque : il doit s'appliquer à la "
        "fonction, pas à la personne qui l'occupe aujourd'hui.",
    lesson=lecon(
        "Un sous-flux conditionnel ne s'applique que si **toutes** ses "
        "conditions réglées sur Required sont vraies ; une condition "
        "réglée sur Disabled est ignorée.",
        "« Condition - user role » est vraie si la personne a le rôle "
        "indiqué ; « Condition - user configured », si elle a déjà "
        "enregistré un code TOTP.",
        "OTP Form demande le code ; à qui n'en a pas encore, elle impose "
        "d'en enregistrer un. Un flux ne sert que s'il est le flux de "
        "connexion actif.",
        "Un rôle donné au groupe suit la fonction : le prochain trésorier "
        "l'aura en entrant dans le groupe.",
    ),
    dims=(("cas", 0, 2),),
    derive=_seconds(SECONDS),
    tpl="""# Fiche : second facteur pour le Portail Paiements
Responsable de la trésorerie : @tresoriere@

Compte        Groupe             Code TOTP enregistré
@tableau@

Rôle mfa-obligatoire donné : @f1@
Sous-flux « Conditional 2FA » du flux browser-mfa-paiements :
  Condition - user role       : Required, rôle mfa-obligatoire
  Condition - user configured : @f2@
  OTP Form                    : Required
Flux de connexion actif : @f3@
Résultat = ce que la connexion demande à chaque compte""",
    blanks={
        "f1": ("Rôle mfa-obligatoire", _menu(ROLE)),
        "f2": ("Condition - user configured", _menu(CONFIGURE)),
        "f3": ("Flux de connexion actif", _menu(FLUX)),
    },
    ref={"f1": "a", "f2": "a", "f3": "a"},
    rows=lambda p, get: connexions(p["cas"], get("f1")(p), get("f2")(p),
                                   get("f3")(p)),
    level=4,
)


# Mots de passe : six comptes (uid, longueur, second facteur, présent dans
# la liste des mots de passe fuités, âge en jours, fuite signalée). Chaque
# tirage compte un mot de passe court avec second facteur, un de longueur
# moyenne sans, un fuité récent, une fuite signalée, et des mots de passe
# vieux de plus de 90 jours et de plus d'un an, sans fuite.
COMPTES = (
    (("pgarnier", 16, False, False, 400, False),
     ("ilefort", 9, True, False, 30, False),
     ("tleroy", 12, False, False, 20, False),
     ("abesson", 15, True, True, 10, False),
     ("rmarin", 18, False, False, 120, True),
     ("hdurand", 8, True, False, 200, False)),
    (("cdumont", 10, True, False, 150, False),
     ("lgautier", 20, False, False, 500, False),
     ("mrobin", 17, False, True, 15, False),
     ("ybernard", 11, False, False, 45, False),
     ("nvasseur", 14, True, False, 60, True),
     ("osanchez", 15, False, False, 95, False)),
    (("kroger", 13, False, False, 5, False),
     ("hjacob", 8, True, False, 380, False),
     ("wfleury", 22, False, False, 100, True),
     ("vcolas", 16, False, False, 250, False),
     ("dlemoine", 12, True, True, 40, False),
     ("ehuet", 15, False, False, 70, False)),
)


def _oui(valeur):
    return "oui" if valeur else "non"


def _tableau_comptes(comptes):
    return "\n".join("%-10s %-9d %-15s %-11s %-11d %s"
                     % (uid, longueur, _oui(mfa), _oui(fuite), age,
                        _oui(signale))
                     for uid, longueur, mfa, fuite, age, signale in comptes)


def _comptes(p):
    return {"tableau": _tableau_comptes(COMPTES[p["cas"]])}


# Règle 1 : la longueur minimale.
MINIMUM = {
    "15, ou 8 avec un second facteur": lambda mfa: 8 if mfa else 15,
    "8": lambda mfa: 8,
    "15": lambda mfa: 15,
}

# Règle 2 : quel mot de passe faire changer, quelle que soit sa longueur.
REGLE2 = {
    "figure dans la liste noire des mots de passe fuités":
        lambda fuite, age: fuite,
    "a plus de 90 jours": lambda fuite, age: age > 90,
    "a plus d'un an": lambda fuite, age: age > 365,
}

# Règle 3 : quand imposer un changement.
REGLE3 = {
    "une fuite de ce compte est signalée": lambda signale, age: signale,
    "le mot de passe a plus de 90 jours": lambda signale, age: age > 90,
    "le mot de passe a plus d'un an": lambda signale, age: age > 365,
}


def politique(cas, minimum, regle2, regle3):
    lignes = []
    for uid, longueur, mfa, fuite, age, signale in COMPTES[cas]:
        if longueur < MINIMUM[minimum](mfa):
            etat = "à changer (règle 1)"
        elif REGLE2[regle2](fuite, age):
            etat = "à changer (règle 2)"
        elif REGLE3[regle3](signale, age):
            etat = "à changer (règle 3)"
        else:
            etat = "conforme"
        lignes.append("%s : %s" % (uid, etat))
    return lignes


MOTS_DE_PASSE = Pattern(
    key="sso_mots_de_passe",
    name="Une politique de mots de passe à jour",
    brief="Choisir les règles qui appliquent aux mots de passe d'Alcyon les "
          "recommandations du NIST de 2025.",
    why="Imposer « un chiffre et un signe tous les 90 jours » produit "
        "Alcyon2027!, puis Alcyon2028! : la contrainte affaiblit le mot de "
        "passe.",
    lesson=lecon(
        "NIST SP 800-63B-4 (2025) : au moins **15 caractères** pour un mot "
        "de passe seul, **8** quand un second facteur l'accompagne.",
        "Aucune règle de composition, mais une **liste noire obligatoire** "
        ": les mots de passe déjà fuités sont refusés, quel que soit leur "
        "âge.",
        "On ne fait changer un mot de passe que s'il y a **un signe de "
        "fuite**, jamais à date fixe. L'ANSSI va dans le même sens, sauf "
        "pour les comptes à privilèges.",
    ),
    dims=(("cas", 0, 2),),
    derive=_comptes,
    tpl="""# Fiche : revue des mots de passe
Compte     Longueur  Second facteur  Liste noire Âge (jours) Fuite signalée
@tableau@

Règle 1 : à changer si la longueur est inférieure à @r1@
Règle 2 : à changer si le mot de passe @r2@
Règle 3 : à changer si @r3@
Règle 4 : conforme sinon""",
    blanks={
        "r1": ("Règle 1", _menu(MINIMUM)),
        "r2": ("Règle 2", _menu(REGLE2)),
        "r3": ("Règle 3", _menu(REGLE3)),
    },
    ref={"r1": "a", "r2": "a", "r3": "a"},
    rows=lambda p, get: politique(p["cas"], get("r1")(p), get("r2")(p),
                                  get("r3")(p)),
    level=2,
)


# --------------------------------------------------------------------------
# Prédictions
# --------------------------------------------------------------------------

PREDIRE_JWT = _predire(
    JWT,
    key="sso_predire_jwt",
    name="Prédire : le contrôle des jetons",
    why="Les règles s'appliquent dans l'ordre : la première qui refuse "
        "l'emporte.",
    level=3,
    output_format=("J-XX : accepté, ou refusé (règle N)",) * 6,
    rappel=PREDIRE,
)

PREDIRE_SESSION = _predire(
    SESSION,
    key="sso_predire_session",
    name="Prédire : la fin des accès",
    why="Pour chaque compte, la plus proche des heures où quelque chose "
        "arrête l'accès.",
    level=3,
    output_format=("compte : accès jusqu'à HH h MM",) * 4,
    rappel=PREDIRE,
)

PREDIRE_MFA = _predire(
    MFA,
    key="sso_predire_mfa",
    name="Prédire : le second facteur",
    why="Le flux actif, puis le rôle, puis le code déjà enregistré.",
    level=4,
    output_format=("compte : ce que la connexion demande",) * 5,
    rappel=PREDIRE,
)

PREDIRE_MOTS_DE_PASSE = _predire(
    MOTS_DE_PASSE,
    key="sso_predire_mots_de_passe",
    name="Prédire : la revue des mots de passe",
    why="La longueur minimale dépend du second facteur.",
    level=2,
    output_format=("compte : conforme, ou à changer (règle N)",) * 6,
    rappel=PREDIRE,
)


# --------------------------------------------------------------------------
# Diagnostics
# --------------------------------------------------------------------------

# Signature : chaque tirage compte un jeton à la signature invalide et un
# jeton sans signature, par ailleurs en règle.
JETONS_BUG = (
    ("10:00",
     (("J-31", "valide", EMETTEUR, DESTINATAIRE, "10:04"),
      ("J-32", "invalide", EMETTEUR, DESTINATAIRE, "10:03"),
      ("J-33", "valide", "realms/master", DESTINATAIRE, "10:05"),
      ("J-34", "absente", EMETTEUR, DESTINATAIRE, "10:02"))),
    ("15:40",
     (("J-41", "absente", EMETTEUR, DESTINATAIRE, "15:44"),
      ("J-42", "valide", EMETTEUR, DESTINATAIRE, "15:38"),
      ("J-43", "valide", EMETTEUR, DESTINATAIRE, "15:42"),
      ("J-44", "invalide", EMETTEUR, DESTINATAIRE, "15:41"))),
    ("08:20",
     (("J-51", "invalide", EMETTEUR, DESTINATAIRE, "08:24"),
      ("J-52", "valide", EMETTEUR, "portail-wms", "08:22"),
      ("J-53", "absente", EMETTEUR, DESTINATAIRE, "08:21"),
      ("J-54", "valide", EMETTEUR, DESTINATAIRE, "08:23"))),
)


def _jugements(cas, signature):
    maintenant, jetons = JETONS_BUG[cas]
    lignes = []
    for ref, sig, iss, aud, exp in jetons:
        if signature and sig != "valide":
            verdict = "refusé (signature)"
        elif iss != EMETTEUR:
            verdict = "refusé (émetteur)"
        elif aud != DESTINATAIRE:
            verdict = "refusé (destinataire)"
        elif _h(exp) <= _h(maintenant):
            verdict = "refusé (expiré)"
        else:
            verdict = "accepté"
        lignes.append("%s : %s" % (ref, verdict))
    return lignes


BUG_SIGNATURE = _diagnostic(debug_pattern(
    key="sso_bug_signature",
    name="Bug : les jetons acceptés",
    sujet="Cette fiche",
    but="n'accepter que les jetons émis par Keycloak pour le portail, "
        "encore valables et restés intacts",
    defaut="aucune règle ne vérifie la signature : un jeton modifié ou "
           "sans signature est accepté",
    dims=(("cas", 0, 2),),
    derive=_controle(JETONS_BUG),
    tpl="""# Fiche : jetons reçus par le portail, contrôle de @maintenant@
Émetteur attendu     : realms/alcyon
Destinataire attendu : portail-paiements

Jeton  Signature  Émetteur        Destinataire       Expire à
@tableau@

Refuser (émetteur)     si l'émetteur n'est pas celui attendu
Refuser (destinataire) si le destinataire n'est pas celui attendu
Refuser (expiré)       si l'heure d'expiration est passée, ou atteinte
Accepter sinon""",
    attendu=lambda p: _jugements(p["cas"], True),
    obtenu=lambda p: _jugements(p["cas"], False),
    diagnostics=(
        ("a", "Aucune règle ne vérifie la signature : un jeton modifié, ou "
              "sans signature, est lu puis accepté.",
         "Exact. Un JWT est lisible par tous, et n'importe qui peut en "
         "changer le contenu : seule la signature, vérifiée avec la clé "
         "publique de Keycloak, prouve qu'il vient de lui et n'a pas "
         "changé. Lire un jeton n'est pas le vérifier."),
        ("b", "Il faudrait d'abord déchiffrer le jeton avec la clé de "
              "Keycloak.",
         "Non : un JWT signé n'est pas chiffré, tout le monde le lit. C'est "
         "pour cela qu'il ne porte jamais de secret. Le déchiffrer ne "
         "dirait rien de son origine."),
        ("c", "La règle d'expiration devrait accepter un jeton qui expire à "
              "l'heure exacte du contrôle.",
         "Non : un jeton n'est valable qu'avant son heure d'expiration. Et "
         "aucun des jetons en écart n'expire à l'heure du contrôle."),
        ("d", "Le portail devrait suivre l'algorithme indiqué dans l'en-tête "
              "du jeton.",
         "Non, c'est l'inverse : l'application impose l'algorithme. Suivre "
         "l'en-tête, c'est accepter « alg: none », un jeton sans "
         "signature."),
    ),
    bonne="a",
    level=3,
))


# Départ sans révocation : chaque tirage compte des sessions qui vivent
# bien après le départ, et une déjà finie.
DEPARTS = (
    ("15/01/2027",
     (("sroux", "08:10", "17:00", "14:00"),
      ("bcaron", "13:00", "13:20", "14:00"),
      ("jmoulin", "10:00", "14:40", "14:00"))),
    ("22/01/2027",
     (("aperon", "07:45", "12:10", "11:30"),
      ("gblanc", "09:00", "19:00", "11:30"),
      ("cnoel", "06:00", "08:00", "11:30"))),
    ("05/02/2027",
     (("mtexier", "12:30", "22:00", "16:00"),
      ("lrenard", "15:00", "15:50", "16:00"),
      ("pduval", "08:00", "15:40", "16:00"))),
)


def _tableau_departs(departs):
    return "\n".join("%-10s %-10s %-17s %s"
                     % (uid, _heure(_h(o)), _heure(_h(a)), _heure(_h(v)))
                     for uid, o, a, v in departs)


def _departs(p):
    jour, departs = DEPARTS[p["cas"]]
    return {"jour": jour, "tableau": _tableau_departs(departs)}


def _acces(cas, revoquer):
    _jour, departs = DEPARTS[cas]
    lignes = []
    for uid, o, a, v in departs:
        fin = min(_h(a) + INACTIVE_MIN, _h(o) + MAXIMALE_MIN)
        if revoquer:
            fin = min(fin, _h(v) + JETON_MIN)
        lignes.append("%s : accès jusqu'à %s" % (uid, _heure(fin)))
    return lignes


BUG_DEPART = _diagnostic(debug_pattern(
    key="sso_bug_depart",
    name="Bug : couper l'accès au départ",
    sujet="Cette fiche",
    but="couper tout accès au portail au plus tard deux minutes après le "
        "départ d'un salarié",
    defaut="la fiche verrouille le compte et retire ses groupes, mais ne "
           "révoque pas les sessions ouvertes",
    dims=(("cas", 0, 2),),
    derive=_departs,
    tpl="""# Fiche : départs du @jour@, accès au portail
Jeton d'accès : 2 min · Session inactive : 30 min · Session maximale : 8 h

Compte     Ouverture  Activité jusqu'à  Départ à
@tableau@

Étape 1 : verrouiller le compte, à l'heure du départ
Étape 2 : retirer tous ses groupes
Fin de l'accès = la plus proche des deux heures :
                 activité + session inactive, ouverture + session maximale""",
    attendu=lambda p: _acces(p["cas"], True),
    obtenu=lambda p: _acces(p["cas"], False),
    diagnostics=(
        ("a", "Il manque une étape : révoquer les sessions ouvertes, juste "
              "après le verrouillage.",
         "Exact. Le verrouillage empêche une nouvelle connexion, pas le "
         "renouvellement d'une session déjà ouverte. Révoquer les sessions "
         "la coupe : il ne reste que le jeton d'accès déjà remis, deux "
         "minutes au plus. L'un ne remplace pas l'autre."),
        ("b", "Retirer les groupes devrait déjà couper l'accès : c'est "
              "l'étape 2 qui est mal faite.",
         "Non : au renouvellement du jeton, Keycloak se sert de la fiche "
         "qu'il garde en mémoire, groupes compris. Retirer les groupes ne "
         "coupe pas la session ouverte."),
        ("c", "Il faudrait supprimer le compte au lieu de le verrouiller.",
         "Non : supprimer efface la trace, et ne coupe pas davantage une "
         "session déjà ouverte."),
        ("d", "Il suffirait de ramener la session maximale à 30 minutes.",
         "Non : l'accès durerait encore jusqu'à 30 minutes, et tout le "
         "monde devrait se reconnecter sans cesse. Une durée ne remplace "
         "pas la révocation."),
    ),
    bonne="a",
    level=3,
))


# Fédération : comptes Alcyon, puis connexions venues de l'IdP de Logivia.
# Chaque tirage compte une connexion qui annonce l'identifiant d'un compte
# Alcyon sans le prouver.
FEDERATIONS = (
    ((("cdurand", "GRP-DIRECTION"),
      ("mpetit", "GRP-WMS")),
     (("L-01", "nali", None),
      ("L-02", "cdurand", False),
      ("L-03", "mpetit", True),
      ("L-04", "sroy", None))),
    ((("fmartel", "GRP-BANQUE"),
      ("rbonnet", "GRP-SAP-COMMANDES")),
     (("L-11", "rbonnet", True),
      ("L-12", "ividal", None),
      ("L-13", "fmartel", False))),
    ((("echevalier", "GRP-SAP-PAIEMENTS"),
      ("tgirard", "GRP-INTRANET")),
     (("L-21", "yleroux", None),
      ("L-22", "tgirard", False),
      ("L-23", "echevalier", False),
      ("L-24", "lmorin", None))),
)


def _federation(p):
    comptes, venues = FEDERATIONS[p["cas"]]
    return {
        "comptes": "\n".join("  %-11s %s" % c for c in comptes),
        "tableau": "\n".join("%-9s %-31s %s"
                             % (ref, uid, "-" if preuve is None
                                else _oui(preuve))
                             for ref, uid, preuve in venues),
    }


def _arrivees(cas, preuve_exigee):
    comptes, venues = FEDERATIONS[cas]
    groupes = dict(comptes)
    lignes = []
    for ref, uid, preuve in venues:
        if uid not in groupes:
            issue = "compte Logivia, GRP-LOGIVIA"
        elif preuve_exigee and not preuve:
            issue = "refusée, compte Alcyon non prouvé"
        else:
            issue = "compte %s, %s" % (uid, groupes[uid])
        lignes.append("%s : %s" % (ref, issue))
    return lignes


BUG_FEDERATION = _diagnostic(debug_pattern(
    key="sso_bug_federation",
    name="Bug : accueillir un partenaire",
    sujet="Cette fiche",
    but="accueillir les salariés de Logivia, connectés par leur propre "
        "fournisseur d'identité, avec les seuls droits prévus pour eux",
    defaut="la fiche relie deux comptes sur le seul identifiant annoncé "
           "par le partenaire",
    dims=(("cas", 0, 2),),
    derive=_federation,
    tpl="""# Fiche : connexions venues de l'IdP de Logivia
Comptes Alcyon :
@comptes@

Connexion Identifiant annoncé par Logivia Compte Alcyon prouvé
@tableau@

Règle 1 : si l'identifiant annoncé est celui d'un compte Alcyon, ouvrir ce
          compte
Règle 2 : sinon, créer un compte Logivia dans GRP-LOGIVIA""",
    attendu=lambda p: _arrivees(p["cas"], True),
    obtenu=lambda p: _arrivees(p["cas"], False),
    diagnostics=(
        ("a", "La règle 1 relie deux comptes sur le seul identifiant, que "
              "Logivia annonce sans qu'Alcyon puisse le vérifier.",
         "Exact. Un administrateur de Logivia peut annoncer n'importe quel "
         "identifiant, ou n'importe quelle adresse e-mail, et devenir ainsi "
         "n'importe qui chez Alcyon. "
         "Relier deux comptes exige de prouver que l'on possède le compte "
         "Alcyon : sans preuve, la connexion est refusée."),
        ("b", "Les connexions venues de Logivia devraient recevoir les "
              "groupes que Logivia leur donne.",
         "Non : le partenaire dit qui, nous décidons quoi. Aucun droit "
         "n'est hérité du partenaire ; un groupe dédié les reçoit."),
        ("c", "Keycloak devrait vérifier lui-même le mot de passe des "
              "salariés de Logivia.",
         "Non : Logivia vérifie ses mots de passe et coupe ses propres "
         "départs, c'est tout l'intérêt de la fédération."),
        ("d", "Il faudrait créer à l'avance, chez Alcyon, un compte pour "
              "chaque salarié de Logivia.",
         "Non : Alcyon ne saurait pas quand ils partent. L'identité reste "
         "gérée par le partenaire, qui connaît ses départs."),
    ),
    bonne="a",
    level=4,
))


# Longueur : chaque tirage compte un mot de passe de 8 à 14 caractères
# sans second facteur.
NOUVEAUX = (
    (("aperon", 12, False, False), ("gblanc", 9, True, False),
     ("cnoel", 16, False, True), ("sroux", 7, True, False)),
    (("mtexier", 18, False, False), ("lrenard", 10, False, False),
     ("pduval", 8, True, True), ("bcaron", 14, False, False)),
    (("jmoulin", 8, True, False), ("ehuet", 15, False, False),
     ("tmasson", 11, False, False), ("nperret", 20, True, True)),
)


def _nouveaux(p):
    return {"tableau": "\n".join("%-9s %-9d %-15s %s"
                                 % (uid, longueur, _oui(mfa), _oui(fuite))
                                 for uid, longueur, mfa, fuite
                                 in NOUVEAUX[p["cas"]])}


def _longueurs(cas, selon_facteur):
    lignes = []
    for uid, longueur, mfa, fuite in NOUVEAUX[cas]:
        minimum = (8 if mfa else 15) if selon_facteur else 8
        if longueur < minimum:
            verdict = "refusé (règle 1)"
        elif fuite:
            verdict = "refusé (règle 2)"
        else:
            verdict = "accepté"
        lignes.append("%s : %s" % (uid, verdict))
    return lignes


BUG_LONGUEUR = _diagnostic(debug_pattern(
    key="sso_bug_longueur",
    name="Bug : les nouveaux mots de passe",
    sujet="Cette fiche",
    but="n'accepter un nouveau mot de passe que s'il respecte les "
        "recommandations du NIST de 2025",
    defaut="le minimum de 8 caractères ne vaut qu'avec un second facteur ; "
           "seul, il en faut 15",
    dims=(("cas", 0, 2),),
    derive=_nouveaux,
    tpl="""# Fiche : contrôle des nouveaux mots de passe
Compte    Longueur  Second facteur  Liste noire
@tableau@

Règle 1 : refuser si la longueur est inférieure à 8
Règle 2 : refuser s'il figure dans la liste noire des mots de passe fuités
Règle 3 : accepter sinon""",
    attendu=lambda p: _longueurs(p["cas"], True),
    obtenu=lambda p: _longueurs(p["cas"], False),
    diagnostics=(
        ("a", "La règle 1 applique à tous le minimum de 8 caractères, qui "
              "ne vaut qu'avec un second facteur.",
         "Exact. Un mot de passe seul doit compter au moins 15 caractères ; "
         "8 suffisent quand un second facteur l'accompagne. La longueur "
         "minimale dépend donc de chaque compte."),
        ("b", "Il manque une règle de composition : une majuscule, un "
              "chiffre et un signe.",
         "Non : le NIST ne veut plus de règle de composition. Elle produit "
         "Alcyon2027!, puis Alcyon2028!, que les attaquants essaient en "
         "premier."),
        ("c", "Il manque un changement imposé tous les 90 jours.",
         "Non : on ne fait changer un mot de passe qu'en cas de fuite. Et "
         "l'écart porte sur un nouveau mot de passe accepté, pas sur son "
         "âge."),
        ("d", "La règle 2 est de trop : la liste des mots de passe fuités "
              "est facultative.",
         "Non : depuis 2025, cette liste noire est obligatoire. La retirer "
         "ferait accepter davantage de mots de passe, pas moins."),
    ),
    bonne="a",
    level=2,
))


# --------------------------------------------------------------------------
# Questions de cours
# --------------------------------------------------------------------------

# Chaque entrée : énoncé, propositions, rang de la bonne, niveau,
# explication. La bonne est écrite en premier, puis déplacée par
# `_tourner`.
QUESTIONS = (
    ("Laquelle de ces connexions est une authentification multifacteur ?",
     ("Un mot de passe, puis une clé FIDO2 que l'on touche",
      "Un mot de passe, puis la réponse à une question secrète",
      "Deux mots de passe différents, l'un après l'autre",
      "Un identifiant, puis un mot de passe"),
     0, 1,
     "Une MFA réunit des facteurs de natures différentes : ce que l'on "
     "sait, ce que l'on possède, ce que l'on est. Un mot de passe et une "
     "question secrète sont deux choses que l'on sait : un seul facteur, "
     "deux fois. L'identifiant n'est pas un facteur : il dit qui l'on "
     "prétend être."),

    ("Inès se connecte au portail en OpenID Connect. Qui voit son mot de "
     "passe ?",
     ("Le fournisseur d'identité seul : le portail ne reçoit que des jetons",
      "Le portail, qui le transmet au fournisseur d'identité",
      "Le portail et le fournisseur d'identité, qui le vérifient chacun",
      "Personne : le navigateur le remplace par un jeton avant l'envoi"),
     0, 2,
     "Le portail envoie Inès chez Keycloak, qui vérifie son mot de passe "
     "dans l'annuaire ; le portail ne reçoit qu'un ticket, puis des jetons. "
     "Une application qui ne voit jamais le mot de passe ne peut ni le "
     "garder ni le laisser fuir."),

    ("À quoi sert PKCE, dans la connexion du portail en OpenID Connect ?",
     ("À rendre inutile un code d'autorisation intercepté : seul celui qui "
      "a lancé la connexion peut l'échanger",
      "À chiffrer le contenu des jetons",
      "À remplacer le mot de passe par une clé",
      "À raccourcir la durée de la session"),
     0, 3,
     "Au départ, l'application tire un secret au hasard et n'en envoie "
     "qu'une empreinte ; à l'échange du code, elle doit montrer le secret "
     "lui-même. Un code intercepté en chemin ne sert donc à rien. PKCE ne "
     "chiffre rien et ne touche pas à la session."),

    ("Pour un virement important, le portail demande à Keycloak une "
     "connexion renforcée, avec second facteur. Que doit-il faire quand "
     "Inès revient ?",
     ("Vérifier dans le jeton signé que le niveau obtenu, acr, est bien le "
      "niveau renforcé",
      "Rien : demander le niveau renforcé suffit à l'obtenir",
      "Redemander lui-même le mot de passe d'Inès",
      "Vérifier que le jeton a été émis il y a moins de deux minutes"),
     0, 4,
     "Demander un niveau ne garantit pas de l'obtenir : la demande passe "
     "par le navigateur, et le flux peut être mal réglé. Le jeton signé "
     "dit le niveau réellement atteint, dans acr : c'est lui que "
     "l'application vérifie avant de payer. Elle, ne voit jamais le mot de "
     "passe."),
)


def _question(rang, question, choices, answer, level, explanation):
    choices, answer = _tourner(choices, answer, rang)
    return qcm_pattern("sso_q%02d" % rang, rang, question, choices, answer,
                       level, explanation)


QCM = tuple(_question(number + 1, *entree)
            for number, entree in enumerate(QUESTIONS))


PATTERNS = one_line_per_blank((VOCABULAIRE, FACTEURS, PROTOCOLES, JETONS)) + (
    JWT, SESSION, MFA, MOTS_DE_PASSE,
    PREDIRE_JWT, PREDIRE_SESSION, PREDIRE_MFA, PREDIRE_MOTS_DE_PASSE,
    BUG_SIGNATURE, BUG_DEPART, BUG_FEDERATION, BUG_LONGUEUR) + QCM

MODULE = Module(
    key="cyber_sso",
    title="Authentification, SSO et fédération",
    level=3,
    summary="L'authentification au Groupement Alcyon : facteurs et faux "
            "site, mots de passe selon le NIST, OAuth 2.0, OpenID Connect "
            "et SAML, contrôle d'un jeton JWT, sessions au départ, second "
            "facteur conditionnel, fédération d'un partenaire.",
    keys=tuple(p.key for p in PATTERNS),
)
