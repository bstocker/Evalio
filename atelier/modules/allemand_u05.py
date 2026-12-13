"""Module « Unité 5 » du chapitre Allemand : Karneval.

Des exercices de révision sur la cinquième unité d'allemand de 3e (LV2) :
mögen, lieben, finden et möchte, les verbes réfléchis (sich verkleiden,
sich interessieren), les métiers au masculin et au féminin, denn, le genre
des noms et les vêtements, brauchen et l'accusatif, les couleurs, gefallen,
l'adjectif attribut et l'adjectif épithète (après der et après ein), le
carnaval de Cologne, les achats et les nombres, weil, l'impératif, le
superlatif, et sein / ihr.

Les phrases sont écrites pour l'exercice, dans l'esprit du cours : on en
tire des exercices, pas des extraits. Les deux formes d'exercice (phrases
à trous, questions) et leurs indices sont décrites dans `allemand_commun`.
"""

from functools import partial

from ..engine import Module
from . import allemand_commun as commun

INTITULE = commun.intitule(5)

trous = partial(commun.trous, INTITULE)
question = partial(commun.question, INTITULE)


# --------------------------------------------------------------------------
# Séance 1 : se déguiser, les goûts, les métiers
# --------------------------------------------------------------------------

REGLE_GOUTS = (
    "lieben (adorer) et finden (trouver) sont réguliers ; finden prend un "
    "e intercalaire après le d : du findest, er findet, ihr findet.",
    "mögen (aimer bien) est un verbe de modalité : ich mag, du magst, er "
    "mag, wir mögen, ihr mögt, sie / Sie mögen. Pour dire ce qu'on "
    "voudrait : ich möchte, du möchtest, er möchte, wir möchten, ihr "
    "möchtet, sie / Sie möchten.",
)

GOUTS = trous(
    "all_u05_gouts", "Aimer, trouver, vouloir",
    "Anna, Ben et une vendeuse parlent de ce qu'ils aiment. Complète avec "
    "le verbe conjugué.",
    1,
    REGLE_GOUTS,
    """Anna:  Was @v1@ du lieber, Geschichte oder Kunst?
Ben:   Ich @v2@ Kunst. Geschichte @v3@ ich langweilig.
Anna:  Peter und Lara, wie @v4@ ihr Kunst?
Die Verkäuferin: Guten Tag! Was @v5@ Sie?""",
    (
        ("v1", "1", "qu'est-ce que tu aimes mieux ? (mögen)",
         "magst",
         (("mögst", "au singulier, le radical de « mögen » perd son "
                    "tréma et change de voyelle"),
          ("mag", "« mag » va avec « ich » ou « er » ; avec « du », il "
                  "faut la terminaison -st"),
          ("möchtest", "« möchtest » : tu voudrais ; Anna demande ce que "
                       "Ben aime"))),
        ("v2", "2", "j'aime bien (mögen)",
         "mag",
         (("mage", "mögen est un verbe de modalité : avec « ich », il "
                   "ne prend pas de terminaison"),
          ("möge", "au singulier, le radical de « mögen » change de "
                   "voyelle"),
          ("liebe", "« ich liebe » : j'adore ; la cible dit « aimer "
                    "bien »"))),
        ("v3", "3", "je trouve (finden)",
         "finde",
         (("findet", "« findet » va avec er, sie, es ou ihr"),
          ("findest", "« findest » va avec « du »"),
          ("finden", "« finden » est l'infinitif, ou la forme de wir, "
                     "sie, Sie"))),
        ("v4", "4", "comment trouvez-vous (ihr) ?",
         "findet",
         (("findt", "après le d, finden prend un e intercalaire pour "
                    "la prononciation"),
          ("finden", "c'est la forme de wir, sie, Sie ; Anna tutoie "
                     "deux personnes"),
          ("findest", "« findest » va avec « du », une seule "
                      "personne"))),
        ("v5", "5", "que désirez-vous ? (vouvoiement)",
         "möchten",
         (("möchtet", "« möchtet » va avec « ihr » ; la vendeuse "
                      "vouvoie son client"),
          ("möchte", "« möchte » va avec « ich » ou « er »"),
          ("mögen", "« mögen » dit ce qu'on aime en général ; au "
                    "magasin, on dit ce qu'on voudrait"))),
    ),
)

REGLE_METIERS = (
    "Pour passer d'un métier au masculin au métier au féminin, on ajoute "
    "souvent la terminaison -in : der Kaiser → die Kaiserin, der Bäcker → "
    "die Bäckerin.",
    "Dans un mot en -mann, on remplace « Mann » par « Frau » : der "
    "Feuerwehrmann → die Feuerwehrfrau.",
)

METIERS = trous(
    "all_u05_metiers", "Les métiers au féminin",
    "Ces filles disent en quoi elles se déguisent. Choisis le nom au "
    "féminin.",
    1,
    REGLE_METIERS,
    """1. Lena verkleidet sich als @m1@.
2. Mia verkleidet sich als @m2@.
3. Sara verkleidet sich als @m3@.
4. Julia verkleidet sich als @m4@.
5. Lena ist meine beste @m5@.""",
    (
        ("m1", "1", "impératrice",
         "Kaiserin",
         (("Kaiser", "« der Kaiser » est l'empereur ; Lena est une "
                     "fille"),
          ("Kaiserfrau", "« Frau » remplace « Mann » dans les mots en "
                         "-mann ; ici, une simple terminaison suffit"),
          ("Hexe", "« die Hexe » : la sorcière"))),
        ("m2", "2", "policière",
         "Polizistin",
         (("Polizist", "« der Polizist » est le policier ; Mia est une "
                       "fille"),
          ("Polizei", "« die Polizei » : la police, pas la personne"),
          ("Polizistfrau", "le féminin se forme ici par une "
                           "terminaison, sans « Frau »"))),
        ("m3", "3", "pompière",
         "Feuerwehrfrau",
         (("Feuerwehrmann", "« der Feuerwehrmann » est un homme ; Sara "
                            "est une fille"),
          ("Feuerwehrmannin", "dans un mot en -mann, on n'ajoute pas "
                              "-in : on change de mot"),
          ("Feuerwehrleute", "« die Feuerwehrleute » : les pompiers, au "
                             "pluriel"))),
        ("m4", "4", "boulangère",
         "Bäckerin",
         (("Bäcker", "« der Bäcker » est le boulanger ; Julia est une "
                     "fille"),
          ("Bäckerei", "« die Bäckerei » : la boulangerie, le magasin"),
          ("Bäckerfrau", "le féminin se forme ici par une terminaison, "
                         "sans « Frau »"))),
        ("m5", "5", "ma meilleure amie",
         "Freundin",
         (("Freund", "« der Freund » : l'ami, un garçon"),
          ("Freunde", "« die Freunde » : les amis, au pluriel"),
          ("Freundfrau", "le féminin se forme ici par une terminaison, "
                         "sans « Frau »"))),
    ),
)

REGLE_REFLECHIS = (
    "Un verbe réfléchi (pronominal) s'emploie avec un pronom qui renvoie "
    "au sujet : ich verkleide mich, du verkleidest dich, er / sie / es "
    "verkleidet sich.",
    "sich interessieren für (+ accusatif) : s'intéresser à. Wofür "
    "interessierst du dich? — Ich interessiere mich für Musik.",
)

