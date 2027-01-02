"""Module « Séance 1 : Atelier maintenance », du chapitre Base de données.

La première séance du cours de gestion des données : lire le modèle
d'une base de maintenance, filtrer et trier, compter avec et sans les
NULL, relier les tables avec JOIN et LEFT JOIN, regrouper avec GROUP BY
et HAVING, chiffrer des arrêts, et se méfier du double comptage.

Les exercices sont des **requêtes SQL** sur une petite base inventée, la
Conserverie Alvéa. Elle reprend le modèle de l'atelier (ligne, machine,
panne, intervention, technicien, pièce, pièce utilisée), pas ses
données. Chaque exercice montre en commentaire le contenu des tables
qu'il interroge : la sortie se lit et se prédit à la main.

La sortie n'est pas recalculée de tête : la requête choisie est
réellement exécutée, avec SQLite, sur cette base chargée en mémoire.
Les requêtes n'utilisent que du SQL commun à SQLite et à MySQL 8, le
moteur de l'atelier, et donnent le même résultat sur les deux.
"""

import sqlite3

from ..engine import Module, Pattern, _opts, debug_pattern, predict_from, \
    qcm_pattern
from .qcm_docker import _tourner


# --------------------------------------------------------------------------
# La base de la Conserverie Alvéa
# --------------------------------------------------------------------------

# Chaque table : ses colonnes, puis ses lignes. Les durées sont des
# multiples de 0,5 h et toutes différentes : les sommes restent exactes,
# et un tri sur la durée ne laisse aucun ex aequo.
TABLES = {
    "ligne": (
        ("id", "nom", "cout_arret_heure"),
        ((1, "Conditionnement", 600), (2, "Cuisson", 900),
         (3, "Préparation", 300)),
    ),
    "machine": (
        ("id", "code", "ligne_id", "criticite"),
        ((1, "AUT-01", 2, "A"), (2, "AUT-02", 2, "A"), (3, "REF-01", 2, "B"),
         (4, "SER-01", 1, "B"), (5, "ETI-01", 1, "C"), (6, "PAL-01", 1, "B"),
         (7, "MEL-01", 3, "A"), (8, "DOS-01", 3, "B"), (9, "LAV-01", 3, "C")),
    ),
    "panne": (
        ("id", "machine_id", "debut", "duree_arret_h", "cause"),
        ((1, 1, "2026-01-14 06:10", 12.5, "Électrique"),
         (2, 4, "2026-02-03 14:20", 1.5, "Mécanique"),
         (3, 4, "2026-02-19 09:05", 0.5, "Usure"),
         (4, 7, "2026-03-11 22:40", 3.0, "Électrique"),
         (5, 1, "2026-04-02 07:30", 8.0, "Usure"),
         (6, 6, "2026-05-21 11:15", 2.5, "Mécanique"),
         (7, 4, "2026-06-09 16:50", 1.0, "Électrique"),
         (8, 2, "2026-07-17 05:25", 6.5, "Électrique"),
         (9, 8, "2026-08-28 13:00", 4.0, "Usure"),
         (10, 4, "2026-09-30 10:35", 2.0, "Usure"),
         (11, 7, "2026-10-22 18:05", 5.5, "Mécanique"),
         (12, 6, "2026-11-26 08:45", None, "Électrique"),
         (13, 1, "2026-12-08 12:20", None, "Mécanique"),
         (14, 8, "2026-12-21 09:30", None, "Usure")),
    ),
    "technicien": (
        ("id", "nom", "prenom"),
        ((1, "Arnaud", "Lise"), (2, "Besson", "Karim"),
         (3, "Cordier", "Maëlle"), (4, "Diallo", "Sékou")),
    ),
    "intervention": (
        ("id", "panne_id", "technicien_id", "duree_h"),
        ((1, 1, 1, 4.0), (2, 1, 2, 3.5), (3, 1, 3, 5.0), (4, 2, 2, 1.0),
         (5, 4, 1, 2.5), (6, 5, 1, 3.0), (7, 5, 3, 4.5), (8, 6, 2, 2.0),
         (9, 7, 2, 1.0), (10, 8, 3, 5.5), (11, 9, 1, 3.5), (12, 10, 2, 1.5),
         (13, 11, 3, 2.0), (14, 11, 1, 3.0), (15, 12, 2, 1.5),
         (16, 13, 3, 2.5), (17, 14, 1, 1.0)),
    ),
    "piece": (
        ("id", "reference", "prix_unitaire"),
        ((1, "JNT-10", 12), (2, "MOT-55", 640), (3, "CAP-02", 85),
         (4, "COU-30", 48), (5, "VAN-07", 210)),
    ),
    "piece_utilisee": (
        ("intervention_id", "piece_id", "quantite"),
        ((1, 2, 1), (1, 1, 4), (3, 3, 2), (4, 4, 1), (5, 3, 1), (6, 1, 6),
         (7, 4, 2), (8, 4, 1), (10, 3, 1), (10, 1, 2), (11, 1, 3),
         (13, 4, 1), (14, 2, 1)),
    ),
}

