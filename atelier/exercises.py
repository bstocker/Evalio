"""Catalogue des exercices : chapitres, modules, et registre.

Le socle du moteur est dans `atelier/engine.py`, les exercices dans
`atelier/modules/`. Ce fichier ne fait que les assembler, et reste le
point d'entrée unique du reste de l'application.

Ajouter un module tient en trois gestes : un fichier dans
`atelier/modules/`, son import ici, et son entrée dans un chapitre.

Le chapitre QCM a ceci de particulier qu'il accueille aussi des modules
**importés** : un classeur Excel déposé par l'enseignant devient un
sous-module, rangé dans la base et non dans le code. `refresh()` les
recharge ; tout le reste du catalogue est figé au démarrage.
"""

from .engine import (  # noqa: F401  — réexportés pour le reste de l'appli
    BLANK_PLACEHOLDER, CHOICE_LETTERS, LEVELS, PREDICT_CHOICES, QCM_CHOICES,
    Chapter, InfiniteLoop, Module, Option, Pattern, PATTERNS, answer_space,
    broken_rows, build_rows, build_trace, code_template, compare,
    debug_pattern, draw_params, option_note, predict_from, private_selection,
    public_id, public_selection, qcm_pattern, register, render_code,
    shuffled_blanks, specs, substitute, target_rows, unregister,
)
from .modules import (allemand_u01, allemand_u02, allemand_u03,
                      allemand_u05, arguments, bdd_maintenance, boucles,
                      chaines,
                      conditions, cyber_ebios, cyber_iam, cyber_iga,
                      cyber_sso,
                      docker_actions, docker_bases, docker_securite,
                      ie3514_s1, ie3514_s2,
                      ie3514_s3, ie3514_s4, ie3514_s5, linux_droits,
                      linux_fichiers, linux_filtres, linux_jeux,
                      linux_shell, qcm_docker, recursif, reseau_masques,
                      secu_chiffrement, secu_hash, secu_scapy,
                      secu_surveillance, tableaux)

# Chapitres livrés avec l'application. Le chapitre QCM reçoit en plus, à
# l'exécution, les modules importés depuis la console (cf. `refresh`).
BASE_CHAPTERS = (
    Chapter(
        key="c",
        title="Langage C",
        summary="Les bases du C, module par module.",
        modules=(boucles.MODULE, conditions.MODULE, chaines.MODULE,
                 tableaux.MODULE, recursif.MODULE,
                 arguments.MODULE),
    ),
    Chapter(
        key="linux",
        title="Ligne de commande Linux",
        summary="Les commandes du terminal, module par module.",
        modules=(linux_fichiers.MODULE, linux_filtres.MODULE,
                 linux_droits.MODULE, linux_shell.MODULE,
                 linux_jeux.MODULE),
        action="Exécuter la commande",
    ),
    Chapter(
        key="reseau",
        title="Réseau",
        summary="L'adressage IP, module par module.",
        modules=(reseau_masques.MODULE,),
        action="Lancer le calcul",
    ),
    Chapter(
        key="docker",
        title="Docker",
        summary="Les conteneurs, module par module.",
        modules=(docker_bases.MODULE, docker_actions.MODULE,
                 docker_securite.MODULE),
        action="Exécuter la commande",
    ),
    Chapter(
        key="cyber",
        title="Cybersécurité",
        summary="L'analyse de risque, la gestion des identités, "
                "l'authentification, les habilitations et les référentiels "
                "de sécurité, module par module.",
        modules=(cyber_ebios.MODULE, cyber_iam.MODULE, cyber_sso.MODULE,
                 cyber_iga.MODULE),
        action="Vérifier mon analyse",
    ),
    Chapter(
        key="secu",
        title="Programmation sécurisée",
        summary="La sécurité écrite en Python, séance par séance : hachage, "
                "signature et mots de passe, trames réseau avec Scapy, "
                "surveillance d'un serveur Web, chiffrement.",
        modules=(secu_hash.MODULE, secu_scapy.MODULE,
                 secu_surveillance.MODULE, secu_chiffrement.MODULE),
        action="Exécuter le script",
    ),
    Chapter(
        key="bdd",
        title="Base de données",
        summary="Interroger une base relationnelle en SQL, séance par "
                "séance.",
        modules=(bdd_maintenance.MODULE,),
        action="Exécuter la requête",
    ),
    Chapter(
        key="revisions",
        title="Révisions",
        summary="Des fiches à trous et des questions de cours pour réviser "
                "un cours, chacune renvoyant à la partie qui porte la "
                "réponse.",
        modules=(ie3514_s1.MODULE, ie3514_s2.MODULE, ie3514_s3.MODULE,
                 ie3514_s4.MODULE, ie3514_s5.MODULE),
        action="Vérifier mes réponses",
    ),
    Chapter(
        key="allemand",
        title="Allemand",
        summary="Des phrases à trous et des questions pour réviser le cours "
                "d'allemand, unité par unité. Chaque erreur reçoit un indice "
                "qui oriente sans donner la réponse.",
        modules=(allemand_u01.MODULE, allemand_u02.MODULE,
                 allemand_u03.MODULE, allemand_u05.MODULE),
        action="Vérifier mes réponses",
    ),
    Chapter(
        key="qcm",
        title="QCM",
        summary="Des questionnaires à choix unique : une question, quatre "
                "propositions, une seule juste. Importables au format Excel.",
        modules=(qcm_docker.MODULE,),
    ),
)