REFLECHIS = trous(
    "all_u05_reflechis", "Se déguiser, s'intéresser",
    "Les amis préparent le carnaval. Complète avec le pronom réfléchi.",
    2,
    REGLE_REFLECHIS,
    """1. Ich verkleide @r1@ als Pirat.
2. Und du, als was verkleidest du @r2@?
3. Meine Schwester verkleidet @r3@ als Hexe.
4. Wofür interessierst du @r4@?
5. Ich interessiere @r5@ für Geschichte.""",
    (
        ("r1", "1", "je me déguise",
         "mich",
         (("dich", "« dich » renvoie à « du » ; le sujet est « ich »"),
          ("sich", "« sich » renvoie à er, sie, es ; le sujet est "
                   "« ich »"),
          ("mir", "« mir » est un datif ; sich verkleiden demande "
                  "l'accusatif"))),
        ("r2", "2", "tu te déguises",
         "dich",
         (("mich", "« mich » renvoie à « ich » ; le sujet est « du »"),
          ("sich", "« sich » renvoie à er, sie, es ; le sujet est "
                   "« du »"),
          ("du", "« du » est le pronom sujet ; il faut le pronom "
                 "réfléchi"))),
        ("r3", "3", "elle se déguise",
         "sich",
         (("ihr", "« ihr » n'est pas le pronom réfléchi de « sie »"),
          ("sie", "« sie » est le pronom sujet ou complément ; il faut "
                  "le pronom réfléchi"),
          ("mich", "« mich » renvoie à « ich » ; le sujet est « meine "
                   "Schwester »"))),
        ("r4", "4", "à quoi t'intéresses-tu ?",
         "dich",
         (("dir", "« dir » est un datif ; sich interessieren demande "
                  "l'accusatif"),
          ("sich", "« sich » renvoie à er, sie, es ; le sujet est "
                   "« du »"),
          ("mich", "« mich » renvoie à « ich »"))),
        ("r5", "5", "je m'intéresse à l'histoire",
         "mich",
         (("sich", "« sich » renvoie à er, sie, es ; le sujet est "
                   "« ich »"),
          ("mir", "« mir » est un datif ; sich interessieren demande "
                  "l'accusatif"),
          ("dich", "« dich » renvoie à « du »"))),
    ),
)

Q_MAG = question(
    "all_u05_q_mag", "Il aime bien…",
    "Comment dit-on « Il aime bien le chocolat » ?",
    "Er mag Schokolade.",
    "mögen est un verbe de modalité : à la 1re et à la 3e personne du "
    "singulier, il n'a pas de terminaison (ich mag, er mag).",
    (("Er magt Schokolade.", "mögen est un verbe de modalité : à la 3e "
                             "personne du singulier, pas de -t."),
     ("Er mögt Schokolade.", "« mögt » est la forme de « ihr » ; au "
                             "singulier, le radical change."),
     ("Er möchte Schokolade.", "« er möchte » : il voudrait. La phrase "
                               "dit ce qu'il aime en général.")),
    level=1, rappel=REGLE_GOUTS,
)

Q_ALS_WAS = question(
    "all_u05_q_als_was", "Als was…?",
    "Que veut dire « Als was verkleidest du dich? » ?",
    "En quoi te déguises-tu ?",
    "« sich verkleiden » : se déguiser ; « als » introduit le "
    "déguisement : Ich verkleide mich als Pirat (je me déguise en "
    "pirate).",
    (("Quand te déguises-tu ?", "« quand » se dirait « wann »."),
     ("Pourquoi te déguises-tu ?", "« pourquoi » se dirait « warum »."),
     ("Qu'est-ce que tu t'achètes ?", "« sich verkleiden » ne veut pas "
                                      "dire acheter : relis le verbe.")),
    level=1, rappel=REGLE_REFLECHIS,
)

REGLE_DENN = (
    "Pour justifier son choix : denn (car). Après « denn », l'ordre des "
    "mots ne change pas, le verbe conjugué reste en 2e position : Ich "
    "möchte mich als Kaiser verkleiden, denn ich liebe Geschichte.",
)

Q_DENN = question(
    "all_u05_q_denn", "Justifier avec denn",
    "Quelle phrase est correcte ?",
    "Ich verkleide mich als Zauberer, denn ich mag Magie.",
    "« denn » (car) ne compte pas dans la phrase qui suit : on y retrouve "
    "l'ordre normal, sujet puis verbe conjugué.",
    (("Ich verkleide mich als Zauberer, denn ich Magie mag.",
      "Après « denn », le verbe conjugué ne part pas à la fin."),
     ("Ich verkleide mich als Zauberer, denn mag ich Magie.",
      "« denn » n'occupe pas la 1re position : le sujet vient d'abord, "
      "puis le verbe."),
     ("Ich verkleide mich als Zauberer, denn ich mögen Magie.",
      "L'ordre des mots est bon, mais le verbe n'est pas conjugué à la "
      "personne de « ich ».")),
    level=2, rappel=REGLE_DENN,
)


# --------------------------------------------------------------------------
# Séance 2 : le genre des noms, les vêtements, brauchen et l'accusatif
# --------------------------------------------------------------------------

REGLE_GENRE = (
    "Trois genres : masculin (der), neutre (das), féminin (die). Les noms "
    "de personnes suivent le sexe de la personne, sauf trois neutres : "
    "das Kind, das Baby, das Mädchen.",
    "Tous les noms en -chen sont neutres : das Mädchen, das Mäppchen (la "
    "trousse).",
)

GENRES = trous(
    "all_u05_genres", "Der, das ou die ?",
    "Choisis l'article défini qui convient.",
    1,
    REGLE_GENRE,
    """1. @g1@ Kind verkleidet sich als Feuerwehrmann.
2. @g2@ Junge mag Abenteuer.
3. @g3@ Mädchen mag schöne Kleider.
4. @g4@ Frau ist eine Hexe.
5. @g5@ Mäppchen ist in der Schultasche.""",
    (
        ("g1", "1", "l'enfant",
         "Das",
         (("Der", "« l'enfant » peut être masculin en français ; en "
                  "allemand, c'est une des trois exceptions"),
          ("Die", "« Kind » n'est pas féminin"),
          ("Den", "« den » est un accusatif ; l'enfant est sujet"))),
        ("g2", "2", "le garçon",
         "Der",
         (("Das", "un garçon : le nom suit le sexe de la personne"),
          ("Die", "un garçon : le nom suit le sexe de la personne"),
          ("Den", "« den » est un accusatif ; le garçon est sujet"))),
        ("g3", "3", "la fille",
         "Das",
         (("Die", "la fille est féminine en français, mais regarde la "
                  "terminaison du nom allemand"),
          ("Der", "« Mädchen » n'est pas masculin"),
          ("Den", "« den » est un accusatif masculin"))),
        ("g4", "4", "la femme",
         "Die",
         (("Das", "une femme : le nom suit le sexe de la personne"),
          ("Der", "une femme : le nom suit le sexe de la personne"),
          ("Den", "« den » est un accusatif masculin"))),
        ("g5", "5", "la trousse",
         "Das",
         (("Die", "« la trousse » est féminin en français ; regarde la "
                  "terminaison du nom allemand"),
          ("Der", "regarde la terminaison du nom allemand"),
          ("Den", "« den » est un accusatif masculin"))),
    ),
)

REGLE_VETEMENTS = (
    "Masculin : der Rock (la jupe), der Mantel, der Hut (le chapeau), der "
    "Helm (le casque), der Gürtel (la ceinture), der Besen (le balai).",
    "Féminin : die Hose (le pantalon), die Jacke (la veste), die Bluse, "
    "die Schürze (le tablier), die Krone (la couronne), die Mütze (le "
    "bonnet). Neutre : das Kleid (la robe), das Hemd (la chemise). "
    "Pluriel : die Schuhe, die Stiefel (les bottes), die Strümpfe.",
)