# Les types, pour créer les tables (SQLite ici, MySQL pour la vérification).
TYPES = {
    "debut": "DATETIME", "duree_arret_h": "DECIMAL(4,1)",
    "duree_h": "DECIMAL(4,1)", "code": "VARCHAR(10)", "nom": "VARCHAR(40)",
    "prenom": "VARCHAR(40)", "cause": "VARCHAR(20)", "criticite": "CHAR(1)",
    "reference": "VARCHAR(10)",
}


def schema(moteur="sqlite"):
    """Les CREATE TABLE et INSERT de la base, en SQL commun.

    SQLite range `3.0` comme l'entier 3 dans une colonne DECIMAL : les
    durées y sont donc en REAL, pour s'afficher `3.0` comme sous MySQL.
    """
    out = []
    for table, (colonnes, lignes) in TABLES.items():
        types = [TYPES.get(c, "INT") for c in colonnes]
        if moteur == "sqlite":
            types = ["REAL" if t.startswith("DECIMAL") else t for t in types]
        out.append("CREATE TABLE %s (%s);" % (table, ", ".join(
            "%s %s" % ct for ct in zip(colonnes, types))))
        for ligne in lignes:
            out.append("INSERT INTO %s VALUES (%s);" % (table, ", ".join(
                "NULL" if v is None else repr(v) if isinstance(v, str)
                else str(v) for v in ligne)))
    return "\n".join(out)


def _valeur(v):
    if v is None:
        return "NULL"
    if isinstance(v, float):
        return "%.1f" % v
    return str(v)


def executer(sql):
    """Exécute la requête sur la base, et rend son résultat ligne à ligne.

    La première ligne donne les noms des colonnes, les suivantes les
    valeurs, séparées par « | ». Une requête sans résultat l'écrit.
    """
    base = sqlite3.connect(":memory:")
    try:
        base.executescript(schema())
        curseur = base.execute(sql)
        lignes = curseur.fetchall()
        entete = " | ".join(d[0] for d in curseur.description)
    finally:
        base.close()
    if not lignes:
        return [entete, "(aucune ligne)"]
    return [entete] + [" | ".join(_valeur(v) for v in ligne)
                       for ligne in lignes]


def _montrer(*tables):
    """Le contenu des tables, en commentaire SQL, colonnes alignées."""
    blocs = []
    for table in tables:
        colonnes, lignes = TABLES[table]
        cellules = [list(colonnes)] + [[_valeur(v) for v in ligne]
                                       for ligne in lignes]
        largeurs = [max(len(r[i]) for r in cellules)
                    for i in range(len(colonnes))]
        texte = ["-- table %s" % table]
        for rang in cellules:
            texte.append("--   " + "  ".join(
                v.ljust(w) for v, w in zip(rang, largeurs)).rstrip())
        blocs.append("\n".join(texte))
    return "\n--\n".join(blocs)


def _requete(tpl, params, get, blanks):
    sql = tpl
    for nom, valeur in params.items():
        sql = sql.replace("@%s@" % nom, str(valeur))
    for blank in blanks:
        sql = sql.replace("@%s@" % blank, get(blank)())
    # Les tables montrées en commentaire ne gênent pas SQLite.
    return sql


def _lignes(tpl, blanks):
    return lambda params, get: executer(_requete(tpl, params, get, blanks))


def _fragments(*textes):
    """Un menu de fragments SQL : chaque option rend son propre texte."""
    return _opts(*[(lettre, texte, (lambda t=texte: t))
                   for lettre, texte in zip("abcd", textes)])


def _cas(n):
    return (("cas", 0, n - 1),)


# --------------------------------------------------------------------------
# Trier et limiter
# --------------------------------------------------------------------------

TRI_TPL = _montrer("panne") + """

-- Les @n@ pannes les plus longues, de la plus longue à la plus courte
SELECT id, machine_id, duree_arret_h
FROM panne
ORDER BY @colonne@ @sens@, id
LIMIT @n@;"""

