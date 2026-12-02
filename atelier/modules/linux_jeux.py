"""Module « Jeux Linux », du chapitre Ligne de commande Linux.

Les commandes du jeu de missions joué en séance : un château, sa cave et
son labyrinthe, une cabane avec son coffre, le bureau de Merlin et
l'échoppe. On y reprend ce que les missions faisaient pratiquer — les
jokers et les fichiers cachés, `head` et `tail` enchaînés, les
redirections `>`, `>>`, `2>` et `<`, `grep` et ses options, `find
-exec`, `xargs` — à des niveaux moyen et avancé.

Les décors sont choisis pour que l'ordre de `ls` et de `sort` soit le
même dans la locale C et dans une locale française ou anglaise : les
noms d'un même dossier commencent par des lettres différentes, ou ne
diffèrent qu'après un préfixe commun. `outils/verif_linux.py` rejoue
chaque exercice dans un vrai shell.
"""

from dataclasses import replace

from ..engine import (Module, Pattern, _opts, debug_pattern, predict_from,
                      qcm_pattern)
from .linux_commun import lecon, predire
from .qcm_docker import _tourner


# --------------------------------------------------------------------------
# Les lignes 9 à 11 de la recette
# --------------------------------------------------------------------------

# Quatre ingrédients par tirage, glissés dans une recette de 14 lignes :
# les lignes 7 à 12 en dépendent, si bien que chaque fenêtre de lignes
# change d'un élève à l'autre.
INGREDIENTS = (
    ("menthe", "corne de licorne", "plumes de phénix", "bave de crapaud"),
    ("sauge", "écailles de dragon", "racine de mandragore", "poudre d'os"),
    ("thym", "larmes de sirène", "crins de centaure", "suie de cheminée"),
    ("ortie", "venin d'araignée", "pétales de lotus", "sel de lune"),
)


def _recette(p):
    a, b, c, d = INGREDIENTS[p["g"]]
    return [
        "Remplir le chaudron d'eau de source",
        "Allumer un feu de bois de chêne",
        "Attendre les premières bulles",
        "Remuer trois fois vers la gauche",
        "Ajouter une pincée de sel gris",
        "Laisser frémir une heure",
        "Jeter sept feuilles de %s" % a,
        "Retirer l'écume à la louche",
        "Verser la %s" % b,
        "Ajouter deux mesures de %s" % c,
        "Saupoudrer de %s" % d,
        "Remuer neuf fois vers la droite",
        "Éteindre le feu",
        "Mettre en fiole",
    ]


def _numerotee(lignes):
    """Sortie de `cat -n` : le numéro sur six colonnes, puis une tabulation."""
    return "\n".join("%6d\t%s" % (i, l) for i, l in enumerate(lignes, 1))


def _derive_recette(p):
    lignes = _recette(p)
    return {"lignes": lignes, "numerotee": _numerotee(lignes)}


def _fenetre(p, get):
    """`head -n tete | tail -n queue` : les `queue` dernières des `tete`."""
    tete, queue = get("tete")(p), get("queue")(p)
    return p["lignes"][:tete][-queue:]


LIGNES = Pattern(
    key="lx_jeu_lignes",
    name="Les lignes 9 à 11 de la recette",
    brief="N'afficher que les lignes 9 à 11 de la recette, ni plus ni "
          "moins.",
    why="head garde le début, tail en garde la fin : enchaînés, ils "
        "découpent une fenêtre.",
    lesson=lecon(
        "`cat -n` numérote les lignes : le numéro n'est pas dans le "
        "fichier, il aide seulement à se repérer.",
        "`head -n 11` garde les 11 **premières** lignes ; `tail -n 3` "
        "garde les 3 **dernières** de ce qu'il reçoit.",
        "Le tube `|` donne la sortie de la commande de gauche à celle de "
        "droite. Ici, `tail` ne voit donc que ce que `head` a gardé.",
    ),
    dims=(("g", 0, 3),),
    derive=_derive_recette,
    tpl="""$ cat -n recette_potion
@numerotee@
$ head -n @tete@ recette_potion | tail -n @queue@""",
    blanks={
        "tete": ("Nombre de lignes gardées par head", _opts(
            ("a", "11", lambda p: 11),
            ("b", "9", lambda p: 9),
            ("c", "12", lambda p: 12),
            ("d", "14", lambda p: 14),
        )),
        "queue": ("Nombre de lignes gardées par tail", _opts(
            ("a", "3", lambda p: 3),
            ("b", "2", lambda p: 2),
            ("c", "4", lambda p: 4),
        )),
    },
    ref={"tete": "a", "queue": "a"},
    rows=_fenetre,
    level=3,
)


# --------------------------------------------------------------------------
# Les ornements de l'entrée
# --------------------------------------------------------------------------