VETEMENTS = trous(
    "all_u05_vetements", "Vêtements et accessoires",
    "Lena parle de ses déguisements et de ses vêtements. Choisis le mot "
    "qui convient.",
    1,
    REGLE_VETEMENTS,
    """1. Als Hexe trägt sie ein schwarzes Kleid, einen Hut und @w1@.
2. Als Bäckerin trägt sie eine weiße @w2@ und einen @w3@.
3. Als Kaiserin trägt sie eine goldene @w4@.
4. Im Winter trägt sie @w5@.""",
    (
        ("w1", "1", "des bottes",
         "Stiefel",
         (("Strümpfe", "« die Strümpfe » : les chaussettes"),
          ("Schuhe", "« die Schuhe » : les chaussures, en général"),
          ("Socken", "« die Socken » : les chaussettes"))),
        ("w2", "2", "un tablier blanc",
         "Schürze",
         (("Bluse", "« die Bluse » : le chemisier"),
          ("Jacke", "« die Jacke » : la veste"),
          ("Hose", "« die Hose » : le pantalon"))),
        ("w3", "3", "une jupe",
         "Rock",
         (("Mantel", "« der Mantel » : le manteau"),
          ("Hut", "« der Hut » : le chapeau"),
          ("Gürtel", "« der Gürtel » : la ceinture"))),
        ("w4", "4", "une couronne dorée",
         "Krone",
         (("Mütze", "« die Mütze » : le bonnet"),
          ("Schirmmütze", "« die Schirmmütze » : la casquette à "
                          "visière"),
          ("Peitsche", "« die Peitsche » : le fouet, l'accessoire "
                       "d'Indiana Jones"))),
        ("w5", "5", "un manteau",
         "einen Mantel",
         (("einen Rock", "« der Rock » : la jupe"),
          ("ein Hemd", "« das Hemd » : la chemise"),
          ("einen Helm", "« der Helm » : le casque"))),
    ),
)

REGLE_ACCUSATIF = (
    "Après « brauchen » (avoir besoin de), ce qu'il faut est complément "
    "d'objet : il est à l'**accusatif**.",
    "Seul le masculin change : der → den, ein → einen. Le neutre (das, "
    "ein), le féminin (die, eine) et le pluriel (die, sans article "
    "indéfini) restent comme au nominatif.",
)

BRAUCHEN = trous(
    "all_u05_brauchen", "Ce qu'il me faut",
    "Karl se déguise en aventurier. Choisis l'article indéfini qui "
    "convient (Ø : pas d'article).",
    2,
    REGLE_ACCUSATIF,
    """Karl braucht @b1@ Hut, @b2@ T-Shirt, @b3@ Jacke und @b4@ Stiefel.
Als Requisit braucht er auch @b5@ Kompass.""",
    (
        ("b1", "chapeau", "der Hut, à l'accusatif",
         "einen",
         (("ein", "« der Hut » est masculin, et il est ici complément "
                  "d'objet"),
          ("eine", "« Hut » n'est pas féminin"),
          ("Ø", "au singulier, il faut un article"))),
        ("b2", "tee-shirt", "das T-Shirt, à l'accusatif",
         "ein",
         (("einen", "« -en » ne marque que le masculin ; « T-Shirt » est "
                    "neutre"),
          ("eine", "« T-Shirt » n'est pas féminin"),
          ("Ø", "au singulier, il faut un article"))),
        ("b3", "veste", "die Jacke, à l'accusatif",
         "eine",
         (("einen", "« -en » ne marque que le masculin ; « Jacke » est "
                    "féminin"),
          ("ein", "« Jacke » est féminin : l'article a une marque"),
          ("Ø", "au singulier, il faut un article"))),
        ("b4", "bottes", "die Stiefel (pluriel), à l'accusatif",
         "Ø",
         (("einen", "« Stiefel » est ici au pluriel : des bottes"),
          ("ein", "« ein » veut dire « un » : on ne compte pas les "
                  "bottes une par une"),
          ("eine", "« eine » veut dire « une » ; ici, des bottes, au "
                   "pluriel"))),
        ("b5", "boussole", "der Kompass, à l'accusatif",
         "einen",
         (("ein", "« der Kompass » est masculin, et il est ici "
                  "complément d'objet"),
          ("eine", "« Kompass » n'est pas féminin"),
          ("Ø", "au singulier, il faut un article"))),
    ),
)

Q_MAEDCHEN = question(
    "all_u05_q_maedchen", "Das Mädchen",
    "Pourquoi dit-on « das Mädchen » et non « die Mädchen » pour une "
    "seule fille ?",
    "Parce que tous les noms en -chen sont neutres.",
    "Le suffixe -chen forme des diminutifs, toujours neutres : das "
    "Mädchen, das Mäppchen, das Brüderchen.",
    (("Parce que c'est une erreur fréquente de l'allemand parlé.",
      "Ce n'est pas une erreur : c'est une règle. Regarde la fin du mot."),
     ("Parce que tous les noms de personnes sont neutres.",
      "Non : les noms de personnes suivent en général le sexe de la "
      "personne (der Junge, die Frau)."),
     ("Parce que « Mädchen » est un pluriel.",
      "« die Mädchen » existe bien au pluriel ; mais pour une seule "
      "fille, l'article est neutre. Pourquoi ?")),
    level=1, rappel=REGLE_GENRE,
)

Q_ACCUSATIF = question(
    "all_u05_q_accusatif", "Il me faut un manteau",
    "Comment dit-on « Il me faut un manteau » ?",
    "Ich brauche einen Mantel.",
    "« brauchen » est suivi de l'accusatif ; « der Mantel » est masculin, "
    "donc ein → einen.",
    (("Ich brauche ein Mantel.", "« der Mantel » est masculin, et il est "
                                 "complément d'objet : l'article "
                                 "change."),
     ("Ich brauche eine Mantel.", "« Mantel » n'est pas féminin."),
     ("Ich brauche der Mantel.", "« der » est un nominatif, et la phrase "
                                 "dit « un » manteau.")),
    level=2, rappel=REGLE_ACCUSATIF,
)


# --------------------------------------------------------------------------
# Séance 3 : les couleurs, gefallen, l'adjectif épithète après der
# --------------------------------------------------------------------------

REGLE_GEFALLEN = (
    "Ce qui plaît est le **sujet** de gefallen, la personne est au datif : "
    "Der Mantel gefällt mir (le manteau me plaît) — Die Schuhe gefallen "
    "mir (les chaussures me plaisent).",
    "gefallen est un verbe fort en a : du gefällst, er / sie / es gefällt.",
)

GEFALLEN = trous(
    "all_u05_gefallen", "Ça me plaît",
    "Jan, Lara et Stefan regardent un catalogue. Complète.",
    2,
    REGLE_GEFALLEN,
    """Lara:   Das grüne Kleid @f1@ mir sehr!
Jan:    Die grünen Schuhe @f2@ mir nicht.
Jan:    Der rote Mantel @f3@ Stefan: Stefan @f4@ den roten Mantel.
Lara:   Du bist so elegant, Jan, du @f5@ mir!""",
    (
        ("f1", "1", "la robe me plaît",
         "gefällt",
         (("gefallt", "gefallen est un verbe fort en a : à la 3e "
                      "personne, il prend un tréma"),
          ("gefallen", "« das Kleid » est au singulier"),
          ("mag", "avec « mag », la phrase serait « ich mag das Kleid » : "
                  "ici, le sujet est la robe"))),
        ("f2", "2", "les chaussures ne me plaisent pas",
         "gefallen",
         (("gefällt", "le sujet, « die Schuhe », est au pluriel"),
          ("gefällst", "« gefällst » va avec « du »"),
          ("finde", "« finden » demande un adjectif (schön, "
                    "hässlich…)"))),
        ("f3", "3", "le manteau plaît à Stefan",
         "gefällt",
         (("gefallen", "« der Mantel » est au singulier"),
          ("liebt", "« lieben » : adorer ; le sujet serait alors "
                    "Stefan"),
          ("trägt", "« tragen » : porter"))),
        ("f4", "4", "Stefan aime bien le manteau",
         "mag",
         (("gefällt", "ici, le sujet est Stefan et le manteau est à "
                      "l'accusatif"),
          ("magst", "« magst » va avec « du »"),
          ("möchtet", "« möchtet » va avec « ihr »"))),
        ("f5", "5", "tu me plais",
         "gefällst",
         (("gefallst", "gefallen est un verbe fort en a : avec « du », "
                       "il prend un tréma"),
          ("gefällt", "« gefällt » va avec er, sie, es"),
          ("gefallen", "le sujet est « du »"))),
    ),
)