TRI = Pattern(
    key="sql_tri",
    name="Les pannes les plus longues",
    brief="Afficher les pannes les plus longues, de la plus longue à la plus "
          "courte, et seulement les premières.",
    why="Trier puis couper : le geste de base de tout classement.",
    lesson=(
        "`ORDER BY colonne DESC` trie du plus grand au plus petit ; `ASC`, "
        "le sens par défaut, fait l'inverse.",
        "`LIMIT n` garde les n premières lignes, **après** le tri.",
        "Une panne en cours a une durée `NULL` : en `DESC`, elle part à la "
        "fin.",
    ),
    dims=_cas(4),
    derive=lambda p: {"n": (3, 4, 5, 6)[p["cas"]]},
    tpl=TRI_TPL,
    blanks={
        "colonne": ("Colonne de tri", _fragments(
            "duree_arret_h", "id", "debut", "machine_id, id")),
        "sens": ("Sens du tri", _fragments("DESC", "ASC")),
    },
    ref={"colonne": "a", "sens": "a"},
    rows=_lignes(TRI_TPL, ("colonne", "sens")),
    level=1,
)


# --------------------------------------------------------------------------
# Le bilan d'une cause
# --------------------------------------------------------------------------

CAUSES = ("Électrique", "Mécanique", "Usure")

BILAN_TPL = _montrer("panne") + """

-- Le bilan d'une cause, sur une seule ligne
SELECT @total@ AS nb_pannes,
       @terminees@ AS nb_terminees,
       @moyenne@ AS duree_moyenne
FROM panne
WHERE cause = '@cause@';"""

BILAN = Pattern(
    key="sql_bilan",
    name="Le bilan d'une cause",
    brief="Pour une cause de panne, compter toutes les pannes, puis celles "
          "qui sont terminées, et donner leur durée moyenne à 0,1 h près.",
    why="Une panne en cours n'a pas de durée : elle compte, mais pas "
        "partout.",
    lesson=(
        "`COUNT(*)` compte les lignes. `COUNT(colonne)` saute celles où la "
        "colonne vaut `NULL`.",
        "Une panne terminée a une durée : `COUNT(duree_arret_h)` compte les "
        "pannes terminées.",
        "`AVG` ignore aussi les `NULL` : la moyenne porte sur les pannes "
        "terminées. `ROUND(x, 1)` arrondit au dixième.",
    ),
    dims=_cas(len(CAUSES)),
    derive=lambda p: {"cause": CAUSES[p["cas"]]},
    tpl=BILAN_TPL,
    blanks={
        "total": ("Toutes les pannes", _fragments(
            "COUNT(*)", "COUNT(duree_arret_h)", "SUM(duree_arret_h)",
            "COUNT(DISTINCT cause)")),
        "terminees": ("Les pannes terminées", _fragments(
            "COUNT(duree_arret_h)", "COUNT(*)", "COUNT(cause)",
            "SUM(duree_arret_h)")),
        "moyenne": ("La durée moyenne", _fragments(
            "ROUND(AVG(duree_arret_h), 1)", "ROUND(SUM(duree_arret_h), 1)",
            "ROUND(MAX(duree_arret_h), 1)", "ROUND(MIN(duree_arret_h), 1)")),
    },
    ref={"total": "a", "terminees": "a", "moyenne": "a"},
    rows=_lignes(BILAN_TPL, ("total", "terminees", "moyenne")),
    level=2,
)


# --------------------------------------------------------------------------
# Relier trois tables
# --------------------------------------------------------------------------

JOINTURE_TPL = _montrer("ligne", "machine", "panne") + """

-- Les pannes de plus de @seuil@ h, avec le code de la machine et sa ligne
SELECT m.code, l.nom AS ligne, p.duree_arret_h
FROM panne p
JOIN machine m ON @on_machine@
JOIN ligne l ON @on_ligne@
WHERE p.duree_arret_h > @seuil@
ORDER BY p.duree_arret_h DESC, m.code, ligne;"""

JOINTURE = Pattern(
    key="sql_jointure",
    name="Relier trois tables",
    brief="Afficher les pannes longues avec le code de la machine et le nom "
          "de sa ligne, en passant par les clés étrangères.",
    why="De la panne à la ligne, il faut passer par la machine : deux "
        "flèches, deux JOIN.",
    lesson=(
        "Une clé étrangère contient la clé primaire d'une autre table : "
        "`panne.machine_id` désigne `machine.id`.",
        "Après `ON`, toujours la même forme : la clé primaire d'un côté, "
        "la clé étrangère de l'autre.",
        "Une condition `ON` fausse ne donne aucune erreur : seulement un "
        "résultat absurde.",
    ),
    dims=_cas(4),
    derive=lambda p: {"seuil": (3, 5, 2, 4)[p["cas"]]},
    tpl=JOINTURE_TPL,
    blanks={
        "on_machine": ("Condition vers machine", _fragments(
            "m.id = p.machine_id", "m.id = p.id", "m.ligne_id = p.machine_id",
            "m.id = p.machine_id + 1")),
        "on_ligne": ("Condition vers ligne", _fragments(
            "l.id = m.ligne_id", "l.id = m.id", "l.id = p.id",
            "l.id = p.machine_id")),
    },
    ref={"on_machine": "a", "on_ligne": "a"},
    rows=_lignes(JOINTURE_TPL, ("on_machine", "on_ligne")),
    level=2,
)