# Chaque entrée mêle de vrais ornements (`…_ornement`), un pluriel
# (`…_ornements`), un nom qui commence par « ornement » et un objet sans
# rapport : chaque joker du menu en attrape une part différente. Les
# initiales sont toutes distinctes, pour que `ls` les range partout de la
# même façon.
ENTREES = (
    ("bouclier_ornement", "casque_ornement", "ornement_brise",
     "vase_ornements", "torche"),
    ("arc_ornement", "dague_ornement", "heaume_ornement", "ornement_casse",
     "pot_ornements", "lance"),
    ("coupe_ornement", "miroir_ornement", "ornement_fendu",
     "sceptre_ornements", "bougie"),
    ("lyre_ornement", "tapis_ornement", "urne_ornement", "ornement_terni",
     "flacon_ornements", "nappe"),
)

# Ce que la cabane contient déjà.
CABANE = ("etendard_1",)


def _copie(garde):
    def rows(p):
        return sorted(list(CABANE) + [n for n in p["entree"] if garde(n)])
    return rows


ORNEMENTS = Pattern(
    key="lx_jeu_ornements",
    name="Les ornements de l'entrée",
    brief="Copier dans la cabane tous les objets dont le nom se termine "
          "par « _ornement », et eux seuls.",
    why="Le joker décrit la forme exacte des noms à prendre.",
    lesson=lecon(
        "`*` remplace n'importe quelle suite de caractères, y compris "
        "aucune. Le shell remplace le motif par la liste des noms qui lui "
        "correspondent, **avant** de lancer la commande.",
        "`*_ornement` exige que le nom **finisse** par `_ornement` ; "
        "`*ornement*` se contente qu'il le **contienne**.",
        "`cp fichiers… dossier/` copie chaque fichier dans le dossier, "
        "sous le même nom.",
    ),
    dims=(("g", 0, 3),),
    derive=lambda p: {"entree": ENTREES[p["g"]],
                      "avant": "\n".join(sorted(ENTREES[p["g"]]))},
    tpl="""$ ls -1 Entree
@avant@
$ ls -1 Cabane
%s
$ cp Entree/@motif@ Cabane/
$ ls -1 Cabane""" % "\n".join(CABANE),
    blanks={
        "motif": ("Motif des objets à copier", _opts(
            ("a", "*_ornement", _copie(lambda n: n.endswith("_ornement"))),
            ("b", "*ornement*", _copie(lambda n: "ornement" in n)),
            ("c", "*_ornement*", _copie(lambda n: "_ornement" in n)),
            ("d", "ornement*", _copie(lambda n: n.startswith("ornement"))),
        )),
    },
    ref={"motif": "a"},
    rows=lambda p, get: get("motif")(p),
    level=3,
)


# --------------------------------------------------------------------------
# La liste des grimoires
# --------------------------------------------------------------------------

GRIMOIRES = (
    ("grimoire_eau", "grimoire_feu", "grimoire_terre"),
    ("grimoire_brume", "grimoire_foudre", "grimoire_glace", "grimoire_vent"),
    ("grimoire_lune", "grimoire_ombre", "grimoire_soleil"),
    ("grimoire_cendre", "grimoire_etoile", "grimoire_roche",
     "grimoire_sable"),
)

ANCIENNE = "grimoire_perdu"


LISTE = Pattern(
    key="lx_jeu_liste",
    name="La liste des grimoires",
    brief="Remplacer le contenu de tiroir/liste.txt par la liste des "
          "grimoires du bureau, un par ligne.",
    why="> remplace le fichier, >> l'allonge, < ne fait que le lire.",
    lesson=lecon(
        "`commande > fichier` envoie la sortie de la commande dans le "
        "fichier, **à la place** de ce qu'il contenait.",
        "`commande >> fichier` l'ajoute **à la suite** du contenu "
        "existant.",
        "`commande < fichier` fait l'inverse : la commande **lit** le "
        "fichier. `ls` ne lit rien, il affiche donc sa liste à l'écran.",
        "`a; b` lance `a`, puis `b`.",
    ),
    dims=(("g", 0, 3),),
    derive=lambda p: {"grimoires": GRIMOIRES[p["g"]],
                      "avant": "\n".join(GRIMOIRES[p["g"]])},
    tpl="""$ ls -1 grimoire_*
@avant@
$ cat tiroir/liste.txt
%s
$ ls -1 grimoire_* @redir@ tiroir/liste.txt; cat tiroir/liste.txt"""
        % ANCIENNE,
    blanks={
        "redir": ("Redirection", _opts(
            ("a", ">", lambda p: list(p["grimoires"])),
            ("b", ">>", lambda p: [ANCIENNE] + list(p["grimoires"])),
            ("c", "<", lambda p: list(p["grimoires"]) + [ANCIENNE]),
        )),
    },
    ref={"redir": "a"},
    rows=lambda p, get: get("redir")(p),
    level=3,
)


# --------------------------------------------------------------------------
# La clé secrète de Merlin
# --------------------------------------------------------------------------

LEURRE = "Il n'y a rien à voir ici."