REGLE_EPITHETE = (
    "L'adjectif **attribut** (après sein) ne change pas : Der Mantel ist "
    "rot. L'adjectif **épithète**, placé avant le nom, s'accorde.",
    "Après der, das, die (ou dieser…) : der rote Mantel, das rote Kleid, "
    "die rote Hose, die roten Schuhe. À l'accusatif, seul le masculin "
    "change : den roten Mantel.",
)

EPITHETE_DER = trous(
    "all_u05_epithete_der", "J'aime le manteau rouge",
    "Tu dis ce que tu aimes dans le catalogue. Choisis le groupe qui "
    "convient.",
    3,
    REGLE_EPITHETE,
    """1. Ich mag @e1@ Mantel.
2. Ich finde @e2@ Kleid schön.
3. Ich liebe @e3@ Hose.
4. Ich mag @e4@ Schuhe nicht.
5. @e5@ Rock gefällt mir.""",
    (
        ("e1", "1", "le manteau gris (der Mantel, COD)",
         "den grauen",
         (("der graue", "« Mantel » est ici complément d'objet : au "
                        "masculin, l'article et l'adjectif changent"),
          ("den graue", "l'article est bien à l'accusatif, mais "
                        "l'adjectif aussi doit changer"),
          ("das graue", "« Mantel » n'est pas neutre"))),
        ("e2", "2", "la robe verte (das Kleid, COD)",
         "das grüne",
         (("das grünen", "au neutre, l'adjectif garde la même forme au "
                         "nominatif et à l'accusatif"),
          ("den grünen", "« den » marque le masculin ; « Kleid » est "
                         "neutre"),
          ("die grüne", "« Kleid » n'est pas féminin"))),
        ("e3", "3", "le pantalon noir (die Hose, COD)",
         "die schwarze",
         (("die schwarzen", "« -en » marque ici le pluriel ; « Hose » "
                            "est au singulier"),
          ("den schwarzen", "« den » marque le masculin ; « Hose » est "
                            "féminin"),
          ("das schwarze", "« Hose » n'est pas neutre"))),
        ("e4", "4", "les chaussures blanches (pluriel, COD)",
         "die weißen",
         (("die weiße", "au pluriel, l'adjectif après « die » prend "
                        "une autre terminaison"),
          ("den weißen", "« den » marque le masculin singulier"),
          ("das weiße", "« Schuhe » est un pluriel"))),
        ("e5", "5", "la jupe bleu foncé (der Rock, sujet)",
         "Der dunkelblaue",
         (("Den dunkelblauen", "« Rock » est ici le sujet de "
                               "« gefällt » : il est au nominatif"),
          ("Die dunkelblaue", "« der Rock » est masculin, même si « la "
                              "jupe » est féminin en français"),
          ("Der dunkelblauen", "au nominatif, après « der », l'adjectif "
                               "a une autre terminaison"))),
    ),
)

Q_ATTRIBUT = question(
    "all_u05_q_attribut", "L'adjectif attribut",
    "Quelle phrase est correcte ?",
    "Die Schuhe sind grün.",
    "Après « sein », l'adjectif est attribut : il ne s'accorde pas (Der "
    "Mantel ist rot, die Schuhe sind grün).",
    (("Die Schuhe sind grünen.", "Après « sein », l'adjectif attribut ne "
                                 "prend pas de terminaison."),
     ("Die Schuhe sind grüne.", "Après « sein », l'adjectif attribut ne "
                                "prend pas de terminaison."),
     ("Die Schuhe ist grün.", "L'adjectif est bon, mais « die Schuhe » "
                              "est un pluriel : le verbe doit "
                              "s'accorder.")),
    level=2, rappel=REGLE_EPITHETE,
)

Q_BRAUN = question(
    "all_u05_q_braun", "Les couleurs",
    "Comment dit-on « une veste marron » ?",
    "eine braune Jacke",
    "braun : marron, brun. Après « eine », au féminin, l'adjectif prend "
    "-e.",
    (("eine graue Jacke", "« grau » : gris."),
     ("eine blaue Jacke", "« blau » : bleu."),
     ("eine dunkle Jacke", "« dunkel » : foncé, sombre ; ce n'est pas "
                           "une couleur précise.")),
    level=1,
)

Q_ROSA = question(
    "all_u05_q_rosa", "Rosa, lila, orange",
    "Quelle phrase est correcte ?",
    "Ich mag das rosa Kleid.",
    "rosa, lila, orange et beige sont invariables : das rosa Kleid. On "
    "peut aussi dire « das rosafarbene Kleid », qui s'accorde comme un "
    "adjectif ordinaire.",
    (("Ich mag das rosae Kleid.", "rosa, lila, orange et beige ne "
                                  "prennent jamais de terminaison."),
     ("Ich mag das rosaen Kleid.", "rosa, lila, orange et beige ne "
                                   "prennent jamais de terminaison."),
     ("Ich mag das rosafarben Kleid.", "Avec « -farben », le mot devient "
                                       "un adjectif ordinaire : devant "
                                       "le nom, il s'accorde.")),
    level=3,
)

# --------------------------------------------------------------------------
# Séance 4 : décrire un costume, l'adjectif après ein, Köln
# --------------------------------------------------------------------------

REGLE_EIN = (
    "Après ein, kein, mein…, l'article n'a pas toujours de marque : "
    "c'est alors l'adjectif qui la porte.",
    "Nominatif : ein blauer Mantel, ein blaues Kleid, eine blaue Jacke, "
    "blaue Shorts. Accusatif : einen blauen Mantel, ein blaues Kleid, "
    "eine blaue Jacke, blaue Shorts.",
    "Pour décrire : einfarbig (uni), gestreift (rayé), kariert (à "
    "carreaux), mit … Motiven (avec des motifs …). tragen (porter) : du "
    "trägst, er trägt.",
)