# --------------------------------------------------------------------------
# Les machines sans panne
# --------------------------------------------------------------------------

SANS_PANNE_TPL = _montrer("machine", "panne") + """

-- Les machines qui n'ont jamais eu de panne
SELECT m.code
FROM machine m
@jointure@ panne p ON p.machine_id = m.id
WHERE @test@
ORDER BY m.code;"""

SANS_PANNE = Pattern(
    key="sql_sans_panne",
    name="Les machines sans panne",
    brief="Lister les machines qui n'ont jamais eu de panne.",
    why="Les mots « jamais » et « aucun » annoncent presque toujours un "
        "LEFT JOIN.",
    lesson=(
        "`LEFT JOIN` garde **toutes** les lignes de la table de gauche. "
        "Une machine sans panne reste, avec des `NULL` à la place de la "
        "panne.",
        "On garde ensuite ces lignes-là : `p.id IS NULL`. Rien n'est égal à "
        "`NULL`, pas même `NULL` : `= NULL` ne trouve jamais rien.",
        "Tester `p.duree_arret_h` serait faux : elle vaut aussi `NULL` pour "
        "une panne en cours.",
    ),
    tpl=SANS_PANNE_TPL,
    blanks={
        "jointure": ("Type de jointure", _fragments("LEFT JOIN", "JOIN")),
        "test": ("Condition", _fragments(
            "p.id IS NULL", "p.duree_arret_h IS NULL", "p.id = NULL",
            "p.id IS NOT NULL")),
    },
    ref={"jointure": "a", "test": "a"},
    rows=_lignes(SANS_PANNE_TPL, ("jointure", "test")),
    level=2,
)


# --------------------------------------------------------------------------
# Regrouper par machine
# --------------------------------------------------------------------------

GROUPES_TPL = _montrer("machine", "panne") + """

-- Pannes et heures d'arrêt par machine, pour les machines retenues
SELECT m.code, COUNT(*) AS nb_pannes, SUM(p.duree_arret_h) AS heures
FROM panne p
JOIN machine m ON m.id = p.machine_id
GROUP BY m.code
HAVING @agregat@ >= 2
ORDER BY @tri@;"""

GROUPES = Pattern(
    key="sql_groupes",
    name="Regrouper par machine",
    brief="Pour chaque machine, compter les pannes et additionner les heures "
          "d'arrêt ; ne garder que les machines qui ont au moins deux "
          "pannes, de la plus arrêtée à la moins arrêtée.",
    why="« Par machine » annonce un GROUP BY ; « au moins » sur un paquet, "
        "un HAVING.",
    lesson=(
        "`GROUP BY m.code` fait un paquet par machine. Dans le `SELECT`, "
        "une colonne est soit dans le `GROUP BY`, soit dans un calcul.",
        "`WHERE` trie les lignes **avant** les paquets, `HAVING` trie les "
        "paquets **après** : `HAVING COUNT(*) >= 2`.",
        "Plus de pannes ne veut pas dire plus d'heures d'arrêt.",
    ),
    tpl=GROUPES_TPL,
    blanks={
        "agregat": ("Ce que l'on compare au seuil", _fragments(
            "COUNT(*)", "SUM(p.duree_arret_h)", "MAX(p.duree_arret_h)",
            "COUNT(p.duree_arret_h)")),
        "tri": ("Ordre des lignes", _fragments(
            "heures DESC", "nb_pannes DESC, m.code", "m.code",
            "heures ASC")),
    },
    ref={"agregat": "a", "tri": "a"},
    rows=_lignes(GROUPES_TPL, ("agregat", "tri")),
    level=3,
)


# --------------------------------------------------------------------------
# Toutes les machines d'une ligne
# --------------------------------------------------------------------------

TOUTES_TPL = _montrer("machine", "panne") + """

-- Toutes les machines de la ligne @ligne@, même sans panne, et leurs pannes
SELECT m.code, @compte@ AS nb_pannes
FROM machine m
@jointure@ panne p ON p.machine_id = m.id
WHERE m.ligne_id = @ligne@
GROUP BY m.code
ORDER BY m.code;"""