# (nouvelle clé, ancienne clé)
CLES = (
    ("MRGLPZYMAM", "QWXKTRBNLO"),
    ("ZUEJUEZXLD", "HGBTJJQKDA"),
    ("WCMKDMBKQA", "FTEWMPDHCH"),
    ("VUXXDHUCHW", "LCCGCJZUEJ"),
)


def _merlin(p):
    nouvelle, ancienne = CLES[p["g"]]
    return {"cle": "Clé secrète : %s" % nouvelle,
            "vieille": "Clé secrète : %s" % ancienne}


MERLIN = Pattern(
    key="lx_jeu_merlin",
    name="La clé secrète de Merlin",
    brief="Ranger la clé secrète que donne ./merlin dans cle.txt, à la "
          "place de l'ancienne, et laisser le reste s'afficher.",
    why="Un programme a deux sorties : la normale, et celle des erreurs.",
    lesson=lecon(
        "Un programme écrit sur deux canaux : la **sortie standard** "
        "(numéro 1) et la **sortie d'erreur** (numéro 2). Les deux "
        "s'affichent dans le terminal, si rien ne les détourne.",
        "`echo … >&2` écrit sur la sortie d'erreur.",
        "`>` (ou `1>`) détourne la sortie standard vers un fichier ; "
        "`2>` détourne la sortie d'erreur. Doublés, `>>` et `2>>` "
        "ajoutent à la suite au lieu de remplacer.",
        "`a; b` lance `a`, puis `b`.",
    ),
    dims=(("g", 0, 3),),
    derive=_merlin,
    tpl="""$ cat merlin
#!/bin/bash
echo "%s"
echo "@cle@" >&2
$ cat cle.txt
@vieille@
$ ./merlin @redir@ cle.txt; cat cle.txt""" % LEURRE,
    blanks={
        "redir": ("Redirection", _opts(
            ("a", "2>", lambda p: [LEURRE, p["cle"]]),
            ("b", ">", lambda p: [p["cle"], LEURRE]),
            ("c", "2>>", lambda p: [LEURRE, p["vieille"], p["cle"]]),
            ("d", ">>", lambda p: [p["cle"], p["vieille"], LEURRE]),
        )),
    },
    ref={"redir": "a"},
    rows=lambda p, get: get("redir")(p),
    level=4,
)


# --------------------------------------------------------------------------
# Les grimoires qui parlent de « pq »
# --------------------------------------------------------------------------

# Contenu des grimoires de chaque tirage. Il y en a toujours un où
# l'incantation n'est qu'en majuscules, et un qui ne la contient pas.
TEXTES = (
    (("grimoire_eau", ("Pour calmer la mer, dire PQ trois fois.",
                       "Fin du chapitre.")),
     ("grimoire_feu", ("Le feu ne craint que l'eau.",)),
     ("grimoire_terre", ("Incantation : pq pq pq", "Puis s'incliner.",
                         "Recommencer : pq"))),
    (("grimoire_brume", ("La brume se lève à l'aube.",)),
     ("grimoire_foudre", ("Pour appeler l'orage : Pq !",)),
     ("grimoire_glace", ("Souffler, puis dire pq.", "Attendre le givre.")),
     ("grimoire_vent", ("Le vent tourne.", "Rien à signaler."))),
    (("grimoire_lune", ("Sous la lune, murmurer pq.",)),
     ("grimoire_ombre", ("L'ombre suit son maître.",)),
     ("grimoire_soleil", ("Au zénith, crier PQ !", "Puis encore PQ !"))),
    (("grimoire_cendre", ("Des cendres renaît le phénix.",)),
     ("grimoire_etoile", ("Compter les étoiles, puis dire pQ.",)),
     ("grimoire_roche", ("pq gravé dans la pierre.",
                         "pq encore, plus bas.")),
     ("grimoire_sable", ("Le sable efface tout.",))),
)


def _apercu(textes):
    """Sortie de `head grimoire_*` : un en-tête par fichier, une ligne vide
    entre deux fichiers."""
    blocs = ["==> %s <==\n%s" % (nom, "\n".join(lignes))
             for nom, lignes in textes]
    return "\n\n".join(blocs)


def _grep(liste, casse, compte):
    """Sortie de `grep [-l] [-i] [-c] pq grimoire_*`."""
    def rows(p):
        sortie = []
        for nom, lignes in p["textes"]:
            trouvees = [l for l in lignes
                        if "pq" in (l.lower() if casse else l)]
            if compte:
                sortie.append("%s:%d" % (nom, len(trouvees)))
            elif liste:
                if trouvees:
                    sortie.append(nom)
            else:
                sortie += ["%s:%s" % (nom, l) for l in trouvees]
        return sortie
    return rows