EPITHETE_EIN = trous(
    "all_u05_epithete_ein", "Le costume du pirate",
    "Tu décris le pirate Anton. Choisis le groupe qui convient.",
    4,
    REGLE_EIN,
    """Der Pirat trägt @p1@ Hemd, @p2@ Gürtel und @p3@ Mütze.
Er trägt auch @p4@ Stiefel.
Das ist @p5@ Kostüm!""",
    (
        ("p1", "1", "une chemise rayée (das Hemd, COD)",
         "ein gestreiftes",
         (("ein gestreifte", "après « ein », l'article n'a pas de "
                             "marque : c'est l'adjectif qui montre le "
                             "neutre"),
          ("einen gestreiften", "« einen » marque le masculin ; « Hemd » "
                                "est neutre"),
          ("ein kariertes", "« kariert » : à carreaux"))),
        ("p2", "2", "une ceinture marron (der Gürtel, COD)",
         "einen braunen",
         (("ein brauner", "c'est la forme du nominatif ; le pirate porte "
                          "la ceinture : elle est complément d'objet"),
          ("einen braune", "l'article est bien à l'accusatif, mais "
                           "l'adjectif aussi doit changer"),
          ("eine braune", "« der Gürtel » est masculin"))),
        ("p3", "3", "un bonnet bleu (die Mütze, COD)",
         "eine blaue",
         (("einen blauen", "« einen » marque le masculin ; « Mütze » est "
                           "féminin"),
          ("ein blaues", "« Mütze » n'est pas neutre"),
          ("eine blauen", "au féminin singulier, l'adjectif après "
                          "« eine » a une autre terminaison"))),
        ("p4", "4", "des bottes noires (pluriel, COD)",
         "schwarze",
         (("schwarzen", "sans article, c'est l'adjectif qui porte la "
                        "marque du pluriel ; ce n'est pas celle-ci"),
          ("eine schwarze", "« eine » veut dire « une » ; ici, des "
                            "bottes"),
          ("einen schwarzen", "« einen » marque le masculin "
                              "singulier"))),
        ("p5", "5", "un costume original (das Kostüm, nominatif)",
         "ein originelles",
         (("ein originellen", "après « ein », au neutre, l'adjectif a "
                              "une autre terminaison"),
          ("einen originellen", "« einen » marque le masculin à "
                                "l'accusatif ; « Kostüm » est neutre"),
          ("ein originell", "l'adjectif est ici épithète (devant le "
                            "nom) : il s'accorde"))),
    ),
)

REGLE_KOELN = (
    "Le carnaval de Cologne commence le 11 novembre à 11 h 11 ; le maire "
    "l'ouvre et l'on s'embrasse. Le cri des fous (Jecken, Narren) est "
    "« Alaaf ».",
    "Le jeudi avant le mercredi des Cendres, c'est la Weiberfastnacht : "
    "les femmes coupent les cravates des hommes. Le point culminant est le "
    "lundi, Rosenmontag, avec le grand défilé. Tout finit le mercredi des "
    "Cendres (Aschermittwoch).",
)

KOELN = trous(
    "all_u05_koeln", "Le carnaval de Cologne",
    "Complète cette présentation du carnaval de Cologne.",
    2,
    REGLE_KOELN,
    """1. Der Karneval beginnt am elften im @k1@ um elf Uhr elf.
2. Wenn die Narren zufrieden sind, rufen sie „@k2@“.
3. An Weiberfastnacht schneiden die Frauen den Männern die @k3@ ab.
4. Der große Umzug ist am @k4@.
5. Am @k5@ endet die Karnevalssaison.""",
    (
        ("k1", "1", "le onzième mois",
         "elften",
         (("zweiten", "« der zweite » : le deuxième ; le carnaval ne "
                      "commence pas en février"),
          ("ersten", "« der erste » : le premier"),
          ("zwölften", "« der zwölfte » : le douzième"))),
        ("k2", "2", "le cri des fous de Cologne",
         "Alaaf",
         (("Helau", "« Helau » est le cri d'autres villes, comme "
                    "Düsseldorf ou Mainz"),
          ("Hallo", "« Hallo » : bonjour"),
          ("Prost", "« Prost » : à la vôtre"))),
        ("k3", "3", "la cravate",
         "Krawatte",
         (("Fliege", "« die Fliege » : le nœud papillon"),
          ("Mütze", "« die Mütze » : le bonnet"),
          ("Haare", "« die Haare » : les cheveux !"))),
        ("k4", "4", "le lundi des roses",
         "Rosenmontag",
         (("Aschermittwoch", "« der Aschermittwoch » : le mercredi des "
                             "Cendres, la fin du carnaval"),
          ("Karnevalssonntag", "le dimanche, c'est le défilé des enfants "
                               "et des quartiers"),
          ("Dienstag", "« der Dienstag » : le mardi"))),
        ("k5", "5", "le mercredi des Cendres",
         "Aschermittwoch",
         (("Rosenmontag", "« der Rosenmontag » : le lundi, le point "
                          "culminant de la fête"),
          ("Donnerstag", "« der Donnerstag » : le jeudi, la "
                         "Weiberfastnacht"),
          ("Sonntag", "« der Sonntag » : le dimanche"))),
    ),
)

Q_TRAEGT = question(
    "all_u05_q_traegt", "Il porte…",
    "Comment dit-on « Il porte une veste à carreaux » ?",
    "Er trägt eine karierte Jacke.",
    "tragen est un verbe fort en a : er trägt. « kariert » : à carreaux ; "
    "après « eine », au féminin, l'adjectif prend -e.",
    (("Er tragt eine karierte Jacke.", "tragen est un verbe fort en a : "
                                       "à la 3e personne, il prend un "
                                       "tréma."),
     ("Er trägt eine gestreifte Jacke.", "« gestreift » : rayé, à "
                                         "rayures."),
     ("Er trägt eine kariert Jacke.", "Devant le nom, l'adjectif est "
                                      "épithète : il s'accorde.")),
    level=2, rappel=REGLE_EIN,
)

Q_FLIEGE = question(
    "all_u05_q_fliege", "Die Fliege",
    "Le vampire porte « eine schwarze Fliege ». Qu'est-ce que c'est ?",
    "un nœud papillon noir",
    "« die Fliege » est aussi une mouche ; mais sur un costume, c'est le "
    "nœud papillon, cousin de « die Krawatte ».",
    (("une cravate noire", "« la cravate » se dit « die Krawatte » ; la "
                           "Fliege lui ressemble, mais en plus court."),
     ("une cape noire", "« la cape » se dit « der Umhang »."),
     ("un bonnet noir", "« le bonnet » se dit « die Mütze ».")),
    level=2,
)

Q_DREIGESTIRN = question(
    "all_u05_q_dreigestirn", "Le Dreigestirn",
    "Qui forme le « Dreigestirn » du carnaval de Cologne ?",
    "le prince, la jeune fille et le paysan",
    "Ces trois personnages symbolisent le carnaval pendant toute la "
    "saison : der Prinz, die Jungfrau und der Bauer. Ils sont joués par "
    "trois hommes.",
    (("le maire, le prince et la princesse", "Le maire ouvre le carnaval, "
                                             "mais il ne fait pas partie "
                                             "du Dreigestirn."),
     ("l'empereur, l'impératrice et le magicien", "Ce sont des idées de "
                                                  "déguisement, pas les "
                                                  "trois figures de "
                                                  "Cologne."),
     ("trois danseuses « Mariechen »", "Les Mariechen dansent avec les "
                                       "gardes ; le Dreigestirn, lui, "
                                       "compte un paysan.")),
    level=2, rappel=REGLE_KOELN,
)


# --------------------------------------------------------------------------
# Séance 6 : faire des achats, les nombres, weil
# --------------------------------------------------------------------------

REGLE_ACHATS = (
    "Was darf es sein? (vous désirez ?) — Ich suche… / Ich möchte… / Ich "
    "brauche… (+ accusatif). Ich brauche Größe 36 : il me faut la taille "
    "36. anprobieren : essayer.",
    "… passt mir nicht : … ne me va pas ; … passen mir nicht : … ne me "
    "vont pas. zu groß (trop grand), zu klein (trop petit), zu eng (trop "
    "étroit), zu breit (trop large).",
)

