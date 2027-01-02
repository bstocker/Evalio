<p align="center">
  <img src="atelier/static/img/logo-evalio.png" alt="Evalio — Quizzes for a brighter you" width="380">
</p>

------------------------------------------------------------------------------------------------------
🎯 PROJET ARCHITECTURE SI — Atelier « boucles sans IA »
------------------------------------------------------------------------------------------------------

Cet atelier construit, déploie et exploite une application web qui enseigne les **bases de la programmation et du système** à des débutants — le langage C, la ligne de commande Linux, l'adressage réseau, et des QCM — conçue pour que le copier-coller dans une IA n'apporte aucun avantage.

Les exercices classiques (« écris une pyramide en étoiles », « quelle commande liste les fichiers cachés ? ») sont résolus en une seconde par un assistant IA : l'élève obtient la réponse sans construire le raisonnement. La réponse retenue ici est de **déplacer la tâche** — au lieu de *produire* du code, l'élève *lit et comprend l'exécution*. Quatre leviers rendent la triche sans intérêt :

- **Compléter dans des menus** plutôt qu'écrire : un menu déroulant ne se colle pas dans une IA.
- **Tirer les paramètres au hasard**, pour que la cible diffère d'un poste à l'autre.
- **Corriger côté serveur** : le navigateur ne reçoit jamais la réponse attendue.
- **Surveiller la fenêtre** : sortir de l'épreuve pour aller consulter un assistant coûte des points.

L'atelier a donc deux faces. Côté **enseignant**, vous apprenez la chaîne d'industrialisation continue : dépôt Git, hébergement, déploiement automatisé. Côté **pédagogique**, vous disposez à l'arrivée d'un outil de classe réellement utilisable.

**Architecture cible**  

![Screenshot Actions](Architecture_cible.png)  

### Public visé

**Utilisateur principal :** un enseignant en programmation qui anime un cours d'initiation.

**Apprenants :** débutants complets. Aucun prérequis au-delà de la notion de variable.

**Contexte d'usage :** en classe, poste par poste, avec l'énoncé projeté au tableau. Côté étudiant, aucune installation ni compte n'est nécessaire — un nom, un prénom et un code de session suffisent.

-------------------------------------------------------------------------------------------------------
🧩 Séquence 1 : GitHUB
-------------------------------------------------------------------------------------------------------
Objectif : Création d'un Repository GitHUB pour travailler avec son projet  
Difficulté : Très facile (~10 minutes)
-------------------------------------------------------------------------------------------------------
**Faites un Fork de ce projet**. Si besoin, voici une vidéo d'accompagnement pour vous aider à "Forker" un Repository Github : [Forker ce projet](https://youtu.be/p33-7XQ29zQ)  

---------------------------------------------------
🧩 Séquence 2 : Création d'un site chez Pythonanywhere
---------------------------------------------------
Objectif : Créer un hébergement sur Pythonanywhere  
Difficulté : Faible (~10 minutes)
---------------------------------------------------

Rendez-vous sur **https://www.pythonanywhere.com/** et créez vous un compte.  
  