GREP = Pattern(
    key="lx_jeu_grep",
    name="Les grimoires qui parlent de « pq »",
    brief="N'afficher que le nom des grimoires où apparaît l'incantation "
          "« pq », en minuscules comme en majuscules.",
    why="grep cherche des lignes ; ses options disent quoi en montrer.",
    lesson=lecon(
        "`head grimoire_*` montre le début de chaque fichier, sous un "
        "en-tête `==> nom <==`.",
        "`grep motif fichiers…` affiche les lignes qui contiennent le "
        "motif, précédées du nom du fichier quand il y en a plusieurs.",
        "`-i` ignore la casse : `pq`, `PQ` et `Pq` se valent. `-l` "
        "n'affiche que le **nom** des fichiers qui contiennent le motif. "
        "`-c` affiche, pour chaque fichier, le **nombre** de lignes "
        "trouvées.",
    ),
    dims=(("g", 0, 3),),
    derive=lambda p: {"textes": TEXTES[p["g"]],
                      "apercu": _apercu(TEXTES[p["g"]])},
    tpl="""$ head grimoire_*
@apercu@
$ grep @options@ pq grimoire_*""",
    blanks={
        "options": ("Options de grep", _opts(
            ("a", "-l -i", _grep(liste=True, casse=True, compte=False)),
            ("b", "-l", _grep(liste=True, casse=False, compte=False)),
            ("c", "-i", _grep(liste=False, casse=True, compte=False)),
            ("d", "-c -i", _grep(liste=False, casse=True, compte=True)),
        )),
    },
    ref={"options": "a"},
    rows=lambda p, get: get("options")(p),
    level=3,
)


# --------------------------------------------------------------------------
# Ce que le Duc doit encore
# --------------------------------------------------------------------------

# Les achats du parchemin : (acheteur, objet, prix, payé ?). Il y a
# toujours un Adrien Duchesne, que `grep Duc` attrape à tort.
ACHATS = (
    (("Le Duc", "une ceinture", 5, False),
     ("Adrien Duchesne", "un tabouret", 5, False),
     ("Le Duc", "un sac de blé", 2, True),
     ("La Comtesse", "un miroir", 7, False),
     ("Le Duc", "une besace", 4, False)),
    (("Le Duc", "un heaume", 2, False),
     ("Le Duc", "un pic", 4, True),
     ("Adrien Duchesne", "une lanterne", 3, False),
     ("Le Duc", "un cheval", 3, False),
     ("Le Baron", "une selle", 6, False)),
    (("La Comtesse", "une broche", 8, True),
     ("Le Duc", "une balle de cuir", 4, False),
     ("Adrien Duchesne", "un panier", 2, False),
     ("Le Duc", "un caillou brillant", 4, False),
     ("Le Duc", "une besace", 5, True)),
    (("Le Duc", "un tabouret", 3, False),
     ("Le Baron", "une dague", 6, False),
     ("Le Duc", "un sac de blé", 2, False),
     ("Adrien Duchesne", "une corde", 1, True),
     ("Adrien Duchesne", "une cruche", 2, False)),
)


def _ligne_achat(achat):
    qui, quoi, prix, paye = achat
    ligne = "%s m'a acheté %s pour %d piécettes." % (qui, quoi, prix)
    return ligne + " PAYÉ" if paye else ligne


def _dettes(choisit, compte=False):
    def rows(p):
        lignes = [_ligne_achat(a) for a in ACHATS[p["g"]]]
        gardees = [l for l in lignes if choisit(l)]
        if compte:
            return [str(len(gardees))]
        return [l for l in gardees if "PAYÉ" not in l]
    return rows


DETTE = Pattern(
    key="lx_jeu_dette",
    name="Ce que le Duc doit encore",
    brief="Afficher les achats du Duc, et de lui seul, qui ne sont pas "
          "encore payés.",
    why="Un motif trop court attrape plus qu'on ne voulait.",
    lesson=lecon(
        "`grep motif` garde les lignes qui **contiennent** le motif, où "
        "qu'il soit : `Duc` se trouve aussi dans « Duchesne ».",
        "Entre apostrophes, un motif peut contenir des espaces : `'Le "
        "Duc'` cherche ces deux mots, côte à côte.",
        "`grep -v motif` fait l'inverse : il garde les lignes qui ne le "
        "contiennent **pas**. `grep -c` n'affiche que le nombre de lignes "
        "trouvées.",
    ),
    dims=(("g", 0, 3),),
    derive=lambda p: {"parchemin": "\n".join(
        _ligne_achat(a) for a in ACHATS[p["g"]])},
    tpl="""$ cat parchemin
@parchemin@
$ grep @motif@ parchemin | grep -v 'PAYÉ'""",
    blanks={
        "motif": ("Ce que cherche le premier grep", _opts(
            ("a", "'Le Duc'", _dettes(lambda l: "Le Duc" in l)),
            ("b", "Duc", _dettes(lambda l: "Duc" in l)),
            ("c", "-c 'Le Duc'", _dettes(lambda l: "Le Duc" in l, True)),
            ("d", "-v 'Le Duc'", _dettes(lambda l: "Le Duc" not in l)),
        )),
    },
    ref={"motif": "a"},
    rows=lambda p, get: get("motif")(p),
    level=3,
)