ACHATS = trous(
    "all_u05_achats", "Au magasin de vêtements",
    "Lara achète un pantalon. Complète le dialogue.",
    2,
    REGLE_ACHATS,
    """Die Verkäuferin: Guten Tag! Was @a1@ es sein?
Lara: Ich @a2@ eine schwarze Hose. Ich brauche @a3@ 36.
Lara: Kann ich die Hose @a4@?
Lara: Hm, die Hose @a5@ mir nicht. Sie ist zu eng.""",
    (
        ("a1", "1", "vous désirez ?",
         "darf",
         (("kann", "« Was kann es sein? » : qu'est-ce que ça peut être ?"),
          ("muss", "« müssen » : devoir, être obligé"),
          ("will", "« wollen » : vouloir ; la formule de la vendeuse "
                   "est plus polie"))),
        ("a2", "2", "je cherche",
         "suche",
         (("sucht", "« sucht » va avec er, sie, es ou ihr"),
          ("finde", "« finden » : trouver ; Lara n'a pas encore "
                    "trouvé"),
          ("kaufe", "« kaufen » : acheter ; elle n'a pas encore "
                    "choisi"))),
        ("a3", "3", "la taille 36",
         "Größe",
         (("Schuhgröße", "« die Schuhgröße » : la pointure, pour les "
                         "chaussures"),
          ("Preis", "« der Preis » : le prix"),
          ("Euro", "« der Euro » : on parle du prix, pas de la "
                   "taille"))),
        ("a4", "4", "essayer",
         "anprobieren",
         (("probiere an", "après « kann », le verbe est à l'infinitif, "
                          "en un seul mot"),
          ("anziehen", "« anziehen » : enfiler, mettre"),
          ("nehmen", "« nehmen » : prendre ; elle veut d'abord "
                     "voir"))),
        ("a5", "5", "ne me va pas",
         "passt",
         (("passen", "« die Hose » est au singulier"),
          ("gefällt", "« gefällt mir nicht » : ne me plaît pas ; Lara "
                      "parle de la taille"),
          ("trägt", "« tragen » : porter"))),
    ),
)

REGLE_NOMBRES = (
    "De 13 à 19 : l'unité, puis zehn (dreizehn) ; mais sechzehn et "
    "siebzehn perdent une lettre.",
    "Les dizaines prennent -zig (vierzig), sauf dreißig. Au-delà, l'unité "
    "vient d'abord, puis « und », puis la dizaine : fünfundzwanzig (25). "
    "Un prix : 4,90 € → vier Euro neunzig.",
)

NOMBRES = trous(
    "all_u05_nombres", "Les prix",
    "Tu lis les prix à voix haute. Choisis le nombre qui convient.",
    2,
    REGLE_NOMBRES,
    """1. Die Krapfen kosten vier Euro @n1@.
2. Der Rock kostet @n2@ Euro.
3. Das Kleid kostet @n3@ Euro.
4. Die Schuhe kosten @n4@ Euro.
5. Der Pullover kostet @n5@ Euro.""",
    (
        ("n1", "1", "4,90 €",
         "neunzig",
         (("neunzehn", "« neunzehn » : 19"),
          ("neun", "« neun » : 9"),
          ("neunundneunzig", "« neunundneunzig » : 99"))),
        ("n2", "2", "16 €",
         "sechzehn",
         (("sechszehn", "on n'écrit pas tout « sechs » devant « zehn »"),
          ("sechzig", "« sechzig » : 60"),
          ("zehnsechs", "de 13 à 19, l'unité vient d'abord"))),
        ("n3", "3", "30 €",
         "dreißig",
         (("dreizig", "30 est l'exception des dizaines : pas de -zig"),
          ("dreizehn", "« dreizehn » : 13"),
          ("drei", "« drei » : 3"))),
        ("n4", "4", "36 €",
         "sechsunddreißig",
         (("dreißigsechs", "l'unité vient d'abord, puis « und », puis la "
                           "dizaine"),
          ("dreiundsechzig", "« dreiundsechzig » : 63 ; l'ordre est "
                             "inversé"),
          ("sechsunddreizig", "l'ordre est bon, mais 30 s'écrit "
                              "autrement"))),
        ("n5", "5", "17 €",
         "siebzehn",
         (("siebenzehn", "on n'écrit pas tout « sieben » devant "
                         "« zehn »"),
          ("siebzig", "« siebzig » : 70"),
          ("siebenundzehn", "de 13 à 19, pas de « und »"))),
    ),
)

REGLE_WEIL = (
    "denn (car) : le verbe conjugué reste en 2e position. Ich kaufe die "
    "Schuhe nicht, denn sie sind zu klein.",
    "weil (parce que) introduit une subordonnée : le verbe conjugué va à "
    "la **fin**. Ich kaufe die Schuhe nicht, weil sie zu klein sind.",
)

WEIL = trous(
    "all_u05_weil", "Denn ou weil ?",
    "Tu expliques tes choix. Choisis ce qui convient.",
    3,
    REGLE_WEIL,
    """1. Ich kaufe die Hose nicht, @c1@ sie ist zu eng.
2. Ich nehme den Mantel nicht, @c2@ er mir nicht passt.
3. Er verkleidet sich als Kaiser, weil @c3@.
4. Sie verkleidet sich als Hexe, denn @c4@.""",
    (
        ("c1", "1", "car il est trop étroit",
         "denn",
         (("weil", "après ce mot, le verbe conjugué irait à la fin ; ici, "
                   "« ist » suit le sujet"),
          ("dass", "« dass » : que ; il ne donne pas de raison"),
          ("wenn", "« wenn » : quand, si"))),
        ("c2", "2", "parce qu'il ne me va pas",
         "weil",
         (("denn", "après ce mot, le verbe resterait en 2e position ; "
                   "ici, « passt » est à la fin"),
          ("aber", "« aber » : mais ; il ne donne pas de raison"),
          ("oder", "« oder » : ou"))),
        ("c3", "3", "parce qu'il s'intéresse à l'histoire",
         "er sich für Geschichte interessiert",
         (("er interessiert sich für Geschichte", "après « weil », le "
                                                  "verbe conjugué va à "
                                                  "la fin"),
          ("sich er für Geschichte interessiert", "le sujet vient "
                                                  "d'abord, juste après "
                                                  "« weil »"),
          ("er sich interessiert für Geschichte", "le verbe conjugué va "
                                                  "tout à la fin, après "
                                                  "« für Geschichte »"))),
        ("c4", "4", "car elle adore la magie",
         "sie liebt Magie",
         (("sie Magie liebt", "après « denn », le verbe conjugué reste "
                              "en 2e position"),
          ("liebt sie Magie", "« denn » ne compte pas : le sujet vient "
                              "d'abord, puis le verbe"),
          ("sie Magie lieben", "le verbe n'est pas conjugué à la "
                               "personne de « sie » (elle)"))),
    ),
)

Q_PASSEN = question(
    "all_u05_q_passen", "Ça ne me va pas",
    "Comment dit-on « Les chaussures ne me vont pas » ?",
    "Die Schuhe passen mir nicht.",
    "« passen » : aller, être à la bonne taille. La personne est au "
    "datif (mir), et le verbe s'accorde avec « die Schuhe », au pluriel.",
    (("Die Schuhe passt mir nicht.", "« die Schuhe » est un pluriel : le "
                                     "verbe doit s'accorder."),
     ("Die Schuhe gefallen mir nicht.", "« gefallen » : plaire. La "
                                        "phrase parle de taille, pas de "
                                        "goût."),
     ("Die Schuhe passen mich nicht.", "La personne à qui ça va est au "
                                       "datif, pas à l'accusatif.")),
    level=2, rappel=REGLE_ACHATS,
)

Q_NIMMST = question(
    "all_u05_q_nimmst", "Nehmen",
    "Complète : « ____ du die rote Jacke? » (nehmen)",
    "Nimmst",
    "nehmen change de radical à la 2e et à la 3e personne du singulier : "
    "du nimmst, er nimmt (le e devient i, et le h devient m).",
    (("Nehmst", "nehmen change de radical avec « du » : la voyelle "
                "change."),
     ("Nimst", "La voyelle est bonne, mais il manque une lettre : le h "
               "devient m."),
     ("Nimmt", "« nimmt » va avec er, sie, es.")),
    level=2,
)