TOUTES = Pattern(
    key="sql_toutes",
    name="Toutes les machines d'une ligne",
    brief="Compter les pannes de chaque machine d'une ligne, sans oublier "
          "celles qui n'en ont aucune.",
    why="« Même sans panne » : LEFT JOIN, puis un compte qui sait dire "
        "zéro.",
    lesson=(
        "`LEFT JOIN` garde la machine sans panne, avec une ligne de `NULL`.",
        "`COUNT(*)` compte cette ligne : la machine aurait 1 panne. "
        "`COUNT(p.id)` saute le `NULL` : elle en a bien 0.",
        "Un simple `JOIN` ferait disparaître la machine du résultat.",
    ),
    dims=_cas(3),
    derive=lambda p: {"ligne": p["cas"] + 1},
    tpl=TOUTES_TPL,
    blanks={
        "compte": ("Le compte", _fragments(
            "COUNT(p.id)", "COUNT(*)", "COUNT(m.id)",
            "COUNT(p.duree_arret_h)")),
        "jointure": ("Type de jointure", _fragments("LEFT JOIN", "JOIN")),
    },
    ref={"compte": "a", "jointure": "a"},
    rows=_lignes(TOUTES_TPL, ("compte", "jointure")),
    level=3,
)


# --------------------------------------------------------------------------
# Le coût des arrêts par ligne
# --------------------------------------------------------------------------

COUT_TPL = _montrer("ligne", "machine", "panne") + """

-- Les heures d'arrêt et leur coût, par ligne de production
SELECT l.nom AS ligne,
       SUM(p.duree_arret_h) AS heures,
       @cout@ AS cout
FROM panne p
JOIN machine m ON m.id = p.machine_id
JOIN ligne l ON l.id = m.ligne_id
GROUP BY l.nom
ORDER BY @tri@, ligne;"""

COUT = Pattern(
    key="sql_cout",
    name="Le coût des arrêts par ligne",
    brief="Pour chaque ligne, additionner les heures d'arrêt et ce qu'elles "
          "coûtent, puis classer les lignes de la plus coûteuse à la moins "
          "coûteuse.",
    why="La ligne la plus arrêtée n'est pas forcément celle qui coûte le "
        "plus.",
    lesson=(
        "Chaque panne coûte sa durée fois le coût horaire de sa ligne : "
        "`p.duree_arret_h * l.cout_arret_heure`.",
        "`SUM` additionne ces montants, panne par panne, dans chaque "
        "paquet.",
        "L'ordre suit l'indicateur choisi : les heures et les euros ne "
        "classent pas les lignes de la même façon.",
    ),
    tpl=COUT_TPL,
    blanks={
        "cout": ("Le coût", _fragments(
            "SUM(p.duree_arret_h * l.cout_arret_heure)",
            "SUM(l.cout_arret_heure)",
            "COUNT(*) * MAX(l.cout_arret_heure)",
            "SUM(p.duree_arret_h) + MAX(l.cout_arret_heure)")),
        "tri": ("Ordre des lignes", _fragments(
            "cout DESC", "heures DESC", "ligne", "cout ASC")),
    },
    ref={"cout": "a", "tri": "a"},
    rows=_lignes(COUT_TPL, ("cout", "tri")),
    level=3,
)


# --------------------------------------------------------------------------
# Le coût des pièces par machine
# --------------------------------------------------------------------------

PIECES_TPL = _montrer("panne", "intervention", "piece_utilisee",
                      "piece") + """

-- Les @n@ machines qui ont coûté le plus en pièces
SELECT m.code, SUM(@montant@) AS cout_pieces
FROM machine m
JOIN panne p ON p.machine_id = m.id
JOIN intervention i ON i.panne_id = p.id
JOIN piece_utilisee u ON @on_piece@
JOIN piece pi ON pi.id = u.piece_id
GROUP BY m.code
ORDER BY cout_pieces DESC, m.code
LIMIT @n@;"""

PIECES = Pattern(
    key="sql_pieces",
    name="Le coût des pièces par machine",
    brief="De la machine au prix des pièces : cinq tables, quatre flèches. "
          "Afficher les machines qui ont coûté le plus en pièces.",
    why="Le chemin du schéma se suit flèche par flèche, sans en sauter "
        "une.",
    lesson=(
        "Le prix des pièces d'une machine passe par ses pannes, leurs "
        "interventions, les pièces utilisées, et enfin la pièce.",
        "`piece_utilisee` est une **table de liaison** : elle relie une "
        "intervention à une pièce, avec une quantité.",
        "Le montant d'une ligne : `u.quantite * pi.prix_unitaire`.",
    ),
    dims=_cas(3),
    derive=lambda p: {"n": (3, 2, 4)[p["cas"]]},
    tpl=PIECES_TPL,
    blanks={
        "montant": ("Le montant", _fragments(
            "u.quantite * pi.prix_unitaire", "pi.prix_unitaire", "u.quantite",
            "u.quantite + pi.prix_unitaire")),
        "on_piece": ("Condition vers piece_utilisee", _fragments(
            "u.intervention_id = i.id", "u.intervention_id = p.id",
            "u.piece_id = i.id", "u.intervention_id = m.id")),
    },
    ref={"montant": "a", "on_piece": "a"},
    rows=_lignes(PIECES_TPL, ("montant", "on_piece")),
    level=4,
)