# --------------------------------------------------------------------------
# Le rubis du labyrinthe
# --------------------------------------------------------------------------

# Chaque labyrinthe : (chemin, contenu) de ses fichiers. Les dossiers ont
# des noms de même longueur à chaque étage, pour que `sort` range les
# chemins de la même façon dans toutes les locales.
LABYRINTHES = (
    (("./3f1a/9b2c/d429", "rubis d429 9771"),
     ("./3f1a/9b2c/e017", "caillou"),
     ("./3f1a/c4d5/a1b2", "caillou"),
     ("./7e8d/0f12/b3c4", "toile d'araignée")),
    (("./0a1b/2c3d/4e5f", "toile d'araignée"),
     ("./0a1b/6a7b/8c9d", "caillou"),
     ("./5d6e/7f80/91a2", "caillou"),
     ("./5d6e/7f80/b3c4", "rubis b3c4 0f1e")),
    (("./1c2d/3e4f/5a6b", "caillou"),
     ("./8b9c/0d1e/2f3a", "rubis 2f3a 8c7d"),
     ("./8b9c/4b5c/6d7e", "toile d'araignée"),
     ("./8b9c/4b5c/8f9a", "caillou")),
    (("./2e3f/4a5b/6c7d", "caillou"),
     ("./2e3f/4a5b/8e9f", "caillou"),
     ("./9d8c/7b6a/5f4e", "rubis 5f4e 3d2c"),
     ("./9d8c/7b6a/1a0b", "toile d'araignée")),
)


def _labyrinthe(p):
    fichiers = sorted(LABYRINTHES[p["g"]])
    return {"fichiers": fichiers,
            "arbre": "\n".join(chemin for chemin, _t in fichiers)}


def _fouille(forme):
    """Sortie de `find . -type f -exec grep … rubis '{}' \\; | sort`."""
    def rows(p):
        sortie = []
        for chemin, texte in p["fichiers"]:
            trouve = "rubis" in texte
            if forme == "compte":
                sortie.append("1" if trouve else "0")
            elif trouve:
                sortie.append({"chemin+ligne": "%s:%s" % (chemin, texte),
                               "chemin": chemin,
                               "ligne": texte}[forme])
        return sorted(sortie)
    return rows


FOUILLE = Pattern(
    key="lx_jeu_rubis",
    name="Le rubis du labyrinthe",
    brief="Trouver le fichier du labyrinthe qui contient « rubis » : "
          "afficher son chemin, puis la ligne trouvée.",
    why="grep ne voit qu'un fichier à la fois : il ne dit son nom que si "
        "on le lui demande.",
    lesson=lecon(
        "`find . -type f` liste tous les fichiers de l'arborescence.",
        "`-exec commande '{}' \\;` lance la commande sur **chaque** "
        "fichier trouvé, `{}` prenant la place de son chemin.",
        "Lancé sur un seul fichier, `grep` n'affiche pas son nom. `-H` "
        "l'y oblige (`chemin:ligne`), `-h` l'en empêche, `-l` n'affiche "
        "que le chemin, `-c` le nombre de lignes trouvées.",
        "`| sort` range la sortie : l'ordre naturel de `find` dépend du "
        "disque.",
    ),
    dims=(("g", 0, 3),),
    derive=_labyrinthe,
    tpl="""$ find . -type f | sort
@arbre@
$ find . -type f -exec grep @option@ rubis '{}' \\; | sort""",
    blanks={
        "option": ("Option de grep", _opts(
            ("a", "-H", _fouille("chemin+ligne")),
            ("b", "-l", _fouille("chemin")),
            ("c", "-h", _fouille("ligne")),
            ("d", "-c", _fouille("compte")),
        )),
    },
    ref={"option": "a"},
    rows=lambda p, get: get("option")(p),
    level=4,
)


# --------------------------------------------------------------------------
# Diagnostic
# --------------------------------------------------------------------------

# Le rappel de `debug_pattern` suppose un programme ; ici l'élève lit une
# session, dont la dernière commande produit les deux sorties comparées.
LECTURE_BUG = ("Le bloc ci-dessous est une **session de terminal** : les "
               "lignes qui commencent par `$` sont les commandes tapées, les "
               "autres ce qu'elles ont affiché. Les deux sorties comparées "
               "sont celles de la **dernière** commande.",)


def _session(pattern):
    """Ajoute la lecture d'une session au rappel d'un diagnostic."""
    return replace(pattern, lesson=LECTURE_BUG + pattern.lesson)


TRESORS = (
    ("piece_1", "piece_2", "piece_3"),
    ("emeraude", "perle", "rubis"),
    ("bague", "collier", "diademe"),
    ("ambre", "jade", "opale"),
)