QCM_CHAPTER_KEY = "qcm"

for _module in (boucles, conditions, chaines, tableaux, recursif,
                arguments, linux_fichiers, linux_filtres, linux_droits,
                linux_shell, linux_jeux, reseau_masques, docker_bases,
                docker_actions, docker_securite, cyber_ebios, cyber_iam,
                cyber_sso, cyber_iga, secu_hash, secu_scapy,
                secu_surveillance, secu_chiffrement, bdd_maintenance,
                ie3514_s1, ie3514_s2, ie3514_s3, ie3514_s4, ie3514_s5,
                allemand_u01, allemand_u02, allemand_u03, allemand_u05,
                qcm_docker):
    register(_module.PATTERNS)

# Modules importés actuellement chargés : clé -> Module. Reconstruits par
# `refresh()`, qui seul a le droit d'y toucher.
_IMPORTED = {}

# Remplis par `_rebuild()`, juste en dessous. Le reste de l'application les
# lit par attribut (`ex.MODULES`), donc les voit changer après un import.
CHAPTERS = ()
MODULES = ()
CHAPTER_OF = {}
MODULE_BY_KEY = {}
ALL_KEYS = []
_MODULE_OF = {}


def _rebuild():
    """Recalcule les index du catalogue à partir des modules chargés."""
    global CHAPTERS, MODULES, CHAPTER_OF, MODULE_BY_KEY, ALL_KEYS, _MODULE_OF
    CHAPTERS = tuple(
        Chapter(key=c.key, title=c.title, summary=c.summary,
                modules=c.modules + tuple(_IMPORTED.values()),
                action=c.action)
        if c.key == QCM_CHAPTER_KEY else c
        for c in BASE_CHAPTERS
    )
    MODULES = tuple(m for chapter in CHAPTERS for m in chapter.modules)
    CHAPTER_OF = {m.key: c for c in CHAPTERS for m in c.modules}
    MODULE_BY_KEY = {m.key: m for m in MODULES}
    ALL_KEYS = [key for module in MODULES for key in module.keys]
    _MODULE_OF = {key: m for m in MODULES for key in m.keys}


_rebuild()


def refresh(modules):
    """Remplace les modules importés du chapitre QCM.

    `modules` est une liste de `(Module, [Pattern])`, dans l'ordre où
    l'enseignant les a importés. Les anciens sont retirés du registre
    avant que les nouveaux n'y entrent : un module réimporté ne doit pas
    buter sur ses propres clés.
    """
    for module in _IMPORTED.values():
        unregister(module.keys)
    _IMPORTED.clear()
    for module, patterns in modules:
        _IMPORTED[module.key] = module
        register(patterns)
    _rebuild()


def module_of(pattern_key):
    """Module auquel appartient un exercice."""
    return _MODULE_OF[pattern_key]


def chapter_of(pattern_key):
    """Chapitre auquel appartient un exercice."""
    return CHAPTER_OF[module_of(pattern_key).key]


def modules_for(pattern_keys):
    """Modules couverts par une liste d'exercices, dans l'ordre du catalogue.

    Sert à n'afficher les intitulés de module que lorsqu'une session en
    croise plusieurs : avec un seul, ils n'apporteraient que du bruit.
    """
    present = {module_of(k).key for k in pattern_keys}
    return [m for m in MODULES if m.key in present]


def catalogue(hidden=()):
    """Le catalogue tel que l'enseignant le compose.

    Rend une liste de (chapitre, [(module, [(niveau, libellé, exercices)])]).
    Les modules de `hidden` sont omis, et un chapitre qu'ils vident avec.
    """
    out = []
    for chapter in CHAPTERS:
        modules = []
        for module in chapter.modules:
            if module.key in hidden:
                continue
            niveaux = []
            for level in sorted(LEVELS):
                motifs = [PATTERNS[k] for k in module.keys
                          if PATTERNS[k].level == level]
                if motifs:
                    niveaux.append((level, LEVELS[level], motifs))
            modules.append((module, niveaux))
        if modules:
            out.append((chapter, modules))
    return out