# --------------------------------------------------------------------------
# Séance 7 : l'impératif, l'environnement
# --------------------------------------------------------------------------

REGLE_IMPERATIF = (
    "Impératif : à « du », le verbe sans terminaison (ou avec -e) et sans "
    "sujet : Lern(e)! Antworte! À « ihr » : Lernt! Au vouvoiement : Lernen "
    "Sie!",
    "Les verbes qui changent e en i ou ie au présent le font aussi à "
    "l'impératif de « du » : gib!, nimm!, lies!, sieh! Les verbes en -eln "
    "perdent leur e : schummle nicht! Et sein : sei still!",
)

IMPERATIF = trous(
    "all_u05_imperatif", "Fabriquer un chapeau",
    "Tu expliques à un ami comment fabriquer un chapeau. Complète à "
    "l'impératif.",
    3,
    REGLE_IMPERATIF,
    """1. @i1@ den Text genau! (lesen)
2. @i2@ eine alte Strumpfhose! (nehmen)
3. @i3@ deinem Freund auch so einen Hut! (geben)
4. @i4@ nicht! (schummeln)
5. @i5@ still, ich erkläre alles! (sein)""",
    (
        ("i1", "1", "lis le texte",
         "Lies",
         (("Les", "lesen change e en ie au présent (du liest) : à "
                  "l'impératif aussi"),
          ("Liest", "« liest » est le présent ; à l'impératif, pas de "
                    "-st ni de -t"),
          ("Lest", "c'est l'impératif de « ihr »"))),
        ("i2", "2", "prends un vieux collant",
         "Nimm",
         (("Nehm", "nehmen change de radical au singulier, comme au "
                   "présent (du nimmst)"),
          ("Nimmst", "« -st » est la terminaison du présent ; à "
                     "l'impératif, elle disparaît"),
          ("Nehmt", "c'est l'impératif de « ihr »"))),
        ("i3", "3", "donne aussi un chapeau à ton ami",
         "Gib",
         (("Geb", "geben change e en i au singulier, comme au présent "
                  "(du gibst)"),
          ("Gibst", "« -st » est la terminaison du présent ; à "
                    "l'impératif, elle disparaît"),
          ("Gebt", "c'est l'impératif de « ihr »"))),
        ("i4", "4", "ne triche pas",
         "Schummle",
         (("Schummele", "les verbes en -eln perdent le e de leur radical "
                        "au singulier"),
          ("Schummelst", "« -st » est la terminaison du présent"),
          ("Schummelt", "c'est l'impératif de « ihr »"))),
        ("i5", "5", "tais-toi",
         "Sei",
         (("Bist", "« bist » est le présent ; sein a un impératif "
                   "irrégulier"),
          ("Seid", "c'est l'impératif de « ihr »"),
          ("Sein", "« sein » est l'infinitif"))),
    ),
)

Q_SIE = question(
    "all_u05_q_sie", "L'impératif de politesse",
    "Tu es vendeur. Tu dis à une cliente, que tu vouvoies : « Essayez le "
    "pantalon ! » (anprobieren). Que dis-tu ?",
    "Probieren Sie die Hose an!",
    "Au vouvoiement, l'impératif garde la forme de l'infinitif, suivie de "
    "« Sie » ; la particule séparable va à la fin.",
    (("Probier die Hose an!", "C'est l'impératif de « du » : tu "
                              "tutoierais la cliente."),
     ("Probiert die Hose an!", "C'est l'impératif de « ihr » : tu "
                               "parlerais à plusieurs personnes que tu "
                               "tutoies."),
     ("Sie probieren die Hose an!", "Avec le sujet devant le verbe, c'est "
                                    "une phrase au présent : « vous "
                                    "essayez le pantalon ».")),
    level=3, rappel=REGLE_IMPERATIF,
)

Q_UMWELT = question(
    "all_u05_q_umwelt", "Pour l'environnement",
    "Que veut dire « Ich vergeude keine Rohstoffe » ?",
    "Je ne gaspille pas les matières premières.",
    "vergeuden : gaspiller ; der Rohstoff : la matière première. "
    "Recycler un vieux collant, c'est faire quelque chose pour "
    "l'environnement (die Umwelt).",
    (("Je recycle les matières premières.", "« recycler » se dit "
                                            "« recyceln »."),
     ("J'achète des matières premières.", "« acheter » se dit "
                                          "« kaufen »."),
     ("Je gaspille les matières premières.", "« keine » est une "
                                             "négation : la phrase dit "
                                             "le contraire.")),
    level=2,
)

# --------------------------------------------------------------------------
# Séances 8 et 9 : le concours, le superlatif, sein et ihr
# --------------------------------------------------------------------------

REGLE_SUPERLATIF = (
    "Superlatif épithète : adjectif + -ste / -sten : das schönste Kostüm, "
    "den schönsten Anzug, die schönsten Schuhe.",
    "Après t, d, s, ß, z : -este (das interessanteste, die kürzeste). "
    "Certains adjectifs courts prennent un tréma : groß → das größte, "
    "lang → das längste. gut → der / die Beste.",
)

SUPERLATIF = trous(
    "all_u05_superlatif", "Le plus beau costume",
    "Les candidats du concours disent pourquoi ils vont gagner. Choisis "
    "le superlatif qui convient.",
    3,
    REGLE_SUPERLATIF,
    """1. Ich habe das @s1@ Kostüm. (schön)
2. Du hast das @s2@ Kostüm. (interessant)
3. Er hat das @s3@ Kostüm. (teuer)
4. Sie trägt das @s4@ Kleid. (lang)
5. Ich bin die @s5@! (gut)""",
    (
        ("s1", "1", "le plus beau costume",
         "schönste",
         (("schöner", "« schöner » est un comparatif : plus beau "
                      "(que)"),
          ("schönsten", "après « das », au neutre, la terminaison est "
                        "plus courte"),
          ("meist schöne", "l'allemand ne forme pas le superlatif avec "
                           "un mot à part"))),
        ("s2", "2", "le costume le plus intéressant",
         "interessanteste",
         (("interessantste", "après un t, on ajoute un e pour la "
                             "prononciation"),
          ("interessanter", "« interessanter » est un comparatif"),
          ("interessanten", "il manque la marque du superlatif"))),
        ("s3", "3", "le costume le plus cher",
         "teuerste",
         (("billigste", "« billig » : bon marché ; c'est le "
                        "contraire"),
          ("teurer", "« teurer » est un comparatif : plus cher (que)"),
          ("teuer", "il manque la marque du superlatif"))),
        ("s4", "4", "la robe la plus longue",
         "längste",
         (("langste", "« lang » est un adjectif court : au superlatif, "
                      "il prend un tréma"),
          ("kürzeste", "« kurz » : court ; c'est le contraire"),
          ("länger", "« länger » est un comparatif"))),
        ("s5", "5", "je suis la meilleure",
         "Beste",
         (("Guteste", "« gut » a un superlatif irrégulier"),
          ("Besser", "« besser » est un comparatif : meilleur(e) "
                     "(que)"),
          ("Liebste", "« lieb » : gentil ; « die Liebste » : la plus "
                      "gentille, ou la bien-aimée"))),
    ),
)

REGLE_SEIN_IHR = (
    "Pour dire « son, sa, ses », on regarde le **propriétaire** : sein "
    "s'il est masculin ou neutre (der Prinz, das Kind), ihr s'il est "
    "féminin ou s'il y en a plusieurs.",
    "Puis on regarde l'**objet** : seine / ihre devant un nom féminin ou "
    "pluriel, sein / ihr devant un masculin ou un neutre.",
)