BUG_COFFRE = _session(debug_pattern(
    key="lx_jeu_bug_coffre",
    name="Bug : ranger les trésors dans le coffre",
    but="créer une cabane avec un coffre dedans, puis y ranger les trésors",
    defaut="`mkdir Cabane Coffre` crée deux dossiers côte à côte ; il "
           "fallait `mkdir -p Cabane/Coffre`",
    sujet="Cette session",
    dims=(("g", 0, 3),),
    derive=lambda p: {"tresors": TRESORS[p["g"]],
                      "liste": "\n".join(TRESORS[p["g"]]),
                      "noms": " ".join(TRESORS[p["g"]])},
    tpl="""$ ls -1
@liste@
$ mkdir Cabane Coffre
$ mv @noms@ Cabane/Coffre/
mv: target 'Cabane/Coffre/': No such file or directory
$ ls -1 Cabane/Coffre""",
    attendu=lambda p: list(p["tresors"]),
    obtenu=lambda _p: ["ls: cannot access 'Cabane/Coffre': "
                       "No such file or directory"],
    diagnostics=(
        ("a", "`mkdir Cabane Coffre` crée deux dossiers **côte à côte** : "
              "Coffre n'est pas dans Cabane. Il fallait `mkdir -p "
              "Cabane/Coffre`.",
         "Exact. Chaque argument de `mkdir` est un dossier à créer, au "
         "même endroit. `-p` crée un chemin entier, parents compris."),
        ("b", "`mv` ne sait déplacer qu'un fichier à la fois.",
         "Non : `mv a b c dossier/` déplace les trois dans le dossier. "
         "C'est la destination qui manque, pas la méthode."),
        ("c", "La barre oblique finale de `Cabane/Coffre/` est de trop.",
         "Non : elle précise seulement que la destination doit être un "
         "dossier. Sans elle, `mv` échouerait tout autant."),
        ("d", "`ls -1` ne montre pas le contenu des sous-dossiers : il "
              "fallait `ls -R`.",
         "Non : `ls -1 Cabane/Coffre` liste bien ce dossier-là. Le message "
         "dit qu'il n'existe pas."),
    ),
    bonne="a",
    level=3,
))


BUG_LIGNES = _session(debug_pattern(
    key="lx_jeu_bug_lignes",
    name="Bug : les lignes 9 à 11 de la recette",
    but="afficher les lignes 9 à 11 de la recette",
    defaut="tail et head inversés : `tail -n 11` garde la fin du fichier",
    sujet="Cette commande",
    dims=(("g", 0, 3),),
    derive=_derive_recette,
    tpl="""$ cat -n recette_potion
@numerotee@
$ tail -n 11 recette_potion | head -n 3""",
    attendu=lambda p: p["lignes"][8:11],
    obtenu=lambda p: p["lignes"][-11:][:3],
    diagnostics=(
        ("a", "`tail` et `head` sont inversés : `tail -n 11` garde les 11 "
              "**dernières** lignes, qui ne commencent pas à la ligne 1. "
              "Il fallait `head -n 11 recette_potion | tail -n 3`.",
         "Exact. Sur 14 lignes, `tail -n 11` part de la ligne 4 ; `head "
         "-n 3` en garde les trois premières, 4 à 6. Pour finir à la "
         "ligne 11, il faut d'abord couper avec `head`."),
        ("b", "Il fallait écrire `head -3` : `head -n 3` ne garde que la "
              "troisième ligne.",
         "Non : `head -n 3` et `head -3` sont deux écritures de la même "
         "chose, les trois premières lignes."),
        ("c", "Le tube `|` ne transmet que la première ligne à `head`.",
         "Non : le tube transmet toute la sortie de `tail`, onze lignes."),
        ("d", "`cat -n` a ajouté des numéros dans le fichier, qui décalent "
              "les lignes.",
         "Non : `cat -n` numérote à l'affichage seulement. Le fichier n'a "
         "pas changé."),
    ),
    bonne="a",
    level=3,
))


# Les chats cachés de la cave, puis ce qui n'en est pas. Les noms cachés
# commencent par des lettres placées avant celles des noms visibles :
# ainsi `ls` les range en tête, avec ou sans le point.
CHATS = (
    (".felix_chat", ".minou_chat"),
    (".caramel_chat", ".grisou_chat"),
    (".bouboule_chat", ".felix_chat", ".moustache_chat"),
    (".gros_minet_chat", ".pacha_chat"),
)
CAVE = ("rat1", "tonneau", "vieux_chat")