---------------------------------------------------------------------------------------------
🧩 Séquence 3 : Les Actions GitHUB (Industrialisation Continue)
---------------------------------------------------------------------------------------------
Objectif : Automatiser la mise à jour de votre hébergement Pythonanywhere  
Difficulté : Moyenne (~15 minutes)
---------------------------------------------------------------------------------------------
Dans le Repository GitHUB que vous venez de créer précédemment lors de la séquence 1, vous avez un fichier intitulé deploy-pythonanywhere.yml et qui est déposé dans le répertoire .github/workflows. Ce fichier a pour objectif d'automatiser le déploiement de votre code sur votre site Pythonanywhere. Pour information, c'est ce que l'on appel des Actions GitHUB. Ce sont des scripts qui s'exécutent automatiquement lors de chaque Commit dans votre projet (C'est à dire à chaque modification de votre code). Ces scripts (appelés actions) sont au format yml qui est un format structuré proche de celui d'XML.  

Pour utiliser cette Action (deploy-pythonanywhere.yml), **vous avez besoin de créer des secrets dans GitHUB** afin de ne pas divulguer des informations sensibles aux internautes de passage dans votre Repository comme vos login et password par exemple.  

Pour cet atelier, **vous avez 7 secrets à créer** dans votre Repository GitHUB : **Settings → Secrets and variables → Actions → New repository secret**

Les quatre premiers servent à **déployer** :

**PA_USERNAME** = votre username PythonAnywhere.  
**PA_TOKEN** = votre API token. Token à créer dans pythonanywhere (Acount → API Token).  
**PA_TARGET_DIR** = Web → Source code (ex: /home/monuser/myapp).  
**PA_WEBAPP_DOMAIN** = votre site (ex: monuser.pythonanywhere.com).  

Les trois suivants **configurent l'application** elle-même. Le rôle de chacun est détaillé en séquence 4 :

**ATELIER_SECRET_KEY** = une chaîne aléatoire, 32 caractères minimum.  
**ATELIER_ADMIN_USER** = votre identifiant administrateur.  
**ATELIER_ADMIN_PASSWORD** = votre mot de passe administrateur.  

Trois secrets **facultatifs** activent les demandes d'exercices écrits par Claude Code : voir **Les demandes d'exercices**.

💡 Le workflow refuse de déployer tant qu'un de ces 7 secrets manque, est vide ou est mal formé. Il vous dira lequel et pourquoi, dans le log de l'Action. **Créez-les tous les 7 maintenant**, sinon votre premier déploiement échouera.
  
**Dernière étape :** Pour engager l'automatisation de votre première Action, vous devez cliquer sur le gros boutton vert dans l'onglet supérieur [Actions] dans votre Repository Github. Le boutton s'intitule "I understand my workflows, go ahead and enable them"   

Notions acquises de cette séquence :  
Vous avez vu dans cette séquence comment créer des secrets GiHUB afin de mettre en place de l'industrialisation continue.   

---------------------------------------------------
🗺️ Séquence 4 : Mise en service
---------------------------------------------------
Objectif : Configurer l'application et ouvrir votre première session  
Difficulté : Faible (~10 minutes)
---------------------------------------------------
L'application lit sa configuration dans des variables d'environnement. Vous n'avez rien à saisir sur PythonAnywhere : **elles sont produites à partir des secrets GitHub créés en séquence 3**.

| Secret GitHub | Rôle | Obligatoire |
| --- | --- | --- |
| `ATELIER_SECRET_KEY` | Signe les cookies de session. Sans elle, n'importe qui peut forger un cookie d'enseignant et prendre la main sur vos sessions. | oui, 32 caractères minimum |
| `ATELIER_ADMIN_USER` | Votre identifiant **administrateur**. C'est le compte qui crée les comptes des autres enseignants. | oui |
| `ATELIER_ADMIN_PASSWORD` | Votre mot de passe administrateur | oui |
| `ATELIER_DATABASE` | Chemin du fichier SQLite | non, défaut `instance/atelier.sqlite` |
| `ATELIER_TRUST_PROXY` | Mettre à `0` pour ignorer les en-têtes de proxy. À laisser tel quel sur PythonAnywhere : sans cela le lien de session serait fabriqué en `http://`. | non, actif par défaut |

Pour générer la clé : `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`.

⚠️ **Générez-la une fois et n'y touchez plus.** La changer invalide tous les cookies d'un coup : si vous la régénérez pendant une épreuve, toute la classe est déconnectée et doit se réidentifier.

### Comment les secrets arrivent jusqu'à l'application

PythonAnywhere n'expose aucune API pour les variables d'environnement. Le workflow contourne cette limite : à chaque déploiement, l'étape **Upload environment file** écrit un fichier `.env` à partir des secrets et le dépose à côté de l'application. Au démarrage, `create_app()` le lit.

```
Secrets GitHub  ──►  .env généré par le workflow  ──►  create_app() au démarrage
```

Trois conséquences à connaître :

- **Le `.env` n'est jamais dans le dépôt** : il est fabriqué au moment du déploiement et `.gitignore` l'exclut. Vos mots de passe ne partent donc pas sur GitHub en clair.
- **Il est réécrit à chaque push.** Le modifier à la main sur PythonAnywhere ne sert à rien : passez par les secrets.
- **Une vraie variable d'environnement reste prioritaire.** Si vous déclarez malgré tout quelque chose dans **Web → Environment variables**, ou un `export` en local, c'est cette valeur qui gagne. Pratique pour un test ponctuel sans toucher aux secrets.

### Ouvrir votre première session

1. Rendez-vous sur `/admin/login` et connectez-vous avec `ATELIER_ADMIN_USER` / `ATELIER_ADMIN_PASSWORD`.
2. *(facultatif)* Si vous êtes plusieurs à utiliser l'installation : onglet **Comptes**, créez un compte par collègue. Format détaillé plus bas.
3. *(facultatif)* Pour ajouter vos propres QCM : carte **Importer un QCM**, bouton **Télécharger le modèle**, remplissez-le, redéposez-le. Le sous-module apparaît aussitôt sous le chapitre **QCM**. Format détaillé plus bas.
4. Créez une session : donnez-lui un intitulé et cochez les exercices. **Le formulaire arrive entièrement décoché** : une épreuve se compose, elle ne se subit pas. Les exercices sont **groupés par chapitre, module puis niveau**, avec un bouton pour cocher un chapitre, un module ou un niveau entier. Un compteur indique combien de points vaut chaque exercice retenu. Les exercices de diagnostic affichent ici le nom de leur défaut, que l'élève ne voit pas.
   Chapitres et modules **se replient** : le catalogue se parcourt sans dérouler une centaine d'intitulés, et chaque en-tête replié affiche le compte de ses exercices cochés. Les plis suivent l'enseignant d'une visite à l'autre.
   Un clic sur le **titre d'un exercice** ouvre sa fiche : voir plus bas.
   À côté de l'intitulé, la case **Mode examen** décide de ce que l'élève verra de ses résultats, et la case **Révision** le laisse relire son cours sans pénalité de sortie : voir plus bas.
5. Cliquez sur **Lancer la session**.
6. Copiez le **lien à transmettre** et envoyez-le à vos étudiants. Le code y est déjà : ils n'ont que leur nom et leur prénom à saisir. Le code reste affiché à côté si vous préférez le dicter.
7. Suivez leurs réponses en direct sur la même page.
8. Cliquez sur **Terminer la session** : les notes sont figées et la session bascule dans l'historique.


---------------------------------------------------
🔹 Séquence 5 : Exercices
---------------------------------------------------
Objectif : Travailler..  
Difficulté : Moyenne (~60 minutes)
---------------------------------------------------
**Exercice 1 : Création d'une nouvelle fonctionnalité**    
Créer une nouvelle route dans votre application afin de faire une recherche sur la base du nom d'un client.  
Cette fonctionnalité sera accéssible via la route suivante : **/fiche_nom/**  

**Exercice 2 : Protection**  
Cette nouvelle route "/fiche_nom/" est soumise à un contrôle d'accès User. C'est à dire différent des login et mot de passe administrateur.  
Pour accéder à cette fonctionnalité, l'utilisateur sera authentifié sous les login et mot de passe suivant : **user/12345**
  
---------------------------------------------------
🔹 Séquence 6 : Atelier
---------------------------------------------------
Objectif : Créer une application de biliothèque  
Difficulté : Moyenne (~180 minutes)
---------------------------------------------------
...  

---------------------------------------------------
📘 Référence : l'application
---------------------------------------------------

### Ce que fait l'application

Une épreuve surveillée sur les **bases de la programmation et du système**. L'étudiant ne produit ni code ni commande : il complète des menus, puis lance l'exécution pour comparer sa sortie au motif cible.

Le catalogue a trois étages : **chapitre → module → exercice**.

Un **chapitre** réunit des modules d'un même domaine. Un **module** porte un titre, un niveau indicatif et un résumé. Chaque **exercice** garde son propre niveau, plus fin, et son mode.

Dix chapitres aujourd'hui : **Langage C**, **Ligne de commande Linux**, **Réseau**, **Docker**, **Cybersécurité**, **Programmation sécurisée**, **Base de données**, **Révisions** et **Allemand**, tous décrits en Python dans `atelier/modules/`, et **QCM**, qui accueille en plus des modules **importés au format Excel** depuis la console (voir **Le chapitre QCM**).

**55 exercices de C** répartis en six modules :

| Module | Niveau | Exercices | Ce qu'il fait travailler |
| --- | --- | --- | --- |
| Les boucles | ●○○○ | 18 | Répétition, compteur, condition d'arrêt, pas, motifs imbriqués |
| Les conditions | ●○○○ | 8 | Comparaisons, `&&` / `\|\|`, `if … else if`, `switch` |
| Les chaînes de caractères | ●●○○ | 8 | Tableau de `char`, `'\0'`, indices, comparaison de caractères |
| Les tableaux | ●●○○ | 8 | Parcours indexé, accumulateurs, extremums, deux boucles |
| Les arguments de la ligne de commande | ●●○○ | 7 | `argc`, `argv`, `atoi`, et le piège de `argv[0]` |
| Itératif et récursif | ●●●○ | 6 | Cas d'arrêt, pas, débordement de pile |

**29 exercices de Linux** répartis en quatre modules :

| Module | Niveau | Exercices | Ce qu'il fait travailler |
| --- | --- | --- | --- |
| Fichiers et dossiers | ●○○○ | 9 | `pwd`, `cd`, `ls -a`, `ls -1` / `ls -l`, `wc`, `head` / `tail`, `cp` / `mv`, `>` et `>>` |
| Filtrer, trier, compter | ●●○○ | 7 | `grep`, `cut`, `sort`, `uniq`, et le tube qui les enchaîne |
| Droits et recherche | ●●●○ | 6 | `ls -l`, `chmod` octal et symbolique, `find`, `-delete` |
| Le shell : variables et enchaînements | ●●●● | 7 | `$1` et `$#`, `&&` / `\|\|`, `for`, les étoiles, `sed`, `awk` |
| Jeux Linux | ●●●○ | 20 | Les commandes du jeu de missions : jokers et fichiers cachés, `head` \| `tail`, `>`, `>>`, `2>`, `<`, `grep -l -i -c -v`, `find -exec`, `xargs` |

**10 exercices de réseau** dans un premier module :

| Module | Niveau | Exercices | Ce qu'il fait travailler |
| --- | --- | --- | --- |
| Masques réseau | ●●○○ | 10 | Préfixe CIDR et masque décimal, `ET` / `OU`, réseau, diffusion, nombre d'hôtes, découpage |

**17 questions de cours sur Docker** dans un premier module :

| Module | Niveau | Questions | Ce qu'il fait travailler |
| --- | --- | --- | --- |
| Les conteneurs : premiers pas | ●○○○ | 17 | `docker run -d -p`, `--name`, `docker ps -a`, `stop`, `start`, `rm`, Docker Hub |
| Sécurisation Docker | ●●●○ | 20 | Trivy (dépendances, image, gating CI/CD), `USER`, `COPY --chown`, `.dockerignore`, build multi-étapes, `HEALTHCHECK` |

**80 exercices de cybersécurité** en quatre modules :

| Module | Niveau | Exercices | Ce qu'il fait travailler |
| --- | --- | --- | --- |
| EBIOS RM | ●●●○ | 20 | Valeurs métier et biens supports, critères D, I, C, échelle de gravité, socle NIST CSF 2.0 et ISO 27001, couples SR/OV, menace des parties prenantes, risque initial et résiduel |
| IAM et cycle de vie des identités | ●●●○ | 20 | Entité, identité, attribut et compte, sources qui font autorité, arrivée, mutation et départ, RBAC et ABAC, prestataires et magasins, réconciliation |
| Authentification, SSO et fédération | ●●●○ | 20 | Facteurs et faux site, mots de passe selon le NIST, OAuth 2.0, OpenID Connect et SAML, contrôle d'un JWT, sessions au départ, second facteur conditionnel, fédération |
| Habilitations : construire le modèle | ●●●○ | 20 | IAM, IGA et PAM, droits, rôles métier et propriétaires, mots de SailPoint, séparation des tâches, causes des conflits, exceptions, comptes orphelins |

**94 exercices de C, de Linux et de réseau** et **17 questions sur Docker**, plus les 15 questions du QCM livré.

**Ajouter un module** tient en trois gestes : un fichier dans `atelier/modules/`, son import dans `atelier/exercises.py`, et son entrée dans un chapitre. **Ajouter un QCM** ne demande pas de code du tout : un classeur Excel déposé depuis la console suffit.

```python
# atelier/modules/pointeurs.py
PATTERNS = (ADRESSE, DEREFERENCE, …)
MODULE = Module(key="pointeurs", title="Les pointeurs", level=4,
                summary="…", keys=tuple(p.key for p in PATTERNS))
```

Un chapitre nomme aussi le geste qui valide une réponse : on **compile** un programme, on **exécute** une commande. C'est le champ `action` du `Chapter`, et le bouton de l'élève le reprend tel quel.

Quatre tests veillent sur la cohérence : chaque exercice appartient à exactement un module, chaque module à un chapitre, toutes les clés citées existent, et chaque module porte un titre, un résumé et un niveau connu.

Trois modes coexistent :

| Mode | Ce que fait l'élève | Levier anti-IA |
| --- | --- | --- |
| **Compléter** (64) | Choisit dans des menus le morceau qui manque au programme ou à la commande | Un menu déroulant ne se colle pas dans une IA |
| **Prédire** (13) | Écrit la sortie que produit un code donné entier | Il n'y a pas d'énoncé à copier, seulement un code à lire |
| **Trouver le bug** (16) | Désigne la cause de l'écart entre l'attendu et l'obtenu | Exige de comprendre le défaut, pas de produire du code |
| **QCM** | Choisit l'une des quatre propositions | Propositions mélangées par copie, et un essai manqué coûte |

Dans les quatre modes, un essai manqué entame la valeur du motif.

**La taille de chaque motif est tirée au hasard par étudiant** : deux voisins n'ont pas la même cible. La correction est faite **côté serveur** — le navigateur ne reçoit jamais la réponse attendue.

**Un essai manqué coûte des points sur le motif en cours** : essayer les réponses une par une jusqu'à tomber juste ramène le motif à zéro. Voir **Le coût d'un essai manqué**.

### Le chapitre Linux

Les mêmes motifs que pour le C, appliqués au terminal : des menus, un tirage par élève, une correction côté serveur, et les trois modes — compléter, prédire, trouver le bug. Ce qui change est ce que l'élève lit.

Un exercice de C montre un programme ; un exercice de Linux montre une **session de terminal** — les lignes qui commencent par `$` sont les commandes tapées, les autres ce qu'elles ont affiché. La dernière commande porte le trou, et la cible est ce qu'elle imprime.

```
$ cat acces.log
lyon
paris
lyon
…
$ sort acces.log | uniq -c | sort -rn | head -n 3
```

**Les sorties sont celles des vrais outils GNU**, au caractère près : les sept colonnes du compte de `uniq -c`, la ligne de `ls -l`, le `0 total` que `wc` ajoute quand aucun de ses arguments n'existe, le message exact d'une permission refusée. Un élève qui rejoue l'exercice dans son terminal doit retrouver le même texte — sans quoi l'exercice enseigne une chose fausse. Chaque sortie simulée est donc confrontée au shell, tirage par tirage et option par option, par `outils/verif_linux.py` :

```
python3 outils/verif_linux.py
```

Il monte le décor dans un dossier temporaire, lance la commande de chaque option et compare. Il reste hors de la suite de tests, qui ne peut pas supposer un shell GNU sous la main ; les valeurs qu'il a validées sont recopiées dans `LinuxTest`, qui tourne partout.

Le module **« Jeux Linux »** (`linux_jeux.py`) reprend les commandes du jeu de missions joué en séance — le château, la cave et son labyrinthe, le coffre, le bureau de Merlin, l'échoppe — aux niveaux moyen et avancé. C'est le seul module du chapitre qui ajoute aux trois modes quelques **questions de cours** (`cal`, `date -r` après `mv` ou `cp`, `<`, `ls -a` contre `ls -A`, `$$`). Ses décors sont choisis pour que `ls` et `sort` rangent les noms de la même façon dans toutes les locales, et `outils/verif_linux.py` les rejoue comme les autres, décor affiché compris.

Deux contraintes propres au chapitre, et leur raison :

- **Une option ne peut pas suivre le tirage.** Un menu est un texte figé : s'il propose `sort liste.txt`, le fichier doit porter ce nom pour tout le monde. Ces exercices-là gardent donc un nom de fichier fixe et font varier son **contenu**. Un test le vérifie.
- **L'ordre de `find` et celui de `ls` dépendent du disque et de la locale.** Les commandes de recherche finissent donc par `| sort`, et les jeux de noms sont choisis pour que l'ordre soit le même avec ou sans le point de tête d'un fichier caché.

La difficulté monte d'un module à l'autre : se repérer et lister (niveaux 1 à 3), filtrer et trier (2 à 4), droits et recherche (3 à 4), puis le shell comme langage — variables, codes de retour, boucles, `sed` et `awk` (3 à 4).

### Le chapitre Réseau

Les mêmes motifs encore — menus, tirage par élève, correction côté serveur, trois modes — appliqués à l'adressage IP. Un exercice de réseau montre une **fiche de calcul** : les lignes `nom : valeur` sont les données, les lignes `nom = …` disent ce qu'on en tire. Le trou est dans la fiche, la cible est le résultat.

```
Adresse   : 10.1.200.33/20
Masque    : __________
Réseau    = Adresse ET Masque
Diffusion = Adresse OU (NON Masque)
```

Le premier module, **Masques réseau**, monte en quatre paliers :

| Niveau | Exercices |
| --- | --- |
| Découverte | L'adresse du réseau d'un /24 : `/24` s'écrit `255.255.255.0` |
| Facile | Combien de machines dans un /p ; la diffusion, `OU (NON Masque)` ; prédire le nombre d'hôtes |
| Moyen | Sur le même réseau ? (un /26) ; découper un /24 en quatre ; bug : la passerelle hors d'un /25 |
| Avancé | Un /20 qui coupe le troisième octet ; bug : le routeur sur l'adresse de diffusion d'un /27 ; prédire réseau et diffusion d'un /20 |

**Les calculs sont confrontés à `ipaddress`.** L'application les fait bit à bit, comme l'élève sur papier (`atelier/modules/reseau_commun.py`). `ReseauTest` les recalcule avec le module `ipaddress` de la bibliothèque standard, pour chaque tirage : contrairement au chapitre Linux, la référence est toujours sous la main, et la vérification fait partie de la suite de tests.

Les distracteurs sont de vrais masques — des 1 puis des 0 — voisins de la bonne réponse : `/25` et `/27` autour d'un `/26`, `/19` et `/21` autour d'un `/20`. Et les voisins du poste A, dans « Sur le même réseau ? », sont choisis pour que chaque mauvais masque se trompe sur au moins l'un d'eux.

### Le chapitre Docker

Des **questions de cours**, au format du QCM — une question, quatre propositions, une seule juste — et rien au-delà de la première séance : lancer une image en arrière-plan en publiant son port (`docker run -d -p 81:80`), lister les conteneurs, les arrêter, les relancer, les supprimer, les nommer, et trouver une image sur Docker Hub. Les images citées sont celles de la séance : le serveur httpd de quay.io, Tetris et Mario sur Docker Hub.

Chaque bonne réponse a été rejouée sur un vrai démon Docker : le port déjà alloué, le nom déjà pris, le `docker rm` refusé sur un conteneur qui tourne, le conteneur arrêté qui reste dans `docker ps -a`. `DockerTest` veille à ce qu'aucun énoncé, aucune bonne réponse ni aucune explication ne cite une commande Docker non vue en séance ; seules les propositions fausses peuvent en inventer.

Le module **« Sécurisation Docker »** (`docker_securite.py`) suit la séance « Sécurité et audit des images ». Il mêle les quatre modes, du niveau 1 au niveau 4 : 4 Dockerfiles à compléter, 4 prédictions, 4 bugs à expliquer et 8 questions de cours. Ses exercices montrent une session de terminal, comme au chapitre Linux : le Dockerfile (`cat Dockerfile`), une construction rendue muette, puis la commande dont la sortie compte (`id`, `stat`, `ls -A`, `docker inspect`, le code de retour de Trivy). Chaque sortie, pour chaque tirage et chaque choix, a été relevée en construisant les images sur `python:3.13.8-slim-trixie` et en lançant Trivy sur les dépendances de l'atelier. Le chapitre affiche désormais « Exécuter la commande » sur son bouton.

### Le chapitre Cybersécurité

L'analyse de risque, la gestion des identités, l'authentification et les habilitations, sur le cas fil rouge des ateliers S1 à S4 : le **Groupement Alcyon**, une organisation fictive de la grande distribution. Le module **« EBIOS RM »** (`atelier/modules/cyber_ebios.py`) reprend les notions de l'atelier — valeur métier, bien support, événement redouté, source de risque, socle de sécurité, écosystème, scénarios et mesures — et les fait travailler dans les quatre modes, du niveau 1 au niveau 4 : 7 fiches à compléter, 4 prédictions, 4 bugs à expliquer et 5 questions de cours.

Comme au chapitre Réseau, un exercice montre une **fiche d'analyse** : les lignes `nom : valeur` sont les données, les lignes `nom = …` disent ce qu'on en tire.

```
Partie       Dép.   Pén.   Mat.   Conf.
PP-ORBIS     4      4      3      2
…
Menace = (Dépendance × Pénétration) / (Maturité × Confiance)
Zone   = danger si Menace ≥ __________
```

- Les **fiches de calcul** tirent leurs notes par élève : score d'un couple SR/OV (retenu à partir de 7), menace d'une partie prenante et sa zone (danger dès 2,5, contrôle dès 1), niveau de risque `Gravité × Vraisemblance` avant et après mesures. Les notes de chaque tirage sont choisies pour que chaque mauvais choix, même combiné à un autre, change au moins une ligne ; `EbiosTest` le vérifie sur toutes les combinaisons.
- Les **fiches de classement** (valeur métier ou bien support ?, D, I ou C ?, G1 à G4 ?) suivent la forme des fiches de révision : la cible donne une propriété de la notion attendue, jamais son nom, et chaque menu a sa ligne de sortie.
- Les **prédictions** demandent d'écrire le résultat d'une fiche, dont le rattachement de constats d'audit à une fonction du NIST CSF 2.0 et à un thème de l'ISO/IEC 27001:2022.
- Les **diagnostics** montrent les erreurs typiques de l'atelier : un outil rangé parmi les valeurs métier, une formule de menace renversée, une gravité jugée sur un serveur plutôt que sur le métier, un résiduel où l'on baisse la gravité avec des mesures qui ne réduisent que la vraisemblance.

Les calculs se font en fractions exactes, et l'arrondi au centième se fait comme sur papier : 1/8 s'écrit `0,13`. Le bouton du chapitre affiche « Vérifier mon analyse ».

Le module **« IAM et cycle de vie des identités »** (`atelier/modules/cyber_iam.py`) suit l'atelier S2, sur le même Groupement Alcyon. Il couvre le vocabulaire (entité, identité, attribut, compte), les sources qui font autorité selon la population, l'arrivée, la mutation et le départ (JML), RBAC et ABAC, les prestataires et les magasins, et la réconciliation. On y retrouve les quatre modes, du niveau 1 au niveau 4 : 8 fiches à compléter, 4 prédictions, 4 bugs à expliquer et 4 questions de cours. Il reprend les outils d'EBIOS (classement, prédiction, diagnostic), mais les scripts de l'atelier y deviennent des **fiches de règles** écrites en français, que les profils qui ne programment pas lisent aussi bien que les autres : numéroter les uid des homonymes, retirer avant d'ajouter, verrouiller avant de ranger, refuser un sponsor parti. Les personnes, les groupes et les demandes sont inventés : ni les données ni les solutions de l'atelier n'y figurent. `IamTest` vérifie, comme pour EBIOS, qu'aucune combinaison de menus ne reproduit la cible.

Le module **« Authentification, SSO et fédération »** (`atelier/modules/cyber_sso.py`) suit l'atelier S3. Il couvre les mots de l'authentification, les facteurs face au faux site (seul FIDO2 lui résiste), les mots de passe selon le NIST SP 800-63B-4, OAuth 2.0, OpenID Connect et SAML, les trois jetons d'une connexion, le contrôle d'un JWT, la fin d'un accès au départ (verrouiller ne coupe pas la session, révoquer si), le second facteur conditionnel de Keycloak et la fédération d'un partenaire. Même découpage que l'IAM : 8 fiches à compléter, 4 prédictions, 4 bugs à expliquer et 4 questions de cours, du niveau 1 au niveau 4. Les réglages de Keycloak de l'atelier y deviennent des fiches de règles : contrôler un jeton, dater la fin d'un accès, exiger un second facteur, juger un mot de passe. Comptes, jetons et horaires sont inventés. `SsoTest` vérifie qu'aucune combinaison de menus ne reproduit la cible.

Le module **« Habilitations : construire le modèle »** (`atelier/modules/cyber_iga.py`) suit l'atelier S4. Il couvre IAM, IGA et PAM, le vocabulaire de la gouvernance des droits (droit, rôle métier, propriétaire, compte orphelin) et ses équivalents dans SailPoint IdentityIQ, la construction d'un rôle métier à partir des droits réels (le site est un attribut, pas un rôle), la séparation des tâches de la commande au paiement, les quatre causes d'un conflit et leur remède, les exceptions encadrées et les comptes orphelins. Même découpage : 8 fiches à compléter, 4 prédictions, 4 bugs à expliquer et 4 questions de cours, du niveau 1 au niveau 4. Comptes, droits et demandes sont inventés. `IgaTest` vérifie qu'aucune combinaison de menus ne reproduit la cible.

### Le chapitre Programmation sécurisée

La sécurité écrite en Python, séance par séance ; le bouton y affiche « Exécuter le script ». Le module **« Séance 1 : Hash »** (`atelier/modules/secu_hash.py`) suit la première séance du cours, hachage, signature et mots de passe compromis, sur un décor inventé, la Torréfaction Orvane. Il couvre l'empreinte SHA-256, l'attaque par dictionnaire, la règle de complexité et la règle moderne (15 caractères, absent de la liste des mots de passe compromis), la réponse de la base des fuites interrogée par préfixe, le sel, le contrôle d'intégrité d'un miroir, la signature RSA avec de petits nombres et le stockage avec scrypt. On y retrouve les quatre modes, du niveau 1 au niveau 4 : 8 scripts à compléter, 4 prédictions (seulement sur des sorties qui se calculent à la main), 4 bugs à expliquer et 4 questions de cours. Comptes, mots de passe et fichiers sont inventés : ni les données ni les solutions de l'atelier n'y figurent. Chaque sortie, pour chaque tirage et chaque combinaison de menus, a été obtenue en exécutant réellement le script avec Python, `hashlib` compris ; les bugs l'ont été dans leur version fautive et dans leur version corrigée. `HashTest` vérifie qu'aucune combinaison de menus ne reproduit la cible.

Le module **« Séance 2 : Scapy »** (`atelier/modules/secu_scapy.py`) suit la deuxième séance, sur un réseau inventé de la même Torréfaction Orvane (10.20.7.0/24). Il couvre les couches d'une trame, le paquet SYN d'un scan, la lecture d'une réponse (ouvert, fermé ou filtré), la question ARP envoyée à tout le réseau, le relevé des réponses, le détecteur de MAC usurpée (une IP comptée une seule fois, un routeur autorisé), l'empoisonnement ARP et le périmètre d'un scan autorisé (adresses et dates de l'accord écrit). Même découpage : 8 scripts à compléter, 4 prédictions, 4 bugs à expliquer et 4 questions de cours, du niveau 1 au niveau 4. Aucun script n'envoie de trame : les réponses du réseau y sont écrites en dur, telles que `sr1` ou `srp` les rendraient, si bien que l'application recalcule les sorties en Python pur, sans dépendre de Scapy. Chaque sortie, pour chaque tirage et chaque combinaison de menus, a été obtenue en exécutant le script avec Scapy 2.8.0, la version de l'atelier ; les bugs l'ont été dans leur version fautive et dans leur version corrigée. `ScapyTest` vérifie qu'aucune combinaison de menus ne reproduit la cible.

Le module **« Séance 3 : Surveillance »** (`atelier/modules/secu_surveillance.py`) suit la troisième séance, du côté de celui qui surveille le portail Web de la Torréfaction Orvane. Il couvre la première ligne d'une requête HTTP, le choix entre HTTP et HTTPS, la reconnaissance d'une requête parmi les paquets capturés (des données, en TCP, vers le port 80), la lecture d'un champ « clé=valeur » passé en clair, le repérage d'un SYN, le compte par source ou en tout, l'alerte au-delà d'un seuil et le réglage de ce seuil. Même découpage : 8 scripts à compléter, 4 prédictions, 4 bugs à expliquer et 4 questions de cours, du niveau 1 au niveau 4. Aucun script n'écoute ni n'envoie de paquet, et aucun ne reproduit l'attaque de l'atelier : l'inondation de SYN n'y apparaît que par les traces qu'elle laisse au détecteur. Chaque sortie, pour chaque tirage et chaque combinaison de menus, a été obtenue en exécutant le script avec Scapy 2.8.0 ; les bugs l'ont été dans leur version fautive et dans leur version corrigée. `SurveillanceTest` vérifie qu'aucune combinaison de menus ne reproduit la cible.

Le module **« Séance 4 : Chiffrement »** (`atelier/modules/secu_chiffrement.py`) suit la quatrième séance : chiffrer un fichier et protéger sa clé. Il couvre le passage du texte aux octets, ce qu'un jeton Fernet laisse voir sans la clé (version, date, IV), l'ouverture d'un jeton avec la clé lue dans `FERNET_KEY` (jeton abîmé ou autre clé : refusé), la clé restée dans l'historique git, la recherche d'une clé écrite dans le code, les obligations du RGPD après un vol, la taille d'un message chiffré avec Fernet et avec SecretBox, et un mot de passe comme clé (PBKDF2 et sel). Même découpage : 8 scripts à compléter, 4 prédictions, 4 bugs à expliquer et 4 questions de cours, du niveau 1 au niveau 4. Le chiffrement tire un IV au hasard : les scripts ouvrent donc des jetons fabriqués à l'avance, écrits en dur, ou n'affichent d'un jeton neuf que sa longueur et son verdict. La clé de ces jetons n'est écrite nulle part dans le dépôt, comme l'enseigne la séance. Chaque sortie, pour chaque tirage et chaque combinaison de menus, a été obtenue en exécutant le script avec cryptography 51.0.1 et PyNaCl 1.6.2, les versions de l'atelier, la clé étant fournie par `FERNET_KEY` ; les bugs l'ont été dans leur version fautive et dans leur version corrigée. `ChiffrementTest` vérifie qu'aucune combinaison de menus ne reproduit la cible.

### Le chapitre Base de données

Des requêtes SQL, séance par séance ; le bouton y affiche « Exécuter la requête ». Le module **« Séance 1 : Atelier maintenance »** (`atelier/modules/bdd_maintenance.py`) suit la première séance du cours de gestion des données. Il reprend le modèle de la base de maintenance de l'atelier (ligne, machine, panne, intervention, technicien, pièce, pièce utilisée), mais sur une petite base inventée, la Conserverie Alvéa : 9 machines, 14 pannes, 17 interventions. Il couvre le tri et la limite, le compte avec et sans les `NULL`, `JOIN` et `LEFT JOIN`, `GROUP BY` et `HAVING`, le coût des arrêts par ligne, le chemin de la machine au prix des pièces et le piège du double comptage. On y retrouve les quatre modes, du niveau 1 au niveau 4 : 8 requêtes à compléter, 4 prédictions, 4 bugs à expliquer et 4 questions de cours. Chaque exercice montre en commentaire le contenu des tables qu'il interroge, si bien que le résultat se lit et se prédit à la main.

La sortie n'est pas calculée de tête : l'application exécute réellement la requête choisie, avec SQLite (livré avec Python), sur la base chargée en mémoire. Les requêtes n'emploient que du SQL commun à SQLite et à MySQL 8, le moteur de l'atelier : chaque variante (418 requêtes, pour chaque tirage et chaque combinaison de menus, bugs fautifs et corrigés compris) a été rejouée sur MySQL 8.0 en mode `ONLY_FULL_GROUP_BY`, avec un résultat identique. Ce contrôle a obligé à départager les ex aequo dans les tris, faute de quoi les deux moteurs ne rangeaient pas les lignes égales dans le même ordre. `BddTest` vérifie qu'aucune combinaison de menus ne reproduit la cible.

### Le chapitre Allemand

Des révisions de langue, une unité par module, 36 exercices chacune :

- **« Unité 1 — Ferien in den DACH-Ländern »** (`atelier/modules/allemand_u01.py`) : météo et humeur, mots interrogatifs, activités de vacances et leurs lieux, opinion, place du verbe, locatif (in) et directif (nach), mit et le datif, possessifs, verbes forts, sein et haben au prétérit, parfait ;
- **« Unité 2 — Bei mir zu Hause »** (`atelier/modules/allemand_u02.py`) : la maison, ses étages et ses pièces, ville ou campagne, la chambre et les prépositions de lieu suivies du datif, stehen / liegen / hängen / sitzen, kein, weil et dass, müssen et dürfen, tâches ménagères et verbes à particule, recette et impératif, repas et comparatif, mots composés, tri des déchets, wollen et la proposition (Sollen wir… ?) ;
- **« Unité 3 — Freundschaft »** (`atelier/modules/allemand_u03.py`) : se présenter et présenter sa famille, l'apparence (aussehen) et le jugement (finden + pronom à l'accusatif), le caractère, vielleicht / bestimmt / wahrscheinlich, l'amitié (einander, miteinander…), le comparatif, les loisirs et les adverbes de fréquence, l'anniversaire, gefallen et mögen, offrir (schenken : datif et accusatif), wenn, les verbes de modalité et sollen, le conseil (Du solltest…, l'impératif) ;
- **« Unité 5 — Karneval »** (`atelier/modules/allemand_u05.py`) : mögen, lieben, finden et möchte, se déguiser et s'intéresser (verbes réfléchis), les métiers au féminin, denn, le genre des noms (das Mädchen, -chen), les vêtements et les accessoires, brauchen et l'accusatif, gefallen, l'adjectif attribut et l'adjectif épithète (après der, après ein), les couleurs, le carnaval de Cologne, les achats et les nombres, weil, l'impératif, le superlatif, sein et ihr.

Les phrases sont écrites pour l'exercice : le cours en fournit la matière, pas le texte. Les deux fabriques, `trous()` et `question()`, vivent dans `atelier/modules/allemand_commun.py` ; une nouvelle unité n'a qu'à les reprendre avec son intitulé.

Deux formes, et dans les deux **un indice sur chaque erreur, jamais la réponse** :

- des **phrases à trous** (16 par unité) : la cible dit, pour chaque trou, ce que la phrase doit exprimer (« je vais en Suisse »). Un choix juste reproduit la ligne ; un choix faux affiche à sa place ce qui ne va pas (« nach s'emploie avec un nom de pays sans article ; die Schweiz en a un ») ;
- des **questions** (20 par unité) dont chaque proposition fausse porte son indice. C'est un écart voulu avec le QCM Docker, qui laisse les erreurs sans commentaire : ici l'accompagnement a été demandé. Le barème, lui, compte l'essai manqué comme ailleurs.

`AllemandTest` vérifie que chaque mauvais choix a son indice et qu'aucun indice ne cite la bonne réponse.

### Le chapitre QCM

Des questionnaires à choix unique : **une question, quatre propositions, une seule juste**. Ils se composent, se passent, se corrigent et se notent exactement comme les exercices de C — même écran, même surveillance, même barème. L'ordre des propositions est tiré par copie : deux voisins ne voient pas les mêmes lettres.

Le chapitre est livré avec **« Docker : les bases »** (15 questions), décrit en Python comme les modules de C. Les autres modules viennent de la base : **un classeur Excel déposé depuis la console devient un sous-module**, utilisable dans la foulée.

**Importer un QCM.** Sur `/admin/`, carte **Importer un QCM** : un intitulé, un résumé facultatif, un fichier `.xlsx`. Le sous-module apparaît aussitôt sous le chapitre QCM du formulaire de composition. Un QCM utilisé par une session ne peut pas être supprimé — cela viderait les copies qui le citent.

**Ranger ses QCM en sections.** En tête du chapitre QCM, un champ crée une section (« Docker », « Partiel de janvier »…). Chaque QCM porte alors une poignée ⠿ : on le **glisse** par son en-tête et on le lâche dans une section, à la place voulue. Au clavier ou sur tablette, où le glisser-déposer ne marche pas, la liste **Section** du corps du module fait la même chose. Une section se replie, se coche d'un coup (**Cocher cette section**), se renomme et se supprime : ses QCM ne sont pas supprimés, ils reviennent sous **Sans section**. Le rangement ne sert qu'à la composition — il ne touche ni aux copies ni au barème — et il est commun à tous les comptes, comme le catalogue. Il vit dans les tables `qcm_section` et `qcm_placement` (cf. `atelier/sections.py`).

#### Structure du fichier Excel

Première feuille du classeur. La **première ligne porte les intitulés**, chaque ligne suivante une question. Les intitulés sont reconnus **sans tenir compte de la casse ni des accents**, et **l'ordre des colonnes est libre**.

| Colonne | Obligatoire | Contenu |
| --- | --- | --- |
| `Question` | oui | L'énoncé |
| `Réponse A` | oui | Première proposition |
| `Réponse B` | oui | Deuxième proposition |
| `Réponse C` | oui | Troisième proposition |
| `Réponse D` | oui | Quatrième proposition |
| `Bonne réponse` | oui | `A`, `B`, `C` ou `D` — ou `1` à `4` |
| `Explication` | non | Montrée à l'élève **une fois la réponse trouvée** |
| `Niveau` | non | `1` à `4`, défaut `2` — sert au repérage de l'enseignant |

Exemple :

| Question | Réponse A | Réponse B | Réponse C | Réponse D | Bonne réponse | Explication | Niveau |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Qu'est-ce qu'une image Docker ? | Un conteneur en cours d'exécution | Un modèle en lecture seule dont on lance des conteneurs | Une machine virtuelle complète | Un fichier de configuration | B | L'image est le gabarit figé ; le conteneur en est une instance vivante. | 1 |
| Quelle commande liste les conteneurs qui tournent ? | docker images | docker ls | docker ps | docker run | C | `docker ps` liste les conteneurs, `docker images` les images. | 1 |

Les règles, et ce que l'import refuse :

- **Quatre propositions par question**, toutes remplies et toutes différentes. Deux propositions identiques rendraient une réponse juste indiscernable d'une fausse.
- Les lignes entièrement vides sont ignorées — un classeur finit souvent par des lignes fantômes.
- Le niveau du module est la **moyenne** de celui de ses questions.
- Un classeur refusé l'est **en entier** : rien n'est enregistré à moitié. Le message dit quelle ligne pose problème et ce qui était attendu.

**Le modèle.** Le bouton **Télécharger le modèle** rend un `.xlsx` prêt à remplir, **rempli avec le QCM Docker**. Il n'est pas écrit à la main : il est produit à partir du module livré, puis relu par le même analyseur que les fichiers de l'enseignant. Le format documenté et le format accepté ne peuvent donc pas diverger — un test vérifie l'aller-retour question par question.

⚠️ Le `.xls` et le `.csv` ne sont pas lus : enregistrez d'abord au format `.xlsx`.

**La dépendance openpyxl.** La lecture des classeurs passe par **openpyxl**, qui est **déjà installé sur PythonAnywhere** (vérifié : 3.1.5, la version épinglée dans `requirements.txt`). Rien à faire, donc. En développement local, `pip install -r requirements.txt` suffit.

Le workflow de déploiement téléverse des fichiers, il n'installe pas de paquet : si l'import venait à manquer la bibliothèque — un autre hébergeur, ou une version de Python du site différente de celle de la console — l'application démarrerait quand même. Les exercices de C et le QCM Docker resteraient là, et seuls l'import et le modèle répondraient par un message donnant la commande à taper :

```
pip install --user openpyxl
```

Le plus simple pour s'en assurer après un déploiement : cliquer sur **Télécharger le modèle**. S'il arrive, la lecture des classeurs fonctionne.

#### Où vit un QCM importé

Dans la base — tables `qcm_module` et `qcm_question` — et non dans le code : un fichier déposé sur PythonAnywhere serait écrasé au déploiement suivant.

Plusieurs processus servent l'application, et un import fait dans l'un doit être vu par les autres. `qcm.sync()` compare donc à chaque requête une **empreinte** de la base (nombre de modules, nombre de questions, dernier identifiant) au catalogue chargé, et ne rebâtit le registre que lorsqu'elle a changé. Le cas courant ne coûte qu'une requête.

### Les listes de classe

Pour recueillir les noms et prénoms d'une classe, sans session d'exercices : la carte **Listes de classe**, en tête de l'espace enseignant, juste au-dessus de **Nouvelle session**.

1. Donnez un nom à la liste (« B2 CDA ») et cliquez sur **Créer et afficher le QR code**.
2. **Projeter le QR code** ouvre une **fenêtre à part** : le QR code en grand, le nom de la liste et le nombre d'inscrits, lisibles du fond de la salle. Glissez-la sur l'écran du vidéoprojecteur, et cliquez sur **Plein écran** si vous le souhaitez. Vous continuez à travailler dans Evalio, ou ailleurs, sans interrompre l'affichage. Si la liste est close, la projection le dit.
3. Chaque élève flashe le QR code, saisit son nom et son prénom, puis **Enregistrer**. Pas de code à taper, pas de compte : la page tient sur un téléphone.
4. Les inscrits apparaissent sur votre page en quelques secondes, par ordre alphabétique, avec la **date et l'heure d'enregistrement**. Un bouton **Retirer** efface une ligne fantaisiste.
5. **Export Excel** télécharge le classeur : nom, prénom, date et heure.

La liste est **conservée** : on la retrouve dans la carte **Listes de classe**, avec son effectif. **Clore la liste** ferme les inscriptions sans rien effacer, **Rouvrir** les rouvre. Seul **Supprimer**, sur la page de la liste ou à côté du bouton **Excel** de la carte, l'efface avec ses inscrits, après confirmation.

Quelques garde-fous : un élève qui valide deux fois n'apparaît qu'une fois (casse ignorée), une liste ne dépasse pas 500 inscrits, et un nom saisi comme `=1+1` reste du texte dans le classeur, pas une formule. Les heures sont stockées en UTC et affichées à l'heure de Paris.

La carte se **replie** d'un clic sur son titre, et le navigateur s'en souvient d'une visite à l'autre (`admin_folds.js`).

**Demander aussi l'adresse e-mail.** Cochée à la création, cette case ajoute un champ au formulaire : chaque élève saisit son nom, son prénom et son **adresse e-mail**. La liste porte alors l'étiquette « e-mail » dans la carte. Une adresse sans arobase ou sans domaine est refusée, le nom saisi restant en place. Un élève qui revient avec une autre adresse ne crée pas de doublon : sa nouvelle adresse remplace l'ancienne. Le classeur (`emails-<nom>.xlsx`) ajoute une colonne **Adresse e-mail**. La colonne `roster.kind` (`class` ou `email`) garde ce choix ; une base déjà déployée reçoit ses deux colonnes au démarrage.

Le QR code est dessiné dans le navigateur de l'enseignant par `qrcode-generator` (Kazuhiko Arase, licence MIT), copié dans `atelier/static/js/vendor/` : aucune dépendance Python de plus à installer sur l'hébergement.

### Les demandes d'exercices

La page **Demandes d'exercices** de l'espace enseignant fait écrire des exercices à partir de vos documents de cours. Vous choisissez le nombre d'exercices, leur nature (compléter, prédire, trouver le bug, QCM) et leur rangement (un chapitre existant ou un nouveau), vous déposez vos documents (PDF, Word, PowerPoint, images, texte, code…) et vous envoyez.

L'application n'écrit rien elle-même. Elle ouvre une **issue** sur votre dépôt GitHub ; une Action (`.github/workflows/evalio-generation.yml`) y répond : elle télécharge les documents et laisse **Claude Code** écrire le module comme les autres, vérifier les sorties en exécutant le code et lancer les tests. Claude ne publie rien lui-même : il tourne avec un jeton en lecture seule. Un second job, sans Claude, vérifie que son travail ne touche ni aux workflows ni à la configuration, relance les tests, puis ouvre la **pull request**. Les exercices n'arrivent en production que lorsque vous fusionnez cette PR : le déploiement habituel prend alors le relais.

```mermaid
flowchart LR
  A[Formulaire + documents] --> B[Issue GitHub]
  B --> C[Action : Claude Code]
  C --> D[Pull request]
  D -->|relue et fusionnée| E[Déploiement]
  D -.->|PR ouverte| F[Documents supprimés]
```

**Les documents ne quittent le serveur que pour l'Action.** Le dépôt est public, et l'issue avec lui : elle ne porte que la demande et son numéro, jamais les documents ni de lien vers eux. L'Action les télécharge avec une clé partagée, `ATELIER_DOCS_KEY`, connue d'elle et de l'application seules — Claude Code, qui lit des documents non fiables, ne la voit pas. Les documents sont supprimés du serveur dès que la pull request est ouverte (ou que Claude a refusé la demande), et au plus tard **7 jours** après le dépôt.

**Une demande qui échoue se relance sans rien redéposer.** Sur un échec, les documents restent sur le serveur, et l'Action le signale en commentaire de l'issue, avec le lien du run : il suffit d'y cliquer **Re-run jobs › Re-run all jobs**. Passé 7 jours, les documents sont effacés et la demande est à refaire.

#### Mise en place

La fonctionnalité est facultative : sans les réglages ci-dessous, la page explique ce qui manque et le reste de l'application fonctionne comme avant.

1. **Trois secrets de plus**, dans *Settings → Secrets and variables → Actions* :
   - **ANTHROPIC_API_KEY** : votre clé API Anthropic, utilisée par l'Action seule.
   - **ATELIER_DOCS_KEY** : une chaîne aléatoire de 32 caractères au moins (`python3 -c "import secrets; print(secrets.token_urlsafe(32))"`).
   - **ATELIER_GITHUB_TOKEN** : un *fine-grained personal access token* (*Settings* de votre compte → *Developer settings*), limité **à ce seul dépôt**, avec la seule permission **Issues : Read and write**. L'application s'en sert pour ouvrir l'issue ; c'est parce que l'issue est ouverte en votre nom que l'Action accepte de la traiter.
2. L'application GitHub de Claude n'est pas nécessaire : l'Action passe par le jeton du workflow, dont les droits sont bornés job par job.
3. Dans *Settings → Actions → General*, cochez **Allow GitHub Actions to create and approve pull requests** : sans cela, l'Action ne peut pas ouvrir la PR.
4. Recommandé : une règle de protection sur `main` qui impose une pull request, **au moins une approbation** et le statut **Tests** (`.github/workflows/tests.yml`). La relecture humaine est le dernier rempart, y compris contre un document piégé.
5. Poussez un commit : le déploiement écrit `ATELIER_GITHUB_TOKEN`, `ATELIER_DOCS_KEY` et le nom du dépôt dans le `.env` du site.

Le compte gratuit de PythonAnywhere n'autorise les connexions sortantes que vers une liste de sites : l'application n'en a besoin que vers `api.github.com`. Claude, lui, tourne dans l'Action, pas sur PythonAnywhere.

**Le coût** : chaque demande lance une session de Claude Code qui lit le code, écrit le module et fait tourner les tests — comptez quelques dollars de tokens par demande, à mesurer sur les premières. Le fichier `CLAUDE.md`, à la racine, lui donne les règles d'un bon exercice : c'est lui qu'il faut enrichir si les PR s'écartent de ce que vous attendez.

### Comptes : un administrateur, des enseignants

Nous sommes plusieurs à tenir des sessions sur la même installation. Il y a donc deux sortes de comptes, et **une seule différence entre elles**.

L'**administrateur** est celui des variables d'environnement (`ATELIER_ADMIN_USER` / `ATELIER_ADMIN_PASSWORD`). Il n'est pas dans la base : c'est le compte de secours, celui qui existe avant qu'aucune table ne soit remplie. **Lui seul gère les comptes**, depuis l'onglet **Comptes**.

Un **compte enseignant** est créé par l'administrateur : un identifiant, un mot de passe de 8 caractères minimum. Il fait tout le reste de l'espace enseignant — créer des sessions, les lancer, suivre les copies en direct, exporter les notes, importer des QCM, clôturer, consulter l'historique. **Il ne peut pas créer de compte**, ni réinitialiser le mot de passe d'un autre, ni en supprimer un : la page des comptes lui répond `403`.

| | Administrateur | Compte enseignant |
| --- | --- | --- |
| Créer, lancer, clôturer une session | oui | oui |
| Suivi direct, export CSV, historique | oui | oui |
| Importer et supprimer un QCM | oui | oui |
| Supprimer une session clôturée, et ses copies | oui | oui |
| Créer un compte, changer un mot de passe, supprimer un compte | **oui** | **non** |

Trois points de mise en œuvre :

- **Les mots de passe sont hachés** (`werkzeug.security`, scrypt) — jamais stockés en clair. L'administrateur ne peut pas relire celui d'un collègue, seulement le remplacer.
- **Les sessions portent le nom de leur auteur**, visible dans la liste des sessions en cours et dans l'historique. Tout le monde voit tout : à plusieurs sur une classe, cacher les sessions des autres compliquerait plus que ça n'aiderait.
- **Supprimer un compte ne supprime pas ses sessions.** Elles portent les copies des élèves, et l'historique de la classe ne dépend pas de qui a cliqué. Le compte supprimé, lui, ne peut plus se connecter.

L'identifiant de l'administrateur ne peut pas être repris par un compte enseignant, à la casse près : deux comptes indiscernables sur l'écran de connexion seraient un piège.

### Mode examen

Une case à cocher **à côté de l'intitulé**, au moment de créer la session. Décochée, rien ne change : l'élève voit sa note, ses réussites, la valeur de chaque exercice et la correction ligne à ligne, comme depuis toujours. C'est le mode d'entraînement, et il reste le défaut.

Cochée, **l'application ne dit plus à l'élève s'il a juste.** Ce qui change pour lui — les deux dernières lignes touchent au barème, et sont expliquées juste après :

| | Entraînement | Mode examen |
| --- | --- | --- |
| Verdict après validation | « Exact. Motif validé. » / « Ce n'est pas la bonne réponse. » | « Réponse enregistrée. » |
| Note en cours, bandeau du bas | `12,50 / 20` | *rien* |
| Compteur du bandeau supérieur | `3 / 8 motifs` **réussis** | `3 / 8` **traités** |
| Liste des exercices | ✓ vert sur les exercices réussis | ☑ neutre sur les exercices traités |
| Valeur de l'exercice en cours | « vaut 2,50 pts », « vaut encore… » | *rien* |
| Diff ligne à ligne | lignes fausses surlignées | sortie affichée sans marques |
| Cible d'un exercice de prédiction | dévoilée une fois trouvée | jamais dévoilée |
| Explication d'une question de QCM | montrée une fois la bonne réponse trouvée | jamais montrée |
| Page de remise | note sur 20 et détail par motif | « copie enregistrée », questions traitées |
| **Sorties de fenêtre et pénalités** | **affichées** | **affichées** |
| **Cible d'un motif à reproduire** | **affichée** | **affichée** |
| Coût d'un essai manqué | ⅓ de la valeur de l'exercice | **aucun** |
| Ce que retient la note | avoir trouvé, même après coup | **la réponse présente à la remise** |

Deux choses restent donc visibles, et c'est voulu :

- **Les pénalités de sortie de fenêtre.** Elles ont été annoncées avant l'épreuve, sur la page d'identification puis sur l'écran d'entrée ; une sanction annoncée doit se voir au moment où elle tombe. Le popup de rappel et la pastille du bandeau supérieur fonctionnent comme d'habitude.
- **Le motif à reproduire.** C'est l'énoncé, pas la correction : sans lui l'exercice n'existe pas. L'élève peut comparer sa sortie à la cible de ses propres yeux — ce que l'application ne fait plus pour lui, c'est trancher.

Une **boucle infinie** reste annoncée elle aussi : sans arrêt, il n'y a aucune sortie à afficher, et le silence passerait pour une panne. C'est un fait sur le programme de l'élève, lisible dans le code qu'il a sous les yeux, et non un verdict sur sa réponse.

**Ce n'est pas seulement de l'habillage.** Le serveur ne descend pas l'information : la réponse de `/api/task/<clé>/check` ne contient ni `ok`, ni `diff`, ni `target`, ni `note`, ni `first_time`, ni `stakes` ; `/api/task/<clé>` rend `solved: null` et `answered: true/false`. Un élève qui interroge l'API à la main n'apprend rien de plus que la page. Un test le vérifie **pour les quatre modes d'exercice**, sur une bonne comme sur une mauvaise réponse.

**Côté enseignant, rien n'est caché.** La réussite, les tentatives, les essais manqués et la note remontent comme d'habitude dans le suivi direct, l'export CSV et la clôture — seul le calcul de la note suit le barème d'examen décrit ci-dessous, en direct comme à la clôture. Une pastille **mode examen** signale le régime sur la page de la session, dans la liste des sessions en cours et dans l'historique, et la page de la session rappelle la règle sous la pastille.

#### Le barème en mode examen

**Un essai manqué ne retire aucun point.** La sanction existe pour qu'un élève ne puisse pas essayer les réponses une par une jusqu'à tomber juste — et cela suppose que l'application lui dise *quand* il tombe juste. En examen elle ne le dit plus : la sanction n'a plus de cible, et elle punirait surtout celui qui revient sur sa réponse sans savoir s'il a raison de le faire.

**En échange, la copie est jugée sur la réponse qu'elle porte à la remise**, et non sur le fait d'avoir trouvé une fois. Un exercice réussi puis modifié n'est plus acquis ; un exercice raté puis corrigé l'est. Vider ses menus, ou effacer sa prédiction, retire l'acquis de la même façon : la copie ne porte plus de réponse.

Les deux règles vont **ensemble**, et c'est ce qui rend le mode examen notable. Un essai gratuit *et* une réussite acquise pour toujours se combineraient en une faille : passer en revue les quatre propositions d'un QCM garantirait le point, sans rien comprendre et sans rien payer. Avec la seconde règle, celui qui les essaie toutes laisse dans sa copie la dernière proposition essayée — juste une fois sur quatre, par chance. Un test le vérifie.

En entraînement, rien de tout cela ne change : un exercice trouvé reste trouvé, on peut y revenir pour comprendre sans risque, et les essais manqués coûtent comme avant.

Côté suivi direct, la colonne **Essais manqués** continue de les compter — c'est une information utile sur la façon dont l'élève a cherché — mais la colonne **Points perdus** reste à zéro. Les deux ne se contredisent pas : les essais ont eu lieu, ils n'ont rien coûté.

### Mode révision

La case **Révision**, à la création d'une session, sert aux séances où l'élève **a le droit de relire son cours** : la page ne passe pas en plein écran, la fenêtre n'est pas surveillée, et le serveur ignore toute sortie qu'on lui signalerait. Aucune pénalité de sortie ne peut donc tomber. Le reste ne change pas : **les essais manqués coûtent comme d'habitude**, et la note est calculée de la même façon.

L'élève en est prévenu sur la page d'inscription et avant de commencer. Une pastille **révision** signale le régime sur la page de la session, dans la liste des sessions en cours et dans l'historique. La case se combine avec **Mode examen** : l'élève consulte son cours sans savoir si ses réponses sont justes.

### Surveillance de la fenêtre

En dehors du mode révision, l'épreuve s'ouvre en plein écran. Une « sortie » est tout passage hors de l'état surveillé : changement d'onglet, sortie du plein écran, ou perte du premier plan. À chaque sortie, un popup s'ouvre avec un décompte de 3 secondes.

| Sortie | Conséquence |
| --- | --- |
| 1<sup>re</sup> | Avertissement, aucun point retiré |
| 2<sup>e</sup> | &minus;2 points |
| 3<sup>e</sup> et suivantes | &minus;3 points |

Le décompte est un rappel à l'ordre : la pénalité dépend du rang de la sortie, pas du délai de retour. Ce délai est néanmoins enregistré et visible par l'enseignant.

Ces pénalités-là frappent la copie entière. Une seconde sanction, indépendante, porte sur le seul motif en cours : voir **Le coût d'un essai manqué**.

⚠️ **Aucune boîte de dialogue native dans la page d'épreuve.** Un `window.confirm()` fait perdre le focus à la page : la surveillance le comptait comme une sortie, et l'élève était pénalisé pour avoir simplement cliqué sur « Remettre ma copie ». La confirmation de remise est donc une boîte dessinée dans la page. Un test refuse tout `confirm`, `alert` ou `prompt` dans `exercise.js`.

Si le navigateur refuse le plein écran, la surveillance se rabat sur la détection du changement d'onglet et l'étudiant en est informé.

### Les exercices d'entrée

Quatre exercices du module « Les boucles », sur la boucle simple, avant toute imbrication.

| Exercice | Ce qu'il fait travailler | Le trou |
| --- | --- | --- |
| Une ligne d'étoiles | Le principe même de la répétition | la condition d'arrêt |
| Compte à rebours | Un compteur qui descend : la borne change de camp | la condition d'arrêt |
| Le pas de la boucle | Nombre de tours ≠ valeurs prises par le compteur | le pas (`j++`, `j += 2`…) |
| La boucle while | L'incrément n'est plus automatique | ce qui fait avancer `j` |

Le dernier réserve un piège utile : l'option `j--` produit une **boucle infinie**. Le moteur la détecte (`InfiniteLoop`), n'essaie pas de produire une sortie, et la trace montre six tours puis « le test reste vrai : la boucle ne s'arrête jamais ».

Ces quatre exercices se distinguent des motifs sur deux points :

**Un rappel de cours** est affiché au-dessus de l'énoncé : les trois parties du `for`, le compteur qui part de zéro, le test évalué *avant* chaque tour.

**Une trace d'exécution** apparaît après chaque compilation. Elle déroule la boucle tour par tour — valeur de `j`, test avec ses valeurs substituées, verdict, action, sortie accumulée — et se termine sur le tour où le test devient faux :

| Tour | j | Test | | Action | Sortie |
| --- | --- | --- | --- | --- | --- |
| 6 | 5 | `5 <= 6` | ✓ vrai | `printf("*")` puis `j++` | `******` |
| 7 | 6 | `6 <= 6` | ✓ vrai | `printf("*")` puis `j++` | `*******` |
| — | 7 | `7 <= 6` | ✗ faux | on sort de la boucle | `*******` |

Le point essentiel : **la trace déroule le choix de l'élève, pas la réponse attendue.** Une borne fausse produit une trace fausse, et l'erreur de dépassement devient visible à la ligne près, au lieu de rester un « il y a une étoile de trop ».

Techniquement, un motif expose une trace en définissant `trace(params, get, text)` sur son `Pattern`. Les autres renvoient `None` et l'interface masque le tableau. Deux fabriques couvrent les cas courants : `condition_trace` quand le trou est la condition, `step_trace` quand c'est le pas. Un test vérifie que **la dernière ligne de la trace égale toujours la sortie produite**, pour chaque option et chaque taille.

### Le mode « prédire la sortie »

Le code est donné complet, sans trou. L'élève lit, déroule mentalement, et écrit le résultat dans une zone de texte.

C'est le mode le plus résistant à une IA : il n'y a pas d'énoncé à coller, seulement un code à comprendre. Et c'est le seul où **la cible ne descend jamais jusqu'au navigateur** tant qu'elle n'est pas trouvée :

- `/api/task/<clé>` renvoie `target: null` pour ces exercices ;
- une réponse fausse reçoit un verdict **ligne par ligne sur ce que l'élève a écrit**, sans le contenu attendu, et sans même le nombre de lignes de la cible — seulement un indicateur « le compte ne correspond pas » ;
- la sortie attendue n'apparaît qu'une fois l'exercice réussi.

Les espaces de début comptent, ceux de fin sont ignorés, et les lignes vides finales sont retirées avant comparaison.

`predict_from()` dérive un exercice de prédiction à partir de n'importe quel motif existant : il remplit les trous avec la sélection de référence et bascule le mode. Ajouter une prédiction sur un nouveau motif tient en cinq lignes. Son rappel de cours parle de boucles ; `lesson=` le remplace quand le motif n'en a pas, comme une fiche de réseau.

### Le mode « trouver le bug »

Un code fautif, la sortie qu'il **devrait** produire, celle qu'il produit **réellement**, et quatre causes possibles. L'écart est sous les yeux : ce qui fait l'exercice, c'est de l'expliquer.

Le catalogue en compte seize : dix en C, quatre en Linux et deux en réseau. Quelques-uns, pour donner le ton :

| Exercice | Le défaut *(réservé à l'enseignant)* | Ce qu'on observe |
| --- | --- | --- |
| Bug : le triangle rectangle | `j < i` au lieu de `j <= i` | Première ligne vide, une étoile manque partout |
| Bug : la ligne d'étoiles | `j > n` au lieu de `j < n` | Rien du tout : le test est faux dès le premier passage |
| Bug : les n lignes | Accolades manquantes : une seule instruction dans la boucle | Toutes les étoiles sur une seule ligne |
| Bug : la somme de 1 à n | `total = 0` **dans** la boucle | Le résultat vaut le dernier terme, pas la somme |
| Bug : la liste écrite dans un fichier | `>` au lieu de `>>` | Une seule ligne : le fichier est vidé à chaque tour |
| Bug : la liste sans doublon | `uniq` sans `sort` | Les doublons non consécutifs restent |
| Bug : compter les lignes du rapport | `$fichier` sans guillemets | Deux erreurs, et un `0 total` |
| Bug : joindre la passerelle | Masque `/25` au lieu de `/24` | La diffusion tombe en `.127`, la passerelle en `.254` est hors du réseau |

**Le nom de l'exercice désigne le but du programme, jamais son défaut.** Un titre comme « la borne exclue » donnerait la réponse avant lecture. Le nom du défaut part dans `teacher_note`, que seul le formulaire de composition affiche — un test vérifie qu'il ne descend jamais dans la réponse envoyée à l'élève.

Chaque cause porte sa propre explication, affichée après le choix — y compris les mauvaises. Choisir « la condition devrait être `i <= n` » sur les accolades manquantes répond : *« Non : le nombre d'étoiles est correct. C'est leur répartition en lignes qui ne l'est pas. »* Le retour est donc utile même quand l'élève se trompe.

Les diagnostics sont des phrases, pas du code : ils s'affichent en boutons radio, et leur ordre est mélangé par étudiant. Deux tests vérifient que chaque exercice présente bien un écart visible à **toutes** les tailles tirables, et que chaque option porte une explication.

`debug_pattern()` construit un tel exercice à partir de son gabarit fautif, d'une fonction pour la sortie attendue, d'une autre pour la sortie obtenue, et des quatre diagnostics. L'intitulé dit « Ce programme devait… » ; `sujet=` le change quand on lit une configuration ou un plan d'adressage.

### Les huit motifs imbriqués

Pour la ligne `i` (à partir de 0), voici les formules attendues. L'étudiant ne les écrit pas : il les reconnaît parmi quatre propositions par menu.

| Motif | Espaces | Étoiles / contenu |
| --- | --- | --- |
| Carré | 0 | `n` |
| Triangle rectangle | 0 | `i + 1` |
| Triangle inversé | 0 | `n - i` |
| Triangle aligné à droite | `n - 1 - i` | `i + 1` |
| Losange (2·h lignes, L symétrique) | `h - 1 - L` | `2 * (L + 1)` |
| Pyramide (groupes « \* ») | `n - 1 - i` | `i + 1` groupes |
| Carré magique (if de bord) | — | `*` si bord, sinon `o` |
| Table de multiplication | — | `v * k`, k de 1 à 9, `v` lu au clavier |

Le carré magique introduit le `if` ; la table introduit `scanf` et une entrée utilisateur.

L'enseignant choisit à la création de la session quels motifs composent l'épreuve.

### Modèle d'un exercice

Le cœur est un moteur piloté par des données : chaque exercice est un objet décrivant sa cible, son code à trous et sa logique de génération. Le rendu est séparé du contenu.

- `name`, `brief`, `why` : libellés affichés à l'élève.
- `teacher_note` : mention réservée au formulaire de composition.
- `lesson` : rappel de cours facultatif, affiché au-dessus de l'énoncé.
- `level` : la difficulté, de 1 à 4, et `mode` : compléter, prédire, diagnostiquer, ou QCM.
- `dim` / `value` / `dims` : paramètre tirable (`n`, `h`), valeur saisie (`v`), ou plusieurs tirages croisés.
- `derive` : paramètres déduits des tirages — une phrase choisie dans une liste, les valeurs d'un tableau, le contenu d'un fichier.
- `blanks` : les menus à compléter ; chaque option porte son texte — code C ou fragment de commande — et la fonction Python équivalente.
- `tpl` : le gabarit de code, mélange de texte et de marqueurs de trou.
- `rows(params, get)` : produit chaque ligne à partir des fonctions choisies ; sert à la fois à la cible (choix de référence) et à la sortie de l'élève.
- `broken(params)` : en mode diagnostic, la sortie que produit réellement le code fautif.
- `trace(params, get, text)` : déroulé pas à pas facultatif, pour les exercices qui enseignent le mécanisme plutôt que le motif.

Une sélection est donc juste **exactement quand elle reproduit la cible** : il n'y a pas de table de bonnes réponses à maintenir en parallèle du moteur.

Cycle d'un exercice :

```mermaid
flowchart LR
  A[Lire la cible] --> B[Choisir dans les menus]
  B --> C[Compiler, ou executer]
  C --> D{Conforme ?}
  D -->|non| B
  D -->|oui| E[Exercice suivant]
```

La comparaison se fait ligne à ligne, après suppression des espaces de fin, et surligne les écarts.

### La difficulté, visible des deux côtés

Chaque exercice porte son niveau, signalé **par des points autant que par la couleur** — `●○○○` à `●●●●` — pour rester lisible en niveaux de gris et pour un daltonien.

L'élève les voit sur les boutons de navigation et à côté du titre de l'exercice courant ; l'enseignant, dans le formulaire de composition. Mêmes repères, mêmes teintes.

### La fiche d'un exercice

Cliquer sur le **titre d'un exercice**, n'importe où dans la console d'administration, ouvre sa fiche : l'énoncé, ce que l'exercice travaille, le rappel de cours affiché à l'élève, la **sortie attendue**, le code complété par la réponse de référence, et les menus avec la bonne option marquée d'une coche. En mode diagnostic, la fiche montre les deux sorties côte à côte, le nom du défaut et l'explication attachée à chaque cause.

Trois points d'entrée mènent à la même fiche : le formulaire de composition, le récapitulatif d'une session, et les en-têtes de colonne du suivi direct.

La fiche est **tirée sur une graine fixe** : deux lectures montrent le même énoncé, alors que chaque élève, lui, reçoit le sien. Le pied de la fiche le rappelle, pour qu'on ne prenne pas l'exemple pour la seule forme possible.

Elle sert aussi de garde-fou : la réponse de référence et le nom du défaut y sont en clair. La route `/admin/api/patterns/<clé>` est donc derrière l'authentification enseignant, et un test vérifie qu'elle répond `401` sans session.

### Barème

`note = somme des motifs réussis − pénalités de sortie`, bornée à l'intervalle [0, 20].

Les motifs pèsent tous le même poids : dans une session de huit, chacun vaut 2,50 points. Mais un motif **ne rapporte sa valeur pleine que s'il est trouvé du premier coup**.

### Le coût d'un essai manqué

Sans cela, un élève pouvait essayer les réponses une par une jusqu'à tomber juste, et décrocher la note pleine sans rien comprendre. Un essai manqué retire donc une part de la valeur du motif — **et de ce motif-là seulement**, à la différence des sorties de fenêtre qui frappent la copie entière.

La part retirée dépend du **nombre de réponses que le motif propose** :

`part gardée = 1 − essais manqués / (réponses possibles − 1)`, plancher à zéro.

Un motif à `r` réponses en a `r − 1` de fausses : les avoir toutes essayées ramène le motif à zéro. Chercher au hasard ne rapporte donc rien, et le prix d'un essai reste proportionné à la facilité de deviner.

| Motif | Réponses | Un essai manqué coûte | Zéro après |
| --- | --- | --- | --- |
| Un menu de quatre options | 4 | ⅓ de sa valeur | 3 essais manqués |
| Deux menus de quatre options | 16 | 1/15 de sa valeur | 15 essais manqués |
| Diagnostic (quatre causes) | 4 | ⅓ de sa valeur | 3 essais manqués |
| Prédiction (texte libre) | — | ⅓ de sa valeur | 3 essais manqués |
| Question de QCM | 4 | ⅓ de sa valeur | 3 essais manqués |
| Fiche de révision : cinq menus de quatre options, une ligne par menu | 16 | 1/15 de sa valeur | 15 essais manqués |

**Les fiches de révision font exception** (chapitres Révisions et Allemand). Chaque menu y a sa propre ligne de sortie : le diff dit quel trou est faux, et l'élève corrige les trous un par un. On y compte donc les réponses possibles comme **la somme des erreurs de chaque menu, plus une** — et non le produit des combinaisons, qui, à cinq menus de quatre options, en ferait 1 024 et rendrait un essai manqué presque gratuit. C'est le champ `per_blank` du motif (cf. `one_line_per_blank` dans `atelier/engine.py`) ; un test vérifie que chaque fiche marquée l'est à raison.

La prédiction n'a pas de réponses énumérables : elle reçoit l'allocation d'un menu à quatre options (`PREDICT_CHOICES`, dans `engine.py`), pour que l'acharnement y coûte comme ailleurs.

Tout ce tableau est celui de l'**entraînement**. En mode examen, `scoring.shares_of()` est appelé avec `count_wrong=False` et la colonne du coût vaut zéro partout : voir **Le barème en mode examen**.

Trois garde-fous accompagnent la règle :

- **L'élève est prévenu avant de jouer**, jamais après. L'écran d'accueil énonce la règle, et chaque motif porte une pastille qui dit ce qu'il vaut encore et ce qu'un essai manqué lui coûtera. Un barème qui sanctionne en silence serait un piège.
- **Un menu incomplet n'est pas un essai** : la réponse est refusée avant d'être comptée.
- **Un motif déjà validé ne peut plus rien perdre** : on peut y revenir pour comprendre, sans risque.
- **En mode examen, la règle ne s'applique pas du tout** : la pastille disparaît, et un essai manqué ne coûte rien. La copie y est jugée sur la réponse qu'elle porte à la remise. Voir **Le barème en mode examen**.
- **Un QCM ne commente pas les mauvaises réponses.** L'explication n'arrive qu'une fois la bonne trouvée : la livrer plus tôt reviendrait à donner la réponse, et il suffirait de la recocher. Celui qui épuise les quatre propositions finit de toute façon par la lire.

Un motif jamais trouvé ne rapporte rien, quels qu'aient été les essais : la perte s'arrête à zéro et ne mord pas sur les autres motifs.

Côté enseignant, les essais manqués remontent dans le suivi direct (une tuile, une colonne, et une pastille liserée sur les motifs arrachés), dans l'export CSV et dans le récapitulatif de l'élève.

### Migrations de la base

`init_db()` rejoue `schema.sql` à chaque démarrage, mais `CREATE TABLE IF NOT EXISTS` laisse intactes les tables déjà en place : une base déployée avant l'ajout d'une colonne ne l'aurait jamais. `db.ADDED_COLUMNS` liste les colonnes ajoutées après coup, et `_catch_up()` les pose au démarrage si elles manquent. C'est idempotent, et les copies d'avant ne sont pas sanctionnées rétroactivement : `wrong_attempts` y vaut zéro, `session.exam_mode` vaut zéro — une session d'avant ne bascule pas en examen par surprise — et `session.created_by` reste vide.

Les **tables** nouvelles, elles, n'ont besoin de rien : `CREATE TABLE IF NOT EXISTS` les crée au démarrage suivant. C'est ainsi que `teacher` est arrivée sur les bases déjà déployées.

### Routes

| Route | Accès | Rôle |
| --- | --- | --- |
| `/` | public | Identification (nom, prénom, code de session) |
| `/s/<code>` | public | **Lien à transmettre** : le code y est déjà, l'élève ne saisit que son identité |
| `/exercice` | étudiant | L'épreuve |
| `/termine` | étudiant | Copie remise et détail de la note |
| `/admin/login` | public | Connexion — administrateur ou compte enseignant |
| `/admin/` | enseignant | Créer une session, lister celles en cours |
| `/admin/comptes` | **administrateur** | Créer et lister les comptes enseignants |
| `/admin/comptes/<id>/password` | **administrateur** | Remplacer un mot de passe (POST) |
| `/admin/comptes/<id>/delete` | **administrateur** | Supprimer un compte (POST) |
| `/admin/sessions/<id>` | enseignant | Lancer, suivre en direct, terminer |
| `/admin/api/patterns/<clé>` | enseignant | Les attendus d'un exercice, pour sa fiche |
| `/admin/qcm` | enseignant | Importer un classeur Excel (POST) |
| `/admin/qcm/modele.xlsx` | enseignant | Le modèle à remplir, rempli du QCM Docker |
| `/admin/qcm/<clé>/delete` | enseignant | Retirer un QCM importé (POST) |
| `/admin/qcm/sections` | enseignant | Créer une section du chapitre QCM (POST) |
| `/admin/qcm/sections/<id>/rename` | enseignant | Renommer une section (POST) |
| `/admin/qcm/sections/<id>/delete` | enseignant | Supprimer une section ; ses QCM reviennent sous « Sans section » (POST) |
| `/admin/api/qcm/sections/place` | enseignant | Glisser-déposer : l'ordre complet d'une section (POST JSON) |
| `/admin/historique` | enseignant | Sessions closes, moyennes, export |
| `/admin/demandes` | enseignant | Demander des exercices, suivre les demandes envoyées |
| `/demandes/<id>/documents.zip` | **clé partagée** | Documents d'une demande, pour l'Action |
| `/demandes/<id>/termine` | **clé partagée** | PR ouverte ou demande refusée : supprime les documents (POST) |
| `/admin/sessions/<id>/export.csv` | enseignant | Notes au format CSV (séparateur `;`) |
| `/l/<code>` | public | **Page du QR code** d'une liste de classe : nom, prénom (et adresse e-mail si elle est demandée), Enregistrer |
| `/admin/listes` | enseignant | Créer une liste de classe (POST ; case `ask_email` pour demander l'adresse e-mail) |
| `/admin/listes/<id>` | enseignant | QR code, inscrits en direct, clore, rouvrir, supprimer |
| `/admin/listes/<id>/projection` | enseignant | Le QR code seul, en grand, pour une fenêtre à part |
| `/admin/api/listes/<id>` | enseignant | Les inscrits, relus toutes les 3 s |
| `/admin/listes/<id>/export.xlsx` | enseignant | La liste au format Excel |

### Structure du code

```
flask_app.py            Point d'entrée WSGI
design/                 Sources graphiques, exclues du déploiement
outils/logo.py          Régénère les déclinaisons du logo
outils/verif_linux.py   Confronte les sorties du chapitre Linux au vrai shell
outils/diag_base.py     Mode de journalisation et disque de la base déployée
atelier/
  __init__.py           Fabrique d'application et configuration
  db.py                 Connexion SQLite, une par requête
  schema.sql            Schéma (teacher, session, student, task, incident, qcm_*, roster*)
  accounts.py           Comptes : l'administrateur, et les profils qu'il cree
  engine.py             Socle du moteur : structures, fabriques, correction
  exercises.py          Catalogue : chapitres, modules, registre
  qcm.py                Chapitre QCM : import Excel, modèle, rechargement
  sections.py           Chapitre QCM : sections de l'enseignant, rangement des QCM
  generation.py         Demandes d'exercices : issue GitHub, documents éphémères
  roster.py             Listes de classe : QR code, inscriptions (adresse e-mail en option), export Excel
  modules/              Un fichier par module d'exercices
    boucles.py  conditions.py  chaines.py
    tableaux.py  recursif.py   arguments.py
    linux_commun.py     Ce que les modules Linux partagent : session, listings
    linux_fichiers.py   linux_filtres.py
    linux_droits.py     linux_shell.py
    linux_jeux.py       Les commandes du jeu de missions, avec quelques QCM
    reseau_commun.py    Ce que les modules Réseau partagent : fiche, calcul bit à bit
    reseau_masques.py
    docker_bases.py     Chapitre Docker : les questions de la première séance
    docker_securite.py  Chapitre Docker : Trivy et durcissement des images
    cyber_ebios.py      Chapitre Cybersécurité : l'analyse de risque EBIOS RM
    cyber_iam.py        Chapitre Cybersécurité : identités et cycle de vie (JML)
    cyber_sso.py        Chapitre Cybersécurité : authentification, SSO et fédération
    cyber_iga.py        Chapitre Cybersécurité : habilitations, rôles et séparation des tâches
    secu_hash.py        Chapitre Programmation sécurisée : hachage, signature, mots de passe
    secu_scapy.py       Chapitre Programmation sécurisée : trames, scan de ports, ARP
    secu_surveillance.py  Chapitre Programmation sécurisée : écoute HTTP, SYN, seuil d'alerte
    secu_chiffrement.py   Chapitre Programmation sécurisée : Fernet, clé hors du code, RGPD
    bdd_maintenance.py  Chapitre Base de données : requêtes SQL sur la base de maintenance
    qcm_docker.py       Le QCM livré avec l'application
  scoring.py            Barème : valeur d'un motif, essais manqués, pénalités
  student.py            Parcours étudiant et API
  admin.py              Espace enseignant, suivi direct, historique
  templates/            Gabarits Jinja
  static/
    css/style.css       Thème clair/sombre
    img/                Logo Evalio (clair et sombre), favicon
    js/proctor.js       Surveillance de la fenêtre
    js/exercise.js      Page d'exercice
    js/admin_compose.js Composition d'une session : plis et sélections
    js/admin_sections.js Chapitre QCM : glisser-déposer des QCM entre sections
    js/admin_preview.js Fiche d'un exercice, côté enseignant
    js/admin_live.js    Suivi direct (interrogation toutes les 5 s)
    js/admin_roster.js  Liste de classe : QR code, inscrits
    js/roster_projection.js  Fenêtre de projection d'une liste de classe
    js/admin_folds.js   Cartes repliables du tableau de bord, état retenu
    js/vendor/          qrcode-generator (MIT), dessin du QR code
test_atelier.py         Tests de bout en bout
.env                    Genere par le deploiement, jamais versionne
```

**Ajouter un exercice** se fait dans le fichier de son module : un objet `Pattern` décrit son gabarit, ses menus et sa fonction `rows`. Rien d'autre à modifier.

Un exercice peut tirer **plusieurs paramètres** (`dims`) et en **dériver** d'autres (`derive`) — une phrase choisie dans une liste, les valeurs d'un tableau, la ligne de commande d'un programme. Le tirage reste déterministe par étudiant.

### Une leçon apprise en écrivant ces modules

Le test qui vérifie qu'**aucun distracteur ne reproduit la sortie attendue** a rejeté une douzaine d'exercices pendant leur écriture. Les coïncidences sont plus fréquentes qu'on ne l'imagine : pour « l'hiver sera pluvieux » il y a autant de `r` que d'espaces ; pour `{-3, 4, -2, -6, 5, 2}` la somme et la soustraction alternée valent toutes deux 0.

La parade est générale : **afficher le déroulé, pas seulement le résultat**. Un accumulateur qui s'affiche à chaque tour, les positions trouvées et pas juste leur nombre, la trace de la recherche plutôt que la valeur finale. Deux chemins différents finissent parfois au même endroit ; ils n'y passent jamais de la même façon. Et l'élève y gagne : il voit où son raisonnement dévie.

### Spécifications techniques

- **Stack :** Python, Flask, SQLite. Côté navigateur, HTML, CSS et JavaScript vanilla — aucun framework, aucune étape de build.
- **Dépendances :** Flask, et openpyxl pour la lecture des classeurs de QCM (`requirements.txt`). L'application démarre même si openpyxl manque : seuls l'import et le modèle répondent alors par un message. La seule ressource externe chargée par le navigateur est Google Fonts.
- **Thèmes :** clair et sombre, suivant le réglage système, avec bascule manuelle (utile au vidéoprojecteur).
- **Persistance :** SQLite. Les copies, les sorties de fenêtre et les notes sont conservées — c'est ce qui rend l'historique possible. Côté navigateur, seul le thème est stocké (`localStorage`, encadré d'un `try/catch`).
- **Accessibilité :** focus clavier visible, `prefers-reduced-motion` respecté, statuts jamais portés par la couleur seule (toujours doublés d'un glyphe et d'une infobulle).
- **Responsive :** du mobile au grand écran ; le code et les grilles défilent horizontalement si besoin.

> **Note d'évolution.** La première version du projet visait un fichier HTML autonome, sans backend ni donnée élève stockée. L'ajout de l'identification, du suivi en direct, des sessions pilotées par l'enseignant et de l'historique a rendu un serveur indispensable : on ne peut ni noter de façon fiable, ni empêcher la lecture de la réponse attendue, ni consolider des résultats, depuis le seul navigateur.

### Identité visuelle

Le logo Evalio est affiché dans la barre de navigation de chaque page, en tête de la page d'identification, et sert de favicon.

| Fichier | Usage |
| --- | --- |
| `logo-evalio.png` | Verrouillage complet : page d'identification, et en tête de ce README |
| `logo-evalio-dark.png` | Idem, thème sombre |
| `logo-evalio-compact.png` | Barre de navigation |
| `logo-evalio-compact-dark.png` | Idem, thème sombre |
| `favicon.ico` | Favicon, 16 / 32 / 48 px |
| `apple-touch-icon.png` | Icône d'écran d'accueil iOS, 180 px |

*(tous dans `atelier/static/img/`, régénérés depuis `design/`)*

Les icônes sont produites depuis `design/Favicon.png`, le pictogramme seul fourni en 1254 px avec sa transparence. Le favicon reste transparent — l'onglet du navigateur le compose lui-même — tandis que l'icône iOS reçoit un fond blanc opaque : un PNG transparent y serait composé sur du noir, où le bleu marine de la toque disparaîtrait.

**Pourquoi un verrouillage compact.** La baseline « QUIZZES FOR A BRIGHTER YOU » mesure 35 px sur une source de 456 de haut. Affichée à 30 px dans la barre de navigation, elle tombe sous les 3 px et se réduit à une bavure. Le script détecte donc la baseline par analyse des bandes horizontales, la retire, et recompose pictogramme et mot-symbole côte à côte. Le verrouillage complet reste réservé aux grands formats.

**Deux fichiers plutôt qu'un filtre CSS.** Le bleu marine du mot-symbole serait illisible sur fond sombre, et un filtre d'inversion emporterait aussi le turquoise et le gris clair de la baseline. La variante sombre applique `L' = max(L, 1 − L)` à chaque pixel : aucun ne reste sombre, mais teinte et saturation sont conservées.

La bascule suit le réglage système **et** le choix manuel du visiteur, dans les deux sens : un thème clair imposé sur une machine en sombre affiche bien le logo clair.

La source haute définition vit dans `design/`, exclue du déploiement. Pour régénérer toutes les déclinaisons après avoir modifié le logo :

```bash
pip install Pillow          # dépendance du script uniquement, pas de l'application
python3 outils/logo.py
```

L'ensemble des visuels pèse 49 Ko.

### Le suivi direct

La grille place le nom, puis **les sorties de fenêtre en deuxième colonne** : c'est ce que l'enseignant surveille en priorité pendant l'épreuve. Viennent ensuite un jeton par exercice, les réussites, la pénalité, la note et l'état.

Le nom lui-même change de couleur : **orange à la première sortie, rouge à partir de la deuxième**. Les teintes sont choisies pour du texte, pas pour des marques — 4,9:1 et 5,7:1 sur la surface claire, 8,4:1 et 8,0:1 sur la sombre, au-dessus du seuil AA. Le compte figurant juste à côté, la couleur n'est jamais le seul canal.

### Le quota de l'API PythonAnywhere

Le déploiement envoie une trentaine de fichiers, un appel chacun. L'API limite le nombre d'appels par minute : deux déploiements rapprochés suffisent à la saturer, et elle répond alors `429` en indiquant le délai à respecter.

Les appels passent donc par un helper qui lit ce délai dans la réponse, attend, et réessaie jusqu'à cinq fois. Un déploiement pris dans le quota est plus lent, mais il aboutit.

### Pourquoi une interrogation périodique et pas de WebSocket

PythonAnywhere n'expose pas de WebSocket sur les comptes gratuits. Le suivi direct interroge donc `/admin/api/sessions/<id>/live` toutes les 5 secondes, et se met en pause quand l'onglet passe au second plan. La charge reste faible : une requête par enseignant connecté, pas par étudiant.

### Le budget de requêtes d'une classe

C'est l'élève, et non l'enseignant, qui fait le trafic. Chaque copie ouverte sonde le serveur en boucle, et l'hébergement gratuit ne donne **qu'un seul worker** — qui traite une requête à la fois. Le disque, lui, est monté par le réseau : une écriture SQLite y prend un verrou exclusif et coûte cent fois ce qu'elle coûte sur un disque local.

La page d'épreuve a donc **un seul sondage**, toutes les 30 secondes. Il porte à lui seul les trois besoins : dire à l'enseignant que la copie est vivante, rafraîchir le bandeau d'avancement, et annoncer la clôture de la session.

| | Avant | Après |
| --- | --- | --- |
| Sondages par élève | 2 (10 s et 15 s) | 1 (30 s) |
| Requêtes/min, 30 élèves | 320 | 72 |
| Écritures/min, 30 élèves | 180 | ~30 |

Trois économies, au-delà de la fusion des sondages :

- **`last_seen_at` n'est pas réécrit à chaque passage.** Le filtre est dans le `UPDATE` lui-même : quand l'activité date de moins de 45 secondes, aucune ligne ne correspond, SQLite ne salit aucune page et n'a rien à confirmer sur le disque. L'enseignant lit cette colonne à la minute près, elle n'a pas besoin de plus.
- **La vérification du catalogue quitte le chemin chaud.** `qcm.sync()` lit une empreinte de la base à chaque requête, pour qu'un import fait dans un processus soit vu par les autres. Les pages de l'enseignant la lisent toujours — un import doit s'y voir aussitôt, et elles sont rares. Le flot des sondages élève s'en tient à une vérification par demi-minute.
- **`/api/me` ne lit plus deux fois les mêmes tâches.**

Un tour de sondage tient maintenant en **cinq ordres SQL, dont aucune écriture** tant que l'activité est fraîche. `ChargeTest` fige ce budget : c'est un chiffre qui se dégrade sans bruit si personne ne le surveille.

### Le mode de journalisation, et le disque de l'hébergeur

Le schéma a longtemps ouvert sur `PRAGMA journal_mode = WAL`. C'est plus rapide, et c'était une erreur ici.

Le mode WAL exige de la **mémoire partagée** entre les processus qui ouvrent la base — un fichier `-shm` projeté en mémoire. SQLite le documente comme inutilisable sur un système de fichiers réseau. Or le diagnostic sur l'installation en service est sans appel :

```
Base        : /home/…/mysite/instance/atelier.sqlite
Disque      : nfs  ← monté par le réseau
Journal     : wal
```

`/home` est monté en `nfs`, et `init_db()` reposait ce mode **à chaque démarrage de processus**. La base n'était pas corrompue, mais elle tenait par chance : ce sont les copies, les notes et l'historique d'une classe entière qui étaient en jeu.

Le schéma demande donc `journal_mode = DELETE`. Le `PRAGMA` s'applique au **fichier**, pas à la connexion : le redémarrage qui suit un déploiement fait donc basculer une base déjà en service, sans rien lui faire perdre. La bascule échoue cependant **sans bruit** si un autre processus tient la base ouverte — SQLite rend alors le mode courant au lieu de lever une erreur. `init_db()` relit donc le mode obtenu et écrit un avertissement dans le journal de l'application s'il est resté `wal`.

`JournalTest` verrouille les trois points : le schéma ne demande jamais WAL, une base neuve n'y est pas, et une base laissée en WAL en ressort au démarrage suivant avec ses données intactes.

### Vérifier la base en production

```bash
python3 outils/diag_base.py
```

Où vit la base, sous quel mode de journalisation, sur quel type de disque, et ce que dit `quick_check`. L'outil n'ouvre la base **qu'en lecture** : il ne peut pas changer le mode qu'il mesure — ce que ferait, lui, un simple démarrage de l'application. À relancer après chaque déploiement qui touche au schéma.

### Développement local

```bash
pip install -r requirements.txt
export ATELIER_SECRET_KEY=dev ATELIER_ADMIN_USER=prof ATELIER_ADMIN_PASSWORD=secret
flask --app flask_app run --debug
python3 -m unittest test_atelier -v     # 192 tests
```

---------------------------------------------------
✅ Critères d'acceptation
---------------------------------------------------

Un motif ou une fonctionnalité est considéré terminé quand :

- [x] La sélection correcte reproduit exactement la cible, à toutes les tailles proposées.
- [x] Aucune sélection incorrecte ne reproduit la cible (vérifié pour chaque distracteur, à chaque taille).
- [x] Une sélection incorrecte est signalée ligne par ligne, sans faux positif.
- [x] La régénération aléatoire donne une cible différente sans casser la correction.
- [x] Pour un exercice de Linux, la sortie simulée est celle du vrai shell, au caractère près, pour chaque tirage et chaque option (`outils/verif_linux.py`).
- [x] Pour un exercice de réseau, chaque résultat est celui que donne le module `ipaddress`, pour chaque tirage (`ReseauTest`).
- [x] La réponse attendue ne transite jamais jusqu'au navigateur.
- [x] Une sortie de fenêtre compte pour une seule pénalité, quel que soit le nombre d'événements émis par le navigateur.
- [x] La note est bornée à [0, 20] et figée à la clôture de la session.
- [x] L'interface reste lisible en thème clair et sombre, du mobile au grand écran.

La suite `test_atelier.py` couvre ces points (192 tests).

---------------------------------------------------
🚧 Évolutions et backlog
---------------------------------------------------

Pistes classées par priorité décroissante. L'effort est indicatif (S = petit, M = moyen).

| Priorité | Évolution | Détail | Effort |
| --- | --- | --- | --- |
| Haute | Quitter SQLite | Le disque de l'hébergeur est monté par le réseau : les verrous d'écriture y coûtent cher, et le mode WAL y est inutilisable. MySQL demande un plan payant | M |
| Haute | Module « Les pointeurs » | Adresse, déréférencement, passage par adresse | M |
| Haute | Module « Les fonctions » | Paramètres, valeur de retour, portée des variables | M |
| Moyenne | Plus de prédictions | `predict_from` sur les autres exercices, cinq lignes chacune | S |
| Moyenne | Plus de bugs | Débordement d'indice, `scanf` sans `&`, comparaison de chaînes avec `==` | S |
| Moyenne | Un chapitre par langage | Fait pour Linux ; reste Python, Java… | M |
| Moyenne | Mode Parsons | Réordonner des lignes mélangées : impossible à « générer » | M |
| Moyenne | Trace des boucles imbriquées | Étendre l'exécution pas à pas aux motifs à deux boucles | M |
| Moyenne | Version imprimable | Fiches papier générées depuis les mêmes exercices | M |
| Moyenne | Version Python d'initiation | Boucles simples : `for`, `while`, accumulateur, compteur | M |
| Moyenne | Chapitre Réseau : suite | Routage et table de routage, IPv6, VLSM (découpage en tailles inégales) | M |
| Moyenne | Module « Réseau et processus » | Sous le chapitre Linux : `ps`, `kill`, `ss`, `curl`, les tubes nommés | M |
| Basse | Boucles imbriquées libres | Motifs personnalisés pour élèves avancés | M |
| Basse | Internationalisation | Textes séparés pour d'autres langues | M |

Chacun de ces modes s'ajoute dans `exercises.py` sans toucher au reste : le moteur est déjà séparé du contenu.

*Déjà livré depuis la fiche initiale :* modes « prédire la sortie » et « trouver le bug », identification des élèves, suivi de progression, sessions pilotées par l'enseignant, notation sur 20, historique et export CSV des scores, exercice d'entrée avec exécution pas à pas, comptes enseignants, mode examen, chapitre QCM avec import Excel, chapitre « Ligne de commande Linux », chapitre « Réseau » avec son module « Masques réseau », et chapitre « Docker » avec ses questions de cours.

---------------------------------------------------
⚠️ Contraintes, risques et limites connues
---------------------------------------------------

**Robustesse anti-triche.** Les menus limitent les réponses, donc un élève déterminé peut tester les combinaisons — quatre options par menu, une à deux menus par motif. Le nombre de tentatives est enregistré et affiché à l'enseignant, ce qui rend ce comportement visible. La valeur pédagogique vient de la prédiction et de l'oral : c'est à l'enseignant de la cadrer.

**Surveillance.** La détection de sortie s'appuie sur des événements du navigateur. Elle décourage la consultation d'un assistant dans un autre onglet ; elle ne protège ni d'un second écran, ni d'un téléphone. Si le navigateur refuse le plein écran, la surveillance se rabat sur le changement d'onglet et l'étudiant en est informé.

**Le moteur ne compile pas réellement le C, et n'exécute pas les commandes Linux.** Il simule chaque exercice par une fonction Python dédiée. Ajouter un exercice exige donc d'écrire sa fonction `rows` en même temps que son gabarit — et, pour un exercice de Linux, de vérifier que cette fonction dit bien ce que dit l'outil réel. C'est le rôle de `outils/verif_linux.py`, qui rejoue chaque exercice dans un vrai shell.

**Comparaison des sorties.** La pyramide et les motifs à espaces voient leurs espaces de fin supprimés avant comparaison : un écart portant uniquement sur ces espaces ne serait pas signalé.

**Échelle.** SQLite et l'interrogation périodique conviennent à une classe, à condition de savoir ce qui limite. Ce n'est pas le calcul : mesuré, le trafic de fond d'une classe de trente consomme moins de 1 % d'un worker. Ce sont le **worker unique** du compte gratuit, qui traite une requête à la fois, et les **écritures SQLite** sur un disque monté par le réseau, où chacune prend un verrou exclusif. D'où le sondage unique à 30 secondes et les écritures conditionnelles décrits plus haut. Au-delà, l'étape suivante est un plan payant — pour ses workers **et** son MySQL, jamais pour les workers seuls, qui ne feraient qu'ajouter des processus en concurrence sur le même fichier verrouillé.

--------------------------------------------------------------------
🧠 Troubleshooting :
---------------------------------------------------
Objectif : Visualiser ses logs et découvrir ses erreurs
---------------------------------------------------
Lors de vos développements, vous serez peut-être confronté à des erreurs systèmes car vous avez faits des erreurs de syntaxes dans votre code, faits de mauvaises déclarations de fonctions, appelez des modules inexistants, mal renseigner vos secrets, etc…  
Les causes d'erreurs sont quasi illimitées. **Vous devez donc vous tourner vers les logs de votre système pour comprendre d'où vient le problème** :  

Vos log sont accéssible via les URL suivantes :  
* Access log : {site}.pythonanywhere.com.access.log
* Error log : {site}.pythonanywhere.com.error.log
* Server log: {site}.pythonanywhere.com.server.log