POSSESSIFS = trous(
    "all_u05_possessifs", "Son costume, sa veste",
    "Tu donnes ton avis sur les finalistes. Choisis le possessif qui "
    "convient.",
    3,
    REGLE_SEIN_IHR,
    """1. Ich finde den Prinzen elegant. @o1@ Jacke gefällt mir.
2. Ich mag die Tänzerin. @o2@ Kostüm ist rot.
3. Ich liebe den Superhelden, weil @o3@ Kostüm einfach ist.
4. Ich mag die Japanerin, weil @o4@ Kleid elegant ist.
5. Lena und Tim haben gewonnen. @o5@ Kostüme sind originell.""",
    (
        ("o1", "1", "sa veste (au prince)",
         "Seine",
         (("Ihre", "le propriétaire, le prince, est un homme"),
          ("Sein", "« die Jacke » est féminin : le possessif prend une "
                   "terminaison"),
          ("Ihr", "le propriétaire, le prince, est un homme"))),
        ("o2", "2", "son costume (à la danseuse)",
         "Ihr",
         (("Sein", "la propriétaire, la danseuse, est une femme"),
          ("Ihre", "« das Kostüm » est neutre : pas de terminaison"),
          ("Seine", "la propriétaire, la danseuse, est une femme"))),
        ("o3", "3", "son costume (au super-héros)",
         "sein",
         (("ihr", "le propriétaire, le super-héros, est un homme"),
          ("seine", "« das Kostüm » est neutre : pas de terminaison"),
          ("seinen", "« seinen » marque l'accusatif masculin ; ici, le "
                     "costume est sujet et neutre"))),
        ("o4", "4", "sa robe (à la Japonaise)",
         "ihr",
         (("sein", "la propriétaire, la Japonaise, est une femme"),
          ("ihre", "« das Kleid » est neutre : pas de terminaison"),
          ("seine", "la propriétaire est une femme, et « Kleid » est "
                    "neutre"))),
        ("o5", "5", "leurs costumes (à Lena et Tim)",
         "Ihre",
         (("Seine", "il y a deux propriétaires"),
          ("Ihr", "« Kostüme » est un pluriel : le possessif prend une "
                  "terminaison"),
          ("Sein", "il y a deux propriétaires, et plusieurs costumes"))),
    ),
)

Q_TEILNEHMEN = question(
    "all_u05_q_teilnehmen", "Participer",
    "Comment dit-on « Je participe à un concours » ?",
    "Ich nehme an einem Wettbewerb teil.",
    "teilnehmen (an + datif) a une particule séparable : le verbe "
    "conjugué en 2e position, « teil » à la fin.",
    (("Ich teilnehme an einem Wettbewerb.", "« teilnehmen » est à "
                                            "particule séparable : au "
                                            "présent, la particule ne "
                                            "reste pas collée."),
     ("Ich nehme teil an einem Wettbewerb.", "La particule est bien "
                                             "séparée, mais elle va "
                                             "tout à la fin."),
     ("Ich bewerbe einen Wettbewerb.", "« sich bewerben » : se porter "
                                       "candidat ; il est réfléchi, et "
                                       "ce n'est pas le verbe "
                                       "demandé.")),
    level=3,
)

Q_BEWIRBST = question(
    "all_u05_q_bewirbst", "Se porter candidat",
    "Complète : « Du ____ dich für den Wettbewerb. » (sich bewerben)",
    "bewirbst",
    "bewerben change e en i à la 2e et à la 3e personne du singulier : du "
    "bewirbst dich, er bewirbt sich.",
    (("bewerbst", "bewerben change de voyelle avec « du », comme "
                  "geben (du gibst)."),
     ("bewirbt", "« bewirbt » va avec er, sie, es."),
     ("bewerbt", "« bewerbt » va avec « ihr ».")),
    level=3,
)

Q_SUPERLATIF = question(
    "all_u05_q_groesste", "Le plus grand",
    "Comment dit-on « le tee-shirt le plus grand » ?",
    "das größte T-Shirt",
    "groß est un adjectif court qui prend un tréma au superlatif : das "
    "größte T-Shirt. Après ß, pas de e de liaison.",
    (("das großeste T-Shirt", "groß prend un tréma au superlatif, et "
                              "s'écrit sans e de liaison."),
     ("das größere T-Shirt", "« größer » est un comparatif : plus grand "
                             "(que)."),
     ("das meist große T-Shirt", "L'allemand ne forme pas le superlatif "
                                 "avec un mot à part.")),
    level=3, rappel=REGLE_SUPERLATIF,
)

Q_MEINUNG = question(
    "all_u05_q_meinung", "À mon avis",
    "Quelle phrase est correcte ?",
    "Meiner Meinung nach hat die Japanerin das schönste Kostüm.",
    "« Meiner Meinung nach » (à mon avis) occupe la 1re position : le "
    "verbe conjugué vient juste après, puis le sujet.",
    (("Meiner Meinung nach die Japanerin hat das schönste Kostüm.",
      "« Meiner Meinung nach » compte comme 1re position : que doit-il "
      "venir juste après ?"),
     ("Meiner Meinung nach hat die Japanerin das schönere Kostüm.",
      "L'ordre est bon, mais « schönere » est un comparatif."),
     ("Meine Meinung nach hat die Japanerin das schönste Kostüm.",
      "L'ordre est bon, mais l'expression se dit avec une autre "
      "terminaison du possessif.")),
    level=3,
)

Q_BILLIG = question(
    "all_u05_q_billig", "Cher ou pas cher",
    "Que veut dire « Er trägt das billigste Kostüm » ?",
    "Il porte le costume le moins cher.",
    "billig : bon marché, pas cher ; das billigste : le moins cher. Le "
    "contraire de billig est teuer (cher).",
    (("Il porte le costume le plus cher.", "« le plus cher » se dirait "
                                           "« das teuerste »."),
     ("Il porte le plus beau costume.", "« le plus beau » se dirait "
                                        "« das schönste »."),
     ("Il porte un costume bon marché.", "« -ste » est la marque du "
                                         "superlatif : relis la fin de "
                                         "l'adjectif.")),
    level=2,
)


PATTERNS = (
    GOUTS, METIERS, REFLECHIS, Q_MAG, Q_ALS_WAS, Q_DENN,
    GENRES, VETEMENTS, BRAUCHEN, Q_MAEDCHEN, Q_ACCUSATIF,
    GEFALLEN, EPITHETE_DER, Q_ATTRIBUT, Q_BRAUN, Q_ROSA,
    EPITHETE_EIN, KOELN, Q_TRAEGT, Q_FLIEGE, Q_DREIGESTIRN,
    ACHATS, NOMBRES, WEIL, Q_PASSEN, Q_NIMMST,
    IMPERATIF, Q_SIE, Q_UMWELT,
    SUPERLATIF, POSSESSIFS, Q_TEILNEHMEN, Q_BEWIRBST, Q_SUPERLATIF,
    Q_MEINUNG, Q_BILLIG,
)

MODULE = Module(
    key="allemand_u05",
    title="Unité 5 — Karneval",
    level=2,
    summary="Révisions de l'unité 5 : aimer, trouver et vouloir, se "
            "déguiser (verbes réfléchis), les métiers au féminin, le genre "
            "des noms, les vêtements, l'accusatif, gefallen, l'adjectif "
            "épithète, le carnaval de Cologne, les achats et les nombres, "
            "denn et weil, l'impératif, le superlatif, sein et ihr. "
            + INTITULE,
    keys=tuple(p.key for p in PATTERNS),
)