BUG_CHATS = _session(debug_pattern(
    key="lx_jeu_bug_chats",
    name="Bug : chasser les chats de la cave",
    but="supprimer tous les fichiers de chat de la cave, cachés compris",
    defaut="`*` ne correspond pas aux noms qui commencent par un point ; "
           "il fallait aussi `rm .*_chat`",
    sujet="Cette session",
    dims=(("g", 0, 3),),
    derive=lambda p: {"avant": "\n".join(CHATS[p["g"]] + CAVE)},
    tpl="""$ ls -1A
@avant@
$ rm *_chat
$ ls -1A""",
    attendu=lambda _p: [n for n in CAVE if not n.endswith("_chat")],
    obtenu=lambda p: list(CHATS[p["g"]])
                     + [n for n in CAVE if not n.endswith("_chat")],
    diagnostics=(
        ("a", "`*` ne correspond jamais à un nom qui commence par un point : "
              "les chats cachés échappent au motif. Il fallait aussi "
              "`rm .*_chat`.",
         "Exact. Le shell protège les fichiers cachés : pour qu'un motif "
         "les attrape, il doit commencer lui-même par un point."),
        ("b", "`rm` ne supprime pas les fichiers cachés sans l'option `-f`.",
         "Non : `rm .felix_chat` le supprime sans option. Ce sont les noms "
         "que le motif ne fournit pas à `rm`."),
        ("c", "`ls -1A` affiche aussi les fichiers déjà supprimés, jusqu'à "
              "la fermeture du terminal.",
         "Non : un fichier supprimé disparaît aussitôt de `ls`."),
        ("d", "Il fallait mettre le motif entre apostrophes : "
              "`rm '*_chat'`.",
         "Non : entre apostrophes, le motif n'est plus développé, et `rm` "
         "chercherait un fichier nommé littéralement `*_chat`."),
    ),
    bonne="a",
    level=3,
))


# (premier identifiant du couloir, second, chemin dans le labyrinthe)
COULOIRS = (
    ("8f66", "8da3", "fd4b/f0d0/1654"),
    ("2b7c", "91e0", "a3c2/7d41/0e9f"),
    ("c05e", "4f18", "6b2a/e3d9/57c0"),
    ("d1a9", "0b73", "f8e2/3a6c/b915"),
)


def _couloir(p):
    un, deux, reste = COULOIRS[p["g"]]
    chemin = "./.Long %s Couloir %s/labyrinthe/%s" % (un, deux, reste)
    return {"chemin": chemin,
            "arbre": "\n".join(sorted([chemin, "./rat1", "./tonneau"]))}


BUG_XARGS = _session(debug_pattern(
    key="lx_jeu_bug_xargs",
    name="Bug : le fichier qui contient le diamant",
    but="afficher le chemin du fichier de la cave qui contient « diamant »",
    defaut="xargs découpe les chemins sur les espaces ; il fallait "
           "`-exec grep -l diamant '{}' \\;`",
    sujet="Cette commande",
    dims=(("g", 0, 3),),
    derive=_couloir,
    tpl="""$ find . -type f | sort
@arbre@
$ find . -type f -print | xargs grep -l diamant""",
    attendu=lambda p: [p["chemin"]],
    obtenu=lambda p: ["grep: %s: No such file or directory" % morceau
                      for morceau in p["chemin"].split(" ")],
    diagnostics=(
        ("a", "`xargs` découpe ce qu'il reçoit sur les **espaces** : le "
              "chemin du couloir arrive à `grep` en quatre morceaux, dont "
              "aucun n'existe. Il fallait `find . -type f -exec grep -l "
              "diamant '{}' \\;`.",
         "Exact. `-exec` passe chaque chemin entier, espaces compris. "
         "`find -print0 | xargs -0` marcherait aussi : le séparateur "
         "devient un caractère nul, qu'aucun nom ne contient."),
        ("b", "`find` ne descend pas dans les dossiers cachés comme "
              "`.Long …`.",
         "Non : `find` descend partout, dossiers cachés compris. La "
         "première commande le montre."),
        ("c", "`grep -l` n'affiche rien : il fallait `grep -H`.",
         "Non : `-l` affiche bien le chemin des fichiers trouvés. Ici, "
         "`grep` ne trouve même pas les fichiers."),
        ("d", "`-type f` écarte les fichiers dont le nom contient un "
              "espace.",
         "Non : `-type f` garde tous les fichiers ordinaires, quel que "
         "soit leur nom. La première commande liste bien celui du "
         "couloir."),
    ),
    bonne="a",
    level=4,
))


# --------------------------------------------------------------------------
# Prédiction
# --------------------------------------------------------------------------

PREDIRE_LIGNES = predict_from(
    LIGNES,
    key="lx_jeu_predire_lignes",
    name="Prédire : une fenêtre dans la recette",
    why="Compter les lignes que garde head, puis celles que garde tail.",
    level=3,
    output_format=("<une ligne de la recette, sans son numéro>", "…"),
    lesson=predire(LIGNES),
)

PREDIRE_MERLIN = predict_from(
    MERLIN,
    key="lx_jeu_predire_merlin",
    name="Prédire : ce qui reste à l'écran",
    why="Suivre chaque canal : celui qu'on détourne, celui qu'on laisse.",
    level=4,
    output_format=("<ce que ./merlin laisse à l'écran>",
                   "<le contenu de cle.txt>"),
    lesson=predire(MERLIN),
)