# --------------------------------------------------------------------------
# Prédictions
# --------------------------------------------------------------------------

# La première ligne d'une sortie : les noms des colonnes.
ENTETE = "<noms des colonnes, séparés par | >"

PREDIRE_LECON = (
    "Exécutez la requête à la main, dans l'ordre du calcul : `FROM` et "
    "`JOIN`, `WHERE`, `GROUP BY`, `HAVING`, `SELECT`, `ORDER BY`, `LIMIT`.",
    "La première ligne de la sortie donne les noms des colonnes. Les "
    "valeurs sont séparées par « | ».",
    "Une durée s'écrit avec un chiffre après la virgule, et un point : "
    "`12.5`, `3.0`.",
)

PREDIRE_BILAN = predict_from(
    BILAN,
    key="sql_predire_bilan",
    name="Prédire : le bilan d'une cause",
    why="Compter avec et sans les NULL, à la main.",
    level=2,
    output_format=(ENTETE, "X | X | X.X"),
    lesson=PREDIRE_LECON,
)

PREDIRE_TOUTES = predict_from(
    TOUTES,
    key="sql_predire_toutes",
    name="Prédire : toutes les machines d'une ligne",
    why="Une machine sans panne reste, avec zéro.",
    level=3,
    output_format=(ENTETE, "<code> | X", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_GROUPES = predict_from(
    GROUPES,
    key="sql_predire_groupes",
    name="Prédire : regrouper par machine",
    why="Faire les paquets, garder les bons, puis trier.",
    level=3,
    output_format=(ENTETE, "<code> | X | X.X", "…"),
    lesson=PREDIRE_LECON,
)

PREDIRE_PIECES = predict_from(
    PIECES,
    key="sql_predire_pieces",
    name="Prédire : le coût des pièces",
    why="Suivre le chemin de la machine au prix des pièces.",
    level=4,
    output_format=(ENTETE, "<code> | X", "…"),
    lesson=PREDIRE_LECON,
)


# --------------------------------------------------------------------------
# Diagnostics
# --------------------------------------------------------------------------

def _bug(tpl, fautif, juste):
    """La sortie de la requête fautive, et celle de la requête corrigée."""
    def sortie(texte):
        return lambda _p: executer(tpl.replace("@requete@", texte))
    return sortie(fautif), sortie(juste)


NULL_TPL = _montrer("panne") + "\n\n@requete@"
NULL_FAUTIF = """-- Les pannes encore en cours : leur durée n'est pas connue
SELECT id, machine_id
FROM panne
WHERE duree_arret_h = NULL;"""
NULL_OBTENU, NULL_ATTENDU = _bug(
    NULL_TPL, NULL_FAUTIF, NULL_FAUTIF.replace("= NULL", "IS NULL"))

BUG_NULL = debug_pattern(
    key="sql_bug_null",
    name="Bug : les pannes en cours",
    but="lister les pannes encore en cours, dont la durée n'est pas connue",
    defaut="= NULL n'est jamais vrai : il faut IS NULL",
    sujet="Cette requête",
    tpl=NULL_TPL.replace("@requete@", NULL_FAUTIF),
    attendu=NULL_ATTENDU,
    obtenu=NULL_OBTENU,
    diagnostics=(
        ("a", "`duree_arret_h = NULL` n'est jamais vrai : il faut "
              "`duree_arret_h IS NULL`.",
         "Exact. `NULL` veut dire « inconnu » : rien ne lui est égal, pas "
         "même un autre `NULL`. La requête tourne, mais ne renvoie rien."),
        ("b", "Une panne en cours a une durée de 0 : il faut `= 0`.",
         "Non : la table montre `NULL`, pas 0, pour les pannes en cours. "
         "Zéro voudrait dire une panne terminée aussitôt."),
        ("c", "Il faut des apostrophes : `= 'NULL'`.",
         "Non : `'NULL'` serait un texte de quatre lettres, et une durée "
         "n'en contient pas."),
        ("d", "La table `panne` ne contient aucune panne en cours.",
         "Non : deux lignes ont une durée `NULL`. La requête ne sait "
         "simplement pas les trouver."),
    ),
    bonne="a",
    level=2,
)


ON_TPL = _montrer("machine", "panne") + "\n\n@requete@"
ON_FAUTIF = """-- Les pannes électriques et le code de leur machine
SELECT p.id, m.code, p.duree_arret_h
FROM panne p
JOIN machine m ON m.id = p.id
WHERE p.cause = 'Électrique'
ORDER BY p.id;"""
ON_OBTENU, ON_ATTENDU = _bug(
    ON_TPL, ON_FAUTIF, ON_FAUTIF.replace("m.id = p.id", "m.id = p.machine_id"))

BUG_ON = debug_pattern(
    key="sql_bug_on",
    name="Bug : les pannes et leur machine",
    but="afficher chaque panne électrique avec le code de sa machine",
    defaut="la condition ON compare m.id à p.id au lieu de p.machine_id",
    sujet="Cette requête",
    tpl=ON_TPL.replace("@requete@", ON_FAUTIF),
    attendu=ON_ATTENDU,
    obtenu=ON_OBTENU,
    diagnostics=(
        ("a", "La condition `ON` compare `m.id` au numéro de la panne, "
              "`p.id`, au lieu de `p.machine_id`.",
         "Exact. `p.id` numérote les pannes, `m.id` les machines : deux "
         "numéros sans rapport. Aucun message d'erreur, mais des codes faux, "
         "et une panne perdue faute de machine à ce numéro."),
        ("b", "Il faut un `LEFT JOIN` pour garder toutes les pannes.",
         "Non : chaque panne a une machine. Avec la bonne condition, le "
         "simple `JOIN` les garde toutes."),
        ("c", "Le filtre `WHERE` devrait porter sur `m.cause`.",
         "Non : la cause est une colonne de `panne`, pas de `machine`. Le "
         "filtre est juste."),
        ("d", "Il faut trier par `m.code`.",
         "Non : l'ordre n'est pas en cause. Ce sont les codes eux-mêmes qui "
         "sont faux."),
    ),
    bonne="a",
    level=2,
)


COUNT_TPL = _montrer("technicien", "intervention") + "\n\n@requete@"
COUNT_FAUTIF = """-- Chaque technicien, même sans intervention, et son activité
SELECT t.nom, COUNT(*) AS nb_interventions
FROM technicien t
LEFT JOIN intervention i ON i.technicien_id = t.id
GROUP BY t.id, t.nom
ORDER BY t.nom;"""
COUNT_OBTENU, COUNT_ATTENDU = _bug(
    COUNT_TPL, COUNT_FAUTIF, COUNT_FAUTIF.replace("COUNT(*)", "COUNT(i.id)"))

BUG_COUNT = debug_pattern(
    key="sql_bug_count",
    name="Bug : l'activité des techniciens",
    but="compter les interventions de chaque technicien, y compris ceux qui "
        "n'en ont fait aucune",
    defaut="COUNT(*) compte la ligne de NULL créée par le LEFT JOIN : un "
           "technicien sans intervention en obtient 1",
    sujet="Cette requête",
    tpl=COUNT_TPL.replace("@requete@", COUNT_FAUTIF),
    attendu=COUNT_ATTENDU,
    obtenu=COUNT_OBTENU,
    diagnostics=(
        ("a", "`COUNT(*)` compte la ligne de `NULL` que le `LEFT JOIN` crée "
              "pour un technicien sans intervention.",
         "Exact. La ligne existe, même vide : `COUNT(*)` la compte. "
         "`COUNT(i.id)` saute les `NULL`, et donne bien 0."),
        ("b", "Il faut un `JOIN` au lieu du `LEFT JOIN`.",
         "Non : avec un `JOIN`, le technicien sans intervention "
         "disparaîtrait. On le veut, avec 0."),
        ("c", "Il faut grouper par `i.id`.",
         "Non : on ferait un paquet par intervention, et non par "
         "technicien. Chaque compte vaudrait 1."),
        ("d", "Diallo a fait une intervention qui n'est pas dans la table.",
         "Non : la table `intervention` ne cite jamais le technicien 4. "
         "C'est le compte qui invente cette intervention."),
    ),
    bonne="a",
    level=3,
)


DOUBLE_TPL = _montrer("machine", "panne", "intervention") + "\n\n@requete@"
DOUBLE_FAUTIF = """-- Les heures d'arrêt par machine de la cuisson (ligne 2)
SELECT m.code, SUM(p.duree_arret_h) AS heures
FROM machine m
JOIN panne p ON p.machine_id = m.id
JOIN intervention i ON i.panne_id = p.id
WHERE m.ligne_id = 2
GROUP BY m.code
ORDER BY m.code;"""
DOUBLE_OBTENU, DOUBLE_ATTENDU = _bug(
    DOUBLE_TPL, DOUBLE_FAUTIF,
    DOUBLE_FAUTIF.replace("JOIN intervention i ON i.panne_id = p.id\n", ""))

BUG_DOUBLE = debug_pattern(
    key="sql_bug_double",
    name="Bug : les heures d'arrêt de la cuisson",
    but="additionner les heures d'arrêt de chaque machine de la cuisson",
    defaut="la jointure inutile vers intervention répète chaque panne autant "
           "de fois qu'elle a d'interventions",
    sujet="Cette requête",
    tpl=DOUBLE_TPL.replace("@requete@", DOUBLE_FAUTIF),
    attendu=DOUBLE_ATTENDU,
    obtenu=DOUBLE_OBTENU,
    diagnostics=(
        ("a", "La jointure vers `intervention` répète chaque panne autant de "
              "fois qu'elle a d'interventions : ses heures sont comptées "
              "plusieurs fois.",
         "Exact. Une panne à trois interventions donne trois lignes, et sa "
         "durée est additionnée trois fois. Pour des heures d'arrêt, "
         "`intervention` ne sert à rien : on ne la joint pas."),
        ("b", "Il faut `SUM(DISTINCT p.duree_arret_h)`.",
         "Non : deux pannes différentes de même durée ne seraient plus "
         "comptées qu'une fois. On ne corrige pas un doublon par un autre "
         "oubli."),
        ("c", "Les pannes en cours faussent la somme.",
         "Non : `SUM` ignore les `NULL`. C'est le nombre de lignes par "
         "panne qui pose problème."),
        ("d", "Il faut additionner `i.duree_h` à la place.",
         "Non : `duree_h` est le temps de travail des techniciens, pas "
         "l'arrêt de la machine. Ce serait un autre indicateur."),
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
    ("Dans `FROM machine m JOIN ligne l ON l.id = m.ligne_id`, à quoi "
     "servent `m` et `l` ?",
     ("Ce sont des surnoms des tables, qui disent de quelle table vient "
      "chaque colonne",
      "Ce sont des colonnes ajoutées au résultat",
      "Ce sont des index qui accélèrent la requête",
      "Ce sont des filtres sur les lignes"),
     0, 1,
     "`m.nom` et `l.nom` : sans le surnom, MySQL ne saurait pas de quelle "
     "table vient la colonne `nom`, présente dans les deux."),

    ("Une table compte 12 pannes, dont 3 en cours (durée NULL). Sur combien "
     "de pannes porte `AVG(duree_arret_h)` ?",
     ("9", "12", "3", "15"),
     0, 2,
     "`AVG` ignore les `NULL`, comme `COUNT(colonne)` : la moyenne porte "
     "sur les 9 pannes terminées."),

    ("Un rapport de coûts par ligne tourne sans erreur, mais ses montants "
     "sont bien trop grands. Quelle est la cause la plus probable ?",
     ("Une jointure vers une table du côté « plusieurs » répète les lignes",
      "Un `ORDER BY` mal placé",
      "Un `LIMIT` trop petit",
      "Des apostrophes oubliées autour des nombres"),
     0, 3,
     "Joindre les interventions, par exemple, répète chaque panne autant de "
     "fois qu'elle en a : la somme grossit sans aucun message d'erreur."),

    ("Pourquoi ne pas corriger un double comptage par "
     "`SUM(DISTINCT p.duree_arret_h)` ?",
     ("Deux pannes différentes de même durée ne compteraient plus qu'une "
      "fois",
      "`DISTINCT` est interdit dans une somme",
      "`DISTINCT` trie les lignes et ralentit la requête",
      "`DISTINCT` ignore les pannes en cours"),
     0, 4,
     "`DISTINCT` supprime les **valeurs** en double, pas les lignes "
     "répétées. La bonne correction : ne pas joindre la table inutile, ou "
     "faire la somme à part."),
)


def _question(rang, question, choices, answer, level, explanation):
    choices, answer = _tourner(choices, answer, rang)
    return qcm_pattern("sql_q%02d" % rang, rang, question, choices, answer,
                       level, explanation)


QCM = tuple(_question(number + 1, *entree)
            for number, entree in enumerate(QUESTIONS))


PATTERNS = (
    TRI, BILAN, JOINTURE, SANS_PANNE, GROUPES, TOUTES, COUT, PIECES,
    PREDIRE_BILAN, PREDIRE_TOUTES, PREDIRE_GROUPES, PREDIRE_PIECES,
    BUG_NULL, BUG_ON, BUG_COUNT, BUG_DOUBLE) + QCM

MODULE = Module(
    key="bdd_maintenance",
    title="Séance 1 : Atelier maintenance",
    level=2,
    summary="Interroger une base de maintenance avec SQL : trier et "
            "limiter, compter avec les NULL, JOIN et LEFT JOIN, GROUP BY et "
            "HAVING, coût des arrêts et des pièces, et le piège du double "
            "comptage.",
    keys=tuple(p.key for p in PATTERNS),
)