PREDIRE_GREP = predict_from(
    GREP,
    key="lx_jeu_predire_grep",
    name="Prédire : les grimoires trouvés",
    why="Relire chaque grimoire, en ignorant la casse.",
    level=4,
    output_format=("<un nom de grimoire par ligne>",),
    lesson=predire(GREP),
)

PREDIRE_RUBIS = predict_from(
    FOUILLE,
    key="lx_jeu_predire_rubis",
    name="Prédire : la cachette du rubis",
    why="Imaginer grep lancé sur chaque fichier, un par un.",
    level=4,
    output_format=("./XXXX/XXXX/XXXX:<ligne trouvée>",),
    lesson=predire(FOUILLE),
)


# --------------------------------------------------------------------------
# Questions de cours
# --------------------------------------------------------------------------

# (énoncé, (quatre propositions), index de la bonne, niveau, explication)
# Comme dans qcm_docker, la bonne réponse est écrite en premier puis
# déplacée par `_tourner`.
QUESTIONS = (
    ("Une mission demande quel jour de la semaine tombait le 11 octobre "
     "1993. Quelle commande affiche le calendrier de ce mois ?",
     ("cal 10 1993",
      "cal 1993 10",
      "date 10 1993",
      "cal -y 10"),
     0, 3,
     "`cal` attend le mois, puis l'année. Dans l'autre ordre, il refuse : "
     "1993 n'est pas un numéro de mois."),

    ("`date -r tableau` affiche 1929. On déplace le tableau dans le coffre "
     "avec `mv`, puis on en remet une copie à sa place avec `cp`. Quelle "
     "année `date -r` affiche-t-il pour la copie ?",
     ("L'année en cours : `cp` crée un nouveau fichier, daté du moment de "
      "la copie",
      "1929 : une copie garde toujours la date de l'original",
      "1929, mais seulement si la copie porte le même nom",
      "Aucune : `date -r` ne marche que sur l'original"),
     0, 4,
     "`date -r` affiche la date de dernière modification. `mv` déplace le "
     "fichier sans y toucher, il garde 1929 ; `cp` écrit un fichier neuf, "
     "daté d'aujourd'hui. Seul `cp -p` conserverait la date."),

    ("Que fait `gash check < Mathematiques_pour_debutants` ?",
     ("`gash check` lit ses réponses dans le fichier, au lieu du clavier",
      "Le résultat de `gash check` est écrit dans le fichier",
      "Le fichier est supprimé une fois la mission vérifiée",
      "`gash check` compare la taille du fichier à celle attendue"),
     0, 3,
     "`<` branche l'**entrée** de la commande sur un fichier : tout ce "
     "qu'elle aurait lu au clavier, elle le lit dans le fichier. `>` "
     "ferait l'inverse, pour sa sortie."),

    ("On définit `alias la='ls -a'` pour voir les fichiers cachés. Quel "
     "est le petit défaut de cet alias, par rapport à `ls -A` ?",
     ("Il affiche aussi `.` et `..`, le dossier courant et son parent",
      "Il n'affiche pas les fichiers cachés",
      "Il ne marche que dans le dossier personnel",
      "Il efface l'alias `ls` d'origine"),
     0, 3,
     "`-a` (*all*) montre tout, y compris les deux entrées spéciales `.` "
     "et `..`. `-A` (*almost all*) les omet."),

    ("Dans `pstree -p $$`, que désigne `$$` ?",
     ("Le numéro de processus (PID) du shell en cours",
      "Le numéro du dernier processus tué avec `kill`",
      "Le nombre de processus en cours",
      "Le code de retour de la dernière commande"),
     0, 4,
     "Le shell remplace `$$` par son propre PID : `pstree -p $$` montre "
     "donc l'arbre des processus lancés depuis ce terminal, avec leurs "
     "numéros, ceux qu'on passe à `kill`. Le code de retour, lui, est "
     "`$?`."),
)


def _question(rang, question, choices, answer, level, explanation):
    choices, answer = _tourner(choices, answer, rang)
    return qcm_pattern("lx_jeu_q%02d" % rang, rang, question,
                       choices, answer, level, explanation)


QCM = tuple(_question(number + 1, *entree)
            for number, entree in enumerate(QUESTIONS))


PATTERNS = (LIGNES, ORNEMENTS, LISTE, MERLIN, GREP, DETTE, FOUILLE,
            PREDIRE_LIGNES, PREDIRE_MERLIN, PREDIRE_GREP, PREDIRE_RUBIS,
            BUG_COFFRE, BUG_LIGNES, BUG_CHATS, BUG_XARGS) + QCM

MODULE = Module(
    key="linux_jeux",
    title="Jeux Linux",
    level=3,
    summary="Les commandes du jeu de missions : jokers et fichiers cachés, "
            "head et tail enchaînés, redirections >, >>, 2> et <, grep et "
            "ses options, find -exec et xargs.",
    keys=tuple(p.key for p in PATTERNS),
)
