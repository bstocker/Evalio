"""Tests de bout en bout : session, exercices, penalites, notation."""

import datetime
import hashlib
import io
import ipaddress
import itertools
import json
import os
import random
import re
import shutil
import sqlite3
import tempfile
import unittest
import urllib.parse

from markupsafe import escape

from flask.testing import FlaskClient

from atelier import (create_app as _create_app, db, load_env_file,
                     exercises as ex, generation, qcm, scoring, sections,
                     student)


class Client(FlaskClient):
    """Client de test qui parle avec les identifiants du catalogue.

    Le serveur ne montre a l'eleve que des identifiants d'option opaques
    (cf. `engine.public_id`). Les tests, eux, raisonnent sur le catalogue :
    `{"stars": "c"}`. Ce client traduit au vol ces identifiants vers ceux de
    la copie connectee ; une valeur qui n'en est pas un passe telle quelle.
    """

    def post(self, url, *args, **kwargs):
        match = re.fullmatch(r"/api/task/([^/]+)/check", url)
        body = kwargs.get("json")
        if (match and isinstance(body, dict)
                and isinstance(body.get("selection"), dict)
                and match.group(1) in ex.PATTERNS):
            key = match.group(1)
            with self.session_transaction() as sess:
                token = sess.get(student.TOKEN_KEY)
            secret = self.application.config["SECRET_KEY"]
            blanks = ex.PATTERNS[key].blanks
            selection = {}
            for blank_id, value in body["selection"].items():
                ids = {o.id for o in blanks.get(blank_id, ("", ()))[1]}
                selection[blank_id] = (
                    ex.public_id(secret, token, key, blank_id, value)
                    if value in ids else value)
            kwargs["json"] = dict(body, selection=selection)
        return super().post(url, *args, **kwargs)


def create_app(config=None):
    app = _create_app(config)
    app.test_client_class = Client
    return app


def tirages(pattern):
    """Tous les paramètres possibles d'un exercice, tirages croisés.

    Les exercices n'ont pas tous une seule dimension : certains en tirent
    plusieurs, d'autres en dérivent (une phrase, les valeurs d'un tableau).
    """
    specs = ex.specs(pattern)
    noms = [nom for nom, _lo, _hi in specs]
    for combinaison in itertools.product(*[range(lo, hi + 1)
                                           for _n, lo, hi in specs]):
        params = dict(zip(noms, combinaison))
        if pattern.derive:
            params.update(pattern.derive(params))
        yield params


def un_exercice(mode):
    """Premier exercice du catalogue dans ce mode.

    Les tests du mode examen doivent couvrir les quatre modes ; les nommer
    en dur les casserait au premier remaniement du catalogue.
    """
    for key in ex.ALL_KEYS:
        if ex.PATTERNS[key].mode == mode:
            return key
    raise AssertionError("aucun exercice en mode %s" % mode)


class AtelierTest(unittest.TestCase):

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.app = create_app({
            "TESTING": True,
            "DATABASE": self.path,
            "SECRET_KEY": "test",
            "ADMIN_USER": "prof",
            "ADMIN_PASSWORD": "secret",
        })
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    # -- utilitaires -------------------------------------------------------

    def make_session(self, patterns=("carre", "triangle_rect"), launch=True):
        resp = self.admin.post("/admin/sessions", data={
            "title": "TP test", "patterns": list(patterns)})
        session_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
        if launch:
            self.admin.post("/admin/sessions/%d/open" % session_id)
        page = self.admin.get("/admin/sessions/%d" % session_id)
        html = page.get_data(as_text=True)
        code = html.split('class="joincode mono">')[1].split("<")[0].strip()
        return session_id, code

    def join(self, code, first="Ada", last="Lovelace"):
        client = self.app.test_client()
        resp = client.post("/join", data={
            "first_name": first, "last_name": last, "code": code})
        return client, resp

    def solve(self, client, key):
        """Soumet la bonne reponse, quel que soit le mode de l'exercice."""
        task = client.get("/api/task/" + key).get_json()
        pattern = ex.PATTERNS[key]
        if pattern.mode == "predict":
            attendu = ex.target_rows(key, task["params"])
            body = {"answer": "\n".join(attendu)}
        else:
            body = {"selection": dict(pattern.ref)}
        return client.post("/api/task/%s/check" % key, json=body).get_json()

    # -- tests -------------------------------------------------------------

    def test_session_must_be_launched_by_admin(self):
        session_id, code = self.make_session(launch=False)
        _, resp = self.join(code)
        self.assertIn("error=", resp.headers["Location"])

        self.admin.post("/admin/sessions/%d/open" % session_id)
        _, resp = self.join(code)
        self.assertTrue(resp.headers["Location"].endswith("/exercice"))

    def test_the_composition_form_starts_with_nothing_checked(self):
        """L'enseignant coche son epreuve : rien n'est retenu d'avance."""
        page = self.admin.get("/admin/").get_data(as_text=True)
        cases = page.count('name="patterns"')
        self.assertGreater(cases, 0)
        # Aucune case cochee, ni parmi les exercices ni ailleurs.
        self.assertNotIn("checked", page)

    def test_a_session_without_any_exercise_is_refused(self):
        """Un formulaire tout decoche ne doit pas donner le catalogue entier."""
        resp = self.admin.post("/admin/sessions", data={"title": "Vide"})
        self.assertIn("error=", resp.headers["Location"])
        self.assertEqual(
            self.admin.get("/admin/api/sessions/1/live").status_code, 404)

    def test_admin_area_requires_login(self):
        anon = self.app.test_client()
        self.assertEqual(anon.get("/admin/").status_code, 302)
        self.assertEqual(anon.get("/admin/historique").status_code, 302)
        session_id, _ = self.make_session()
        self.assertEqual(
            anon.get("/admin/api/sessions/%d/live" % session_id).status_code, 401)

    def test_identification_required_for_api(self):
        anon = self.app.test_client()
        self.assertEqual(anon.get("/api/me").status_code, 401)

    def test_join_requires_name(self):
        _, code = self.make_session()
        client = self.app.test_client()
        resp = client.post("/join", data={"first_name": "", "last_name": "X",
                                          "code": code})
        self.assertIn("obligatoires", resp.headers["Location"])

    def test_reference_selection_is_accepted_for_every_pattern(self):
        _, code = self.make_session(patterns=ex.ALL_KEYS)
        client, _ = self.join(code)
        for key in ex.ALL_KEYS:
            with self.subTest(pattern=key):
                res = self.solve(client, key)
                self.assertTrue(res["ok"], key)
                self.assertTrue(res["first_time"])

    def test_wrong_selection_is_rejected_and_diffed(self):
        _, code = self.make_session(patterns=("triangle_rect",))
        client, _ = self.join(code)
        res = client.post("/api/task/triangle_rect/check",
                          json={"selection": {"stars": "c"}}).get_json()
        self.assertFalse(res["ok"])
        self.assertTrue(any(not d["ok"] for d in res["diff"]))

    def test_incomplete_selection_is_not_an_attempt(self):
        _, code = self.make_session(patterns=("triangle_droite",))
        client, _ = self.join(code)
        res = client.post("/api/task/triangle_droite/check",
                          json={"selection": {"spaces": "a"}}).get_json()
        self.assertFalse(res["complete"])
        self.assertEqual(client.get("/api/task/triangle_droite")
                         .get_json()["attempts"], 0)

    def test_api_never_leaks_the_expected_selection(self):
        _, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code)
        payload = client.get("/api/task/carre").get_json()
        self.assertNotIn("ref", payload)
        self.assertNotIn("correct", json.dumps(payload))

    def test_exit_penalties_escalate(self):
        _, code = self.make_session()
        client, _ = self.join(code)
        expected = [(1, 0.0, 0.0), (2, 2.0, 2.0), (3, 3.0, 5.0), (4, 3.0, 8.0)]
        for ordinal, penalty, total in expected:
            res = client.post("/api/incident", json={"kind": "blur"}).get_json()
            self.assertEqual(res["ordinal"], ordinal)
            self.assertEqual(res["penalty"], penalty)
            self.assertEqual(res["total_penalty"], total)

    def test_return_delay_is_recorded_once(self):
        _, code = self.make_session()
        client, _ = self.join(code)
        incident = client.post("/api/incident", json={"kind": "hidden"}).get_json()
        url = "/api/incident/%d/return" % incident["incident_id"]
        self.assertEqual(client.post(url, json={"ms": 1400}).status_code, 200)
        client.post(url, json={"ms": 99000})
        page = client.get("/termine").get_data(as_text=True)
        self.assertIn("1.4 s", page)

    def test_score_is_out_of_20_minus_penalties(self):
        _, code = self.make_session(patterns=("carre", "triangle_rect",
                                              "triangle_inv", "losange"))
        client, _ = self.join(code)
        self.solve(client, "carre")
        self.solve(client, "triangle_rect")          # 2/4 -> 10 points
        client.post("/api/incident", json={"kind": "blur"})   # avertissement
        client.post("/api/incident", json={"kind": "blur"})   # -2
        progress = client.post("/api/heartbeat").get_json()
        self.assertEqual(progress["score"], 8.0)

    def test_a_failed_attempt_costs_points_on_that_exercise(self):
        """Un motif trouvé après un essai manqué rapporte moins qu'un sans faute."""
        _, code = self.make_session(patterns=("carre", "triangle_rect"))
        client, _ = self.join(code)

        client.post("/api/task/carre/check", json={"selection": {"stars": "c"}})
        task = client.get("/api/task/carre").get_json()
        self.assertEqual(task["stakes"]["wrong"], 1)
        # Quatre réponses, donc trois fausses : un tiers de 10 points.
        self.assertEqual(task["stakes"]["value"], 10.0)
        self.assertEqual(task["stakes"]["cost"], 3.33)
        self.assertEqual(task["stakes"]["worth"], 6.67)

        res = self.solve(client, "carre")
        self.assertTrue(res["ok"])
        self.assertEqual(res["progress"]["score"], 6.67)
        self.assertEqual(res["progress"]["lost"], 3.33)

    def test_trying_every_answer_earns_nothing(self):
        """L'élève qui essaie les réponses une par une finit à zéro."""
        _, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code)
        bonne = ex.PATTERNS["carre"].ref["stars"]
        fausses = [o.id for o in ex.PATTERNS["carre"].blanks["stars"][1]
                   if o.id != bonne]
        for option in fausses:
            client.post("/api/task/carre/check",
                        json={"selection": {"stars": option}})
        res = self.solve(client, "carre")
        self.assertTrue(res["ok"])
        self.assertEqual(res["stakes"]["worth"], 0.0)
        self.assertEqual(res["progress"]["solved"], 1)
        self.assertEqual(res["progress"]["score"], 0.0)

    def test_an_exercise_already_solved_costs_nothing_more(self):
        """Revenir sur un motif validé ne peut plus lui retirer de points."""
        _, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code)
        self.solve(client, "carre")
        res = client.post("/api/task/carre/check",
                          json={"selection": {"stars": "c"}}).get_json()
        self.assertFalse(res["ok"])
        self.assertEqual(res["stakes"]["wrong"], 0)
        self.assertEqual(res["progress"]["score"], 20.0)

    def test_an_incomplete_answer_costs_nothing(self):
        """Un menu laissé vide n'est pas un essai : rien n'est retiré."""
        _, code = self.make_session(patterns=("triangle_droite",))
        client, _ = self.join(code)
        client.post("/api/task/triangle_droite/check",
                    json={"selection": {"spaces": "a"}})
        self.assertEqual(client.get("/api/task/triangle_droite")
                         .get_json()["stakes"]["wrong"], 0)

    def test_the_cost_of_an_attempt_follows_the_answer_space(self):
        """Deux menus de quatre options : seize réponses, un essai coûte moins."""
        _, code = self.make_session(patterns=("carre", "triangle_droite"))
        client, _ = self.join(code)
        un_menu = client.get("/api/task/carre").get_json()["stakes"]
        deux_menus = client.get("/api/task/triangle_droite").get_json()["stakes"]
        self.assertEqual(un_menu["value"], deux_menus["value"])
        self.assertEqual(un_menu["tries"], 3)
        self.assertEqual(deux_menus["tries"], 15)
        self.assertGreater(un_menu["cost"], deux_menus["cost"])

    def test_the_student_sees_the_stakes_before_answering(self):
        """La mise est annoncée avant le geste, jamais découverte après."""
        _, code = self.make_session(patterns=("carre", "triangle_rect"))
        client, _ = self.join(code)
        stakes = client.get("/api/task/carre").get_json()["stakes"]
        self.assertEqual(stakes["wrong"], 0)
        self.assertEqual(stakes["worth"], stakes["value"])
        page = client.get("/exercice").get_data(as_text=True)
        self.assertIn("essai manqué", page)

    def test_failed_attempts_reach_the_teacher(self):
        session_id, code = self.make_session(patterns=("carre", "triangle_rect"))
        client, _ = self.join(code)
        client.post("/api/task/carre/check", json={"selection": {"stars": "c"}})
        self.solve(client, "carre")

        live = self.admin.get("/admin/api/sessions/%d/live" % session_id) \
                         .get_json()
        row = live["students"][0]
        self.assertEqual(row["wrong"], 1)
        self.assertEqual(row["lost"], 3.33)
        self.assertEqual(row["score"], 6.67)
        self.assertEqual(live["stats"]["wrong"], 1)
        self.assertEqual([c["wrong"] for c in row["cells"]], [1, 0])

        csv_text = self.admin.get("/admin/sessions/%d/export.csv" % session_id) \
                             .get_data(as_text=True)
        self.assertIn("Essais manques", csv_text)
        self.assertIn("6,67", csv_text)

    def test_closing_a_session_freezes_the_reduced_score(self):
        session_id, code = self.make_session(patterns=("carre", "triangle_rect"))
        client, _ = self.join(code)
        client.post("/api/task/carre/check", json={"selection": {"stars": "c"}})
        self.solve(client, "carre")
        self.solve(client, "triangle_rect")
        self.admin.post("/admin/sessions/%d/close" % session_id)
        live = self.admin.get("/admin/api/sessions/%d/live" % session_id) \
                         .get_json()
        self.assertEqual(live["students"][0]["score"], 16.67)

    def test_the_report_details_what_each_exercise_earned(self):
        _, code = self.make_session(patterns=("carre", "triangle_rect"))
        client, _ = self.join(code)
        client.post("/api/task/carre/check", json={"selection": {"stars": "c"}})
        self.solve(client, "carre")
        client.post("/api/finish")
        page = client.get("/termine").get_data(as_text=True)
        self.assertIn("Essais manqués", page)
        self.assertIn("6.67", page)      # points gardés sur le motif arraché

    def test_score_never_goes_below_zero(self):
        _, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code)
        for _ in range(6):
            client.post("/api/incident", json={"kind": "blur"})
        self.assertEqual(client.post("/api/heartbeat").get_json()["score"], 0.0)

    def test_closing_session_freezes_scores_and_blocks_answers(self):
        session_id, code = self.make_session(patterns=("carre", "triangle_rect"))
        client, _ = self.join(code)
        self.solve(client, "carre")

        self.admin.post("/admin/sessions/%d/close" % session_id)

        blocked = client.post("/api/task/triangle_rect/check",
                              json={"selection": dict(ex.PATTERNS["triangle_rect"].ref)})
        self.assertEqual(blocked.status_code, 409)

        live = self.admin.get("/admin/api/sessions/%d/live" % session_id).get_json()
        self.assertEqual(live["status"], "closed")
        self.assertEqual(live["students"][0]["score"], 10.0)
        self.assertTrue(live["students"][0]["finished"])

    def test_closed_session_appears_in_history(self):
        session_id, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code)
        self.solve(client, "carre")
        self.admin.post("/admin/sessions/%d/close" % session_id)
        page = self.admin.get("/admin/historique").get_data(as_text=True)
        self.assertIn("TP test", page)
        self.assertIn("20.00", page)

    def test_history_survives_and_csv_exports(self):
        session_id, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code, first="Alan", last="Turing")
        self.solve(client, "carre")
        self.admin.post("/admin/sessions/%d/close" % session_id)
        csv_body = self.admin.get("/admin/sessions/%d/export.csv" % session_id)
        text = csv_body.get_data(as_text=True)
        self.assertIn("TURING Alan", text)
        self.assertIn("20,00", text)

    def _quiet(self, minutes=5):
        """Fait comme si toutes les copies s'etaient tues depuis un moment."""
        conn = sqlite3.connect(self.path)
        conn.execute("UPDATE student SET last_seen_at = ?",
                     (db.ago(minutes * 60),))
        conn.commit()
        conn.close()

    def test_rejoining_recovers_the_same_copy(self):
        _, code = self.make_session(patterns=("carre", "triangle_rect"))
        client, _ = self.join(code)
        self.solve(client, "carre")
        self._quiet()                          # le premier poste a ete quitte
        again, resp = self.join(code)          # nouveau navigateur, meme identite
        me = again.get("/api/me").get_json()
        self.assertEqual(me["progress"]["solved"], 1)

    def test_an_open_copy_cannot_be_taken_from_another_browser(self):
        """Connaitre le nom d'un camarade ne suffit pas a prendre sa copie."""
        _, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code)
        intrus, resp = self.join(code)         # meme nom, autre poste
        self.assertIn("error=", resp.headers["Location"])
        self.assertEqual(intrus.get("/api/me").status_code, 401)
        # Le navigateur d'origine, lui, reprend sa copie sans attendre.
        resp = client.post("/join", data={
            "first_name": "Ada", "last_name": "Lovelace", "code": code})
        self.assertTrue(resp.headers["Location"].endswith("/exercice"))

    def test_option_ids_do_not_reveal_the_catalogue(self):
        """Les identifiants envoyes ne disent ni la lettre ni la position."""
        _, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code)
        task = client.get("/api/task/carre").get_json()
        catalogue = {o.id for _l, opts in ex.PATTERNS["carre"].blanks.values()
                     for o in opts}
        for blank in task["blanks"]:
            for option in blank["options"]:
                self.assertNotIn(option["id"], catalogue)
        # Un identifiant du catalogue envoye tel quel, sans la traduction de
        # `Client`, ne vaut rien.
        res = FlaskClient.post(client, "/api/task/carre/check",
                               json={"selection": dict(ex.PATTERNS["carre"].ref)})
        self.assertFalse(res.get_json()["complete"])

    def test_each_student_gets_its_own_size(self):
        _, code = self.make_session(patterns=("carre",))
        sizes = set()
        for i in range(12):
            client, _ = self.join(code, first="Eleve%d" % i, last="Test")
            sizes.add(client.get("/api/task/carre").get_json()["params"]["n"])
        self.assertGreater(len(sizes), 1)

    def test_students_are_isolated_from_each_other(self):
        _, code = self.make_session(patterns=("carre",))
        a, _ = self.join(code, first="Ada", last="Lovelace")
        b, _ = self.join(code, first="Alan", last="Turing")
        self.solve(client=a, key="carre")
        self.assertEqual(b.post("/api/heartbeat").get_json()["solved"], 0)

    def test_deleting_a_session_removes_its_copies(self):
        session_id, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code)
        self.solve(client, "carre")
        client.post("/api/incident", json={"kind": "blur"})
        self.admin.post("/admin/sessions/%d/close" % session_id)
        self.admin.post("/admin/sessions/%d/delete" % session_id)

        page = self.admin.get("/admin/historique").get_data(as_text=True)
        self.assertNotIn("TP test", page)
        with self.app.app_context():
            from atelier.db import query as q
            self.assertEqual(q("SELECT COUNT(*) c FROM student", one=True)["c"], 0)
            self.assertEqual(q("SELECT COUNT(*) c FROM task", one=True)["c"], 0)
            self.assertEqual(q("SELECT COUNT(*) c FROM incident", one=True)["c"], 0)

    def test_live_view_reports_every_student(self):
        session_id, code = self.make_session(patterns=("carre", "triangle_rect"))
        for i in range(5):
            client, _ = self.join(code, first="Eleve%d" % i, last="Test")
            if i < 3:
                self.solve(client, "carre")
        live = self.admin.get("/admin/api/sessions/%d/live" % session_id).get_json()
        self.assertEqual(len(live["students"]), 5)
        self.assertEqual(sum(s["solved"] for s in live["students"]), 3)
        self.assertEqual(live["stats"]["average"], 6.0)   # 3 x 10 / 5

    def test_intro_exercise_comes_first_and_carries_a_lesson(self):
        self.assertEqual(ex.ALL_KEYS[0], "ligne")
        _, code = self.make_session(patterns=("ligne",))
        client, _ = self.join(code)
        task = client.get("/api/task/ligne").get_json()
        self.assertTrue(task["lesson"])
        self.assertEqual(len(task["target"]), 1)   # une seule ligne

    def test_trace_follows_the_student_choice_not_the_answer(self):
        _, code = self.make_session(patterns=("ligne",))
        client, _ = self.join(code)
        n = client.get("/api/task/ligne").get_json()["params"]["n"]

        # `j <= n` : un tour de trop, l'erreur de borne classique.
        res = client.post("/api/task/ligne/check",
                          json={"selection": {"etoiles": "b"}}).get_json()
        self.assertFalse(res["ok"])
        steps = res["trace"]
        self.assertEqual(len(steps), n + 2)          # n+1 tours, puis la sortie
        self.assertTrue(all(s["vrai"] for s in steps[:-1]))
        self.assertFalse(steps[-1]["vrai"])
        self.assertEqual(steps[-2]["sortie"], "*" * (n + 1))
        # Le test est affiche avec ses valeurs, pas sous forme abstraite.
        self.assertEqual(steps[0]["test"], "0 <= %d" % n)

        res = client.post("/api/task/ligne/check",
                          json={"selection": {"etoiles": "a"}}).get_json()
        self.assertTrue(res["ok"])
        self.assertEqual(len(res["trace"]), n + 1)
        self.assertEqual(res["trace"][-1]["test"], "%d < %d" % (n, n))

    def test_patterns_without_a_trace_return_none(self):
        _, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code)
        res = client.post("/api/task/carre/check",
                          json={"selection": {"stars": "a"}}).get_json()
        self.assertIsNone(res["trace"])

    def test_predict_never_sends_the_expected_output(self):
        _, code = self.make_session(patterns=("predire_triangle",))
        client, _ = self.join(code)
        task = client.get("/api/task/predire_triangle").get_json()
        self.assertEqual(task["mode"], "predict")
        self.assertIsNone(task["target"])
        self.assertNotIn("blanks", task)

        attendu = ex.target_rows("predire_triangle", task["params"])
        res = client.post("/api/task/predire_triangle/check",
                          json={"answer": "n'importe quoi"}).get_json()
        self.assertFalse(res["ok"])
        self.assertNotIn("target", res)
        # Aucune ligne attendue ne doit transiter, ni le nombre de lignes.
        self.assertTrue(all("want" not in d for d in res["diff"]))
        self.assertEqual(len(res["diff"]), 1)
        self.assertTrue(res["count_mismatch"])
        self.assertNotIn("\n".join(attendu), json.dumps(res))

    def test_predict_shows_the_output_format(self):
        _, code = self.make_session(patterns=("net_predire_hotes",))
        client, _ = self.join(code)
        task = client.get("/api/task/net_predire_hotes").get_json()
        self.assertEqual(task["output_format"], ["Hôtes : XXXX"])

    def test_every_prediction_gives_a_format_without_its_answer(self):
        """Le format dit quoi écrire, jamais ce que cela vaut."""
        for key, pattern in ex.PATTERNS.items():
            if pattern.mode != "predict":
                continue
            with self.subTest(exercice=key):
                self.assertTrue(pattern.output_format)
                for graine in range(10):
                    params = ex.draw_params(key, random.Random(graine))
                    code = ex.code_template(key, params)
                    # Une ligne déjà écrite dans le code n'est pas un secret.
                    secretes = [ligne for ligne in ex.target_rows(key, params)
                                if ligne and ligne not in code]
                    for ligne in secretes:
                        self.assertNotIn(ligne, pattern.output_format)

    def test_predict_reveals_the_output_once_found(self):
        _, code = self.make_session(patterns=("predire_magique",))
        client, _ = self.join(code)
        res = self.solve(client, "predire_magique")
        self.assertTrue(res["ok"])
        self.assertEqual(res["target"], res["rows"])

    def test_predict_ignores_trailing_blank_lines(self):
        _, code = self.make_session(patterns=("predire_triangle",))
        client, _ = self.join(code)
        params = client.get("/api/task/predire_triangle").get_json()["params"]
        attendu = ex.target_rows("predire_triangle", params)
        res = client.post("/api/task/predire_triangle/check",
                          json={"answer": "\r\n".join(attendu) + "\r\n\n  \n"}).get_json()
        self.assertTrue(res["ok"])

    def test_empty_prediction_is_not_an_attempt(self):
        _, code = self.make_session(patterns=("predire_triangle",))
        client, _ = self.join(code)
        res = client.post("/api/task/predire_triangle/check",
                          json={"answer": "   \n\n"}).get_json()
        self.assertFalse(res["complete"])
        self.assertEqual(client.get("/api/task/predire_triangle")
                         .get_json()["attempts"], 0)

    def test_infinite_loop_is_reported_not_crashed(self):
        _, code = self.make_session(patterns=("tantque",))
        client, _ = self.join(code)
        res = client.post("/api/task/tantque/check",
                          json={"selection": {"incr": "d"}}).get_json()
        self.assertTrue(res["complete"])
        self.assertTrue(res["infinite"])
        self.assertFalse(res["ok"])
        self.assertTrue(res["trace"][-1]["infinite"])
        self.assertTrue(res["trace"][-1]["vrai"])   # le test reste vrai

    def test_joining_by_url_needs_no_code(self):
        session_id, code = self.make_session(patterns=("ligne",))
        page = self.app.test_client().get("/s/" + code)
        self.assertEqual(page.status_code, 200)
        html = page.get_data(as_text=True)
        self.assertIn('name="code" value="%s"' % code, html)
        self.assertNotIn("code-input", html)   # pas de champ a saisir

        client = self.app.test_client()
        resp = client.post("/join", data={
            "first_name": "Ada", "last_name": "Lovelace", "code": code})
        self.assertTrue(resp.headers["Location"].endswith("/exercice"))

    def test_join_url_rejects_unknown_or_closed_sessions(self):
        session_id, code = self.make_session(patterns=("ligne",))
        resp = self.app.test_client().get("/s/ZZZZZZ")
        self.assertIn("error=", resp.headers["Location"])

        self.admin.post("/admin/sessions/%d/close" % session_id)
        resp = self.app.test_client().get("/s/" + code)
        self.assertIn("error=", resp.headers["Location"])

    def test_admin_page_shows_the_shareable_link(self):
        session_id, code = self.make_session(patterns=("ligne",))
        html = self.admin.get("/admin/sessions/%d" % session_id) \
                         .get_data(as_text=True)
        self.assertIn("/s/" + code, html)

    def test_dashboard_groups_exercises_by_module_then_level(self):
        html = self.admin.get("/admin/").get_data(as_text=True)
        for module in ex.MODULES:
            self.assertIn(module.title, html)
            self.assertIn('data-module="%s"' % module.key, html)
        for label in ex.LEVELS.values():
            self.assertIn(label, html)
        self.assertIn('data-level="1"', html)

    def test_the_composition_wraps_exercise_chapters_in_one_section(self):
        """Choix de l'exercice : un pli Exercices, puis le chapitre QCM."""
        html = self.admin.get("/admin/").get_data(as_text=True)
        start = html.index('data-chapter="exercices"')
        qcm_fold = html.index('data-chapter="%s"' % ex.QCM_CHAPTER_KEY)
        self.assertLess(html.index("Choix de l'exercice"), start)
        self.assertLess(start, qcm_fold)
        for chapter in ex.CHAPTERS:
            if chapter.key == ex.QCM_CHAPTER_KEY:
                continue
            with self.subTest(chapitre=chapter.key):
                fold = html.index('data-chapter="%s"' % chapter.key)
                self.assertLess(start, fold)
                self.assertLess(fold, qcm_fold)

    def test_the_catalogue_folds_by_chapter_and_module(self):
        """Le catalogue se parcourt plié : chapitre ouvert, modules repliés."""
        html = self.admin.get("/admin/").get_data(as_text=True)
        for chapter in ex.CHAPTERS:
            self.assertIn('<details class="chapter" data-chapter="%s" open>'
                          % chapter.key, html)
        for module in ex.MODULES:
            self.assertIn('<details class="module" data-module="%s">'
                          % module.key, html)

    def test_every_exercise_title_opens_its_sheet(self):
        html = self.admin.get("/admin/").get_data(as_text=True)
        self.assertIn('id="exo-sheet"', html)
        for key in ex.ALL_KEYS:
            with self.subTest(exercice=key):
                self.assertIn('data-detail="%s"' % key, html)

    def test_the_session_page_links_its_exercises_to_their_sheet(self):
        session_id, _ = self.make_session(patterns=("ligne", "bug_borne"))
        html = self.admin.get("/admin/sessions/%d" % session_id) \
                         .get_data(as_text=True)
        self.assertIn('id="exo-sheet"', html)
        for key in ("ligne", "bug_borne"):
            self.assertIn('data-detail="%s"' % key, html)

    def test_the_sheet_states_what_is_expected(self):
        """La fiche porte l'énoncé, la sortie attendue et la référence."""
        for key in ex.ALL_KEYS:
            with self.subTest(exercice=key):
                data = self.admin.get("/admin/api/patterns/" + key).get_json()
                pattern = ex.PATTERNS[key]
                self.assertEqual(data["name"], pattern.name)
                self.assertEqual(data["module"], ex.module_of(key).title)
                self.assertEqual(data["chapter"], ex.chapter_of(key).title)
                if pattern.mode == "qcm":
                    # Ni code ni sortie : une question et ses propositions.
                    self.assertEqual(data["target"], [])
                    self.assertEqual(data["code"], "")
                    self.assertTrue(data["brief"])
                else:
                    self.assertTrue(data["target"])
                    # Le code descend complet : aucun @trou@ ne subsiste.
                    self.assertNotIn("@", data["code"])
                for blank in data["blanks"]:
                    bonnes = [o for o in blank["options"] if o["ok"]]
                    self.assertEqual(len(bonnes), 1, blank["id"])

    def test_the_sheet_of_a_debug_exercise_shows_both_outputs(self):
        data = self.admin.get("/admin/api/patterns/bug_borne").get_json()
        self.assertNotEqual(data["target"], data["actual"])
        self.assertTrue(data["teacher_note"].startswith("Défaut"))

    def test_the_sheet_draws_the_same_example_twice(self):
        """Relire une fiche doit montrer le même énoncé, pas un autre tirage."""
        for key in ("ligne", "str_longueur"):
            with self.subTest(exercice=key):
                first = self.admin.get("/admin/api/patterns/" + key).get_json()
                again = self.admin.get("/admin/api/patterns/" + key).get_json()
                self.assertEqual(first, again)

    def test_the_sheet_is_reserved_to_the_teacher(self):
        self.assertEqual(
            self.app.test_client().get("/admin/api/patterns/ligne").status_code,
            401)
        self.assertEqual(
            self.admin.get("/admin/api/patterns/inconnu").status_code, 404)

    def test_student_sees_the_module_of_each_exercise(self):
        _, code = self.make_session(patterns=("ligne", "losange"))
        client, _ = self.join(code)
        me = client.get("/api/me").get_json()
        self.assertEqual(me["modules"], ["Les boucles"])
        self.assertTrue(all(t["module"] == "Les boucles" for t in me["tasks"]))
        self.assertEqual(client.get("/api/task/ligne").get_json()["module"],
                         "Les boucles")

    def test_session_page_names_its_modules(self):
        session_id, _ = self.make_session(patterns=("ligne", "bug_borne"))
        html = self.admin.get("/admin/sessions/%d" % session_id) \
                         .get_data(as_text=True)
        self.assertIn("Les boucles", html)

    def test_the_old_subtitle_is_gone_from_every_page(self):
        session_id, code = self.make_session(patterns=("ligne",))
        client, _ = self.join(code)
        pages = [self.app.test_client().get("/"),
                 client.get("/exercice"),
                 self.admin.get("/admin/"),
                 self.admin.get("/admin/sessions/%d" % session_id)]
        for page in pages:
            html = page.get_data(as_text=True)
            self.assertNotIn("motifs en C", html)
            self.assertNotIn("Atelier&nbsp;Algo", html)

    def test_debug_shows_both_outputs_and_hides_nothing(self):
        _, code = self.make_session(patterns=("bug_accolades",))
        client, _ = self.join(code)
        task = client.get("/api/task/bug_accolades").get_json()
        self.assertEqual(task["mode"], "debug")
        n = task["params"]["n"]
        # Ce qui etait voulu : n lignes d'une etoile. Ce qui sort : une ligne.
        self.assertEqual(task["target"], ["*"] * n)
        self.assertEqual(task["actual"], ["*" * n])
        self.assertEqual(len(task["blanks"][0]["options"]), 4)
        # Le bon diagnostic n'est pas signale dans la charge utile.
        self.assertNotIn("note", json.dumps(task))
        self.assertNotIn("ref", task)

    def test_debug_accepts_only_the_right_cause(self):
        _, code = self.make_session(patterns=("bug_borne",))
        client, _ = self.join(code)
        mauvaise = next(o for o in ex.PATTERNS["bug_borne"].blanks["cause"][1]
                        if o.id != ex.PATTERNS["bug_borne"].ref["cause"])

        res = client.post("/api/task/bug_borne/check",
                          json={"selection": {"cause": mauvaise.id}}).get_json()
        self.assertFalse(res["ok"])
        self.assertEqual(res["note"], mauvaise.note)   # retour cible

        res = client.post("/api/task/bug_borne/check",
                          json={"selection": {"cause": "a"}}).get_json()
        self.assertTrue(res["ok"])
        self.assertTrue(res["first_time"])
        self.assertIn("Exact", res["note"])

    def test_debug_without_a_choice_is_not_an_attempt(self):
        _, code = self.make_session(patterns=("bug_reinit",))
        client, _ = self.join(code)
        res = client.post("/api/task/bug_reinit/check",
                          json={"selection": {"cause": "zzz"}}).get_json()
        self.assertFalse(res["complete"])
        self.assertEqual(client.get("/api/task/bug_reinit")
                         .get_json()["attempts"], 0)

    def test_every_debug_exercise_has_a_visible_gap(self):
        """Sans écart entre l'attendu et l'obtenu, l'exercice n'a pas de sens."""
        for key, pattern in ex.PATTERNS.items():
            if pattern.mode != "debug":
                continue
            for params in tirages(pattern):
                with self.subTest(exercice=key, params=params):
                    self.assertNotEqual(ex.target_rows(key, params),
                                        ex.broken_rows(key, params))

    def test_debug_titles_do_not_give_the_answer_away(self):
        """Le nom du défaut ne doit jamais descendre jusqu'à l'élève."""
        _, code = self.make_session(
            patterns=tuple(k for k in ex.ALL_KEYS
                           if ex.PATTERNS[k].mode == "debug"))
        client, _ = self.join(code)
        for key in ex.ALL_KEYS:
            pattern = ex.PATTERNS[key]
            if pattern.mode != "debug":
                continue
            with self.subTest(exercice=key):
                self.assertTrue(pattern.teacher_note)
                envoye = json.dumps(client.get("/api/task/" + key).get_json())
                self.assertNotIn(pattern.teacher_note, envoye)
                self.assertNotIn("Défaut", envoye)

    def test_teacher_sees_the_defect_when_composing(self):
        page = self.admin.get("/admin/").get_data(as_text=True)
        for key in ex.ALL_KEYS:
            pattern = ex.PATTERNS[key]
            if pattern.mode == "debug":
                with self.subTest(exercice=key):
                    self.assertIn(str(escape(pattern.teacher_note)), page)

    def test_every_debug_option_carries_an_explanation(self):
        for key, pattern in ex.PATTERNS.items():
            if pattern.mode != "debug":
                continue
            for option in pattern.blanks["cause"][1]:
                with self.subTest(exercice=key, choix=option.id):
                    self.assertTrue(option.note.strip(), option.c)

    def test_exam_page_uses_no_native_dialog(self):
        """Un dialogue natif fait perdre le focus à la page.

        La surveillance le compterait comme une sortie de fenêtre, et
        l'élève serait pénalisé pour avoir cliqué sur « Remettre ma copie ».
        """
        source = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "atelier", "static", "js", "exercise.js")
        with open(source, encoding="utf-8") as fh:
            lignes = [l for l in fh if not l.strip().startswith("//")]
        for appel in ("window.confirm", "window.alert", "window.prompt"):
            with self.subTest(appel=appel):
                self.assertFalse([l for l in lignes if appel in l], appel)

    def test_every_address_the_script_jumps_to_exists(self):
        """Une adresse écrite en dur dans le script doit répondre.

        `/terminé` accentué a longtemps mené à un 404 : la route s'écrit
        `/termine`. L'élève dont la session était clôturée pendant
        l'épreuve tombait donc sur une page d'erreur au lieu de sa copie.
        """
        source = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "atelier", "static", "js", "exercise.js")
        with open(source, encoding="utf-8") as fh:
            script = fh.read()
        adresses = set(re.findall(r'window\.location\.href = "(/[^"]*)"',
                                  script))
        self.assertTrue(adresses)
        _, code = self.make_session(patterns=("ligne",))
        client, _ = self.join(code)
        for adresse in sorted(adresses):
            with self.subTest(adresse=adresse):
                self.assertNotEqual(client.get(adresse).status_code, 404)

    def test_student_receives_the_difficulty_of_each_exercise(self):
        _, code = self.make_session(patterns=("ligne", "losange"))
        client, _ = self.join(code)
        me = client.get("/api/me").get_json()
        niveaux = {t["key"]: (t["level"], t["level_name"]) for t in me["tasks"]}
        self.assertEqual(niveaux["ligne"], (1, "Découverte"))
        self.assertEqual(niveaux["losange"], (4, "Avancé"))
        task = client.get("/api/task/losange").get_json()
        self.assertEqual(task["level_name"], "Avancé")

    def test_unknown_pattern_is_404(self):
        _, code = self.make_session(patterns=("carre",))
        client, _ = self.join(code)
        self.assertEqual(client.get("/api/task/losange").status_code, 404)
        self.assertEqual(client.post("/api/task/carre_magique/check",
                                     json={"selection": {}}).status_code, 404)


class QcmTest(unittest.TestCase):
    """Chapitre QCM : import Excel, sous-modules, réponse de l'élève."""

    EN_TETE = ("Question", "Réponse A", "Réponse B", "Réponse C", "Réponse D",
               "Bonne réponse", "Explication", "Niveau")

    QUESTIONS = (
        ("Que fait `git clone` ?", "Copie un dépôt distant en local",
         "Envoie vos commits", "Crée une branche", "Efface l'historique",
         "A", "C'est la première commande du cycle.", 1),
        ("Que fait `git push` ?", "Crée un dépôt",
         "Envoie les commits locaux au dépôt distant", "Annule un commit",
         "Liste les branches", "B", "", 3),
    )

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.app = create_app({
            "TESTING": True, "DATABASE": self.path, "SECRET_KEY": "test",
            "ADMIN_USER": "prof", "ADMIN_PASSWORD": "secret",
        })
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})

    def tearDown(self):
        # Le registre est un état de processus : un module importé par un
        # test suivrait les suivants si on ne le vidait pas. On repart du
        # catalogue livré, sans relire la base — elle va disparaître.
        ex.refresh([])
        qcm._loaded = None
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    # -- utilitaires -------------------------------------------------------

    def workbook(self, rows=None, header=None):
        from openpyxl import Workbook
        book = Workbook()
        sheet = book.active
        sheet.append(header if header is not None else self.EN_TETE)
        for row in (self.QUESTIONS if rows is None else rows):
            sheet.append(row)
        buffer = io.BytesIO()
        book.save(buffer)
        return buffer.getvalue()

    def upload(self, data=None, title="Git : les bases", summary="",
               filename="git.xlsx"):
        return self.admin.post(
            "/admin/qcm",
            data={"title": title, "summary": summary,
                  "workbook": (io.BytesIO(self.workbook() if data is None
                                          else data), filename)},
            content_type="multipart/form-data",
        )

    def refusal(self, response):
        """Le message d'erreur d'un import refusé, tel que l'enseignant le lit."""
        location = response.headers["Location"]
        self.assertIn("error=", location)
        return urllib.parse.unquote_plus(location.split("error=")[-1])

    def session_on(self, keys):
        resp = self.admin.post("/admin/sessions",
                               data={"title": "TP QCM", "patterns": list(keys)})
        session_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
        self.admin.post("/admin/sessions/%d/open" % session_id)
        html = self.admin.get("/admin/sessions/%d" % session_id) \
                         .get_data(as_text=True)
        code = html.split('class="joincode mono">')[1].split("<")[0].strip()
        client = self.app.test_client()
        client.post("/join", data={"first_name": "Ada", "last_name": "Lovelace",
                                   "code": code})
        return session_id, client

    # -- le module livré ---------------------------------------------------

    def test_the_qcm_chapter_ships_with_a_docker_module(self):
        chapitre = [c for c in ex.CHAPTERS if c.key == ex.QCM_CHAPTER_KEY]
        self.assertEqual(len(chapitre), 1)
        self.assertIn("qcm_docker", [m.key for m in chapitre[0].modules])
        module = ex.MODULE_BY_KEY["qcm_docker"]
        self.assertTrue(module.keys)
        for key in module.keys:
            with self.subTest(question=key):
                pattern = ex.PATTERNS[key]
                self.assertEqual(pattern.mode, "qcm")
                self.assertEqual(len(pattern.blanks["choix"][1]), 4)
                self.assertEqual(ex.answer_space(key), 4)

    def test_every_question_has_exactly_one_right_answer(self):
        for key in ex.ALL_KEYS:
            pattern = ex.PATTERNS[key]
            if pattern.mode != "qcm":
                continue
            with self.subTest(question=key):
                options = pattern.blanks["choix"][1]
                justes = [o for o in options if o.id == pattern.ref["choix"]]
                self.assertEqual(len(justes), 1)
                # Quatre propositions distinctes : deux identiques rendraient
                # une réponse juste indiscernable d'une fausse.
                self.assertEqual(len({o.c for o in options}), 4)

    def test_a_wrong_choice_never_reveals_the_answer(self):
        """Commenter une erreur reviendrait à donner la réponse."""
        for key in ex.MODULE_BY_KEY["qcm_docker"].keys:
            pattern = ex.PATTERNS[key]
            for option in pattern.blanks["choix"][1]:
                if option.id != pattern.ref["choix"]:
                    with self.subTest(question=key, choix=option.id):
                        self.assertEqual(option.note, "")

    # -- import ------------------------------------------------------------

    def test_an_import_creates_a_new_sub_module(self):
        self.upload(summary="Cloner, committer, pousser.")
        module = ex.MODULE_BY_KEY["git-les-bases"]
        self.assertEqual(module.title, "Git : les bases")
        self.assertEqual(module.summary, "Cloner, committer, pousser.")
        self.assertEqual(len(module.keys), 2)
        # Le niveau du module résume celui de ses questions : 1 et 3 -> 2.
        self.assertEqual(module.level, 2)
        self.assertEqual(ex.chapter_of(module.keys[0]).key, ex.QCM_CHAPTER_KEY)

        question = ex.PATTERNS[module.keys[0]]
        self.assertEqual(question.name, "Q1")
        self.assertEqual(question.brief, "Que fait `git clone` ?")
        self.assertEqual(question.level, 1)
        juste = [o for o in question.blanks["choix"][1]
                 if o.id == question.ref["choix"]][0]
        self.assertEqual(juste.c, "Copie un dépôt distant en local")

    def test_the_imported_module_appears_in_the_catalogue(self):
        self.upload()
        html = self.admin.get("/admin/").get_data(as_text=True)
        self.assertIn("Git : les bases", html)
        self.assertIn('data-module="git-les-bases"', html)
        self.assertIn('data-detail="qcm_git_les_bases_001"', html)

    def test_two_imports_of_the_same_title_keep_both(self):
        self.upload()
        self.upload()
        cles = [m.key for m in ex.MODULES]
        self.assertIn("git-les-bases", cles)
        self.assertIn("git-les-bases-2", cles)
        # Les clés de question restent uniques : le registre les refuserait.
        self.assertEqual(len(ex.ALL_KEYS), len(set(ex.ALL_KEYS)))

    def test_the_headers_are_read_without_case_or_accents(self):
        entete = ("QUESTION", "reponse a", "Reponse B", "réponse c",
                  "RÉPONSE D", "bonne reponse", "explication", "niveau")
        self.upload(data=self.workbook(header=entete))
        self.assertIn("git-les-bases", [m.key for m in ex.MODULES])

    def test_the_answer_may_be_a_letter_or_a_number(self):
        lignes = (("Q1 ?", "a", "b", "c", "d", "C", "", 2),
                  ("Q2 ?", "a", "b", "c", "d", "2", "", 2))
        self.upload(data=self.workbook(rows=lignes))
        module = ex.MODULE_BY_KEY["git-les-bases"]
        self.assertEqual(ex.PATTERNS[module.keys[0]].ref["choix"], "c2")
        self.assertEqual(ex.PATTERNS[module.keys[1]].ref["choix"], "c1")

    def test_blank_rows_are_ignored(self):
        lignes = (("Q1 ?", "a", "b", "c", "d", "A", "", 2),
                  (None, None, None, None, None, None, None, None),
                  ("Q2 ?", "a", "b", "c", "d", "B", "", 2))
        self.upload(data=self.workbook(rows=lignes))
        self.assertEqual(len(ex.MODULE_BY_KEY["git-les-bases"].keys), 2)

    def test_a_refused_workbook_says_what_is_wrong(self):
        cas = [
            (self.workbook(header=("Question", "Réponse A", "Réponse B",
                                   "Réponse C", "Bonne réponse")),
             "Réponse D"),
            (self.workbook(rows=(("Q ?", "a", "b", "c", "d", "Z", "", 2),)),
             "A, B, C ou D"),
            (self.workbook(rows=(("Q ?", "a", "", "c", "d", "A", "", 2),)),
             "proposition B vide"),
            (self.workbook(rows=(("Q ?", "a", "a", "c", "d", "A", "", 2),)),
             "identiques"),
            (self.workbook(rows=(("", "a", "b", "c", "d", "A", "", 2),)),
             "question est vide"),
            (self.workbook(rows=(("Q ?", "a", "b", "c", "d", "A", "", 9),)),
             "échelle 1 à 4"),
            (self.workbook(rows=()), "Aucune question"),
            (b"ceci n'est pas un classeur", "Fichier illisible"),
        ]
        for data, attendu in cas:
            with self.subTest(attendu=attendu):
                self.assertIn(attendu, self.refusal(self.upload(data=data)))
        # Rien n'a été enregistré au passage.
        with self.app.app_context():
            self.assertEqual(qcm.imported(), [])

    def test_an_import_without_a_file_is_refused(self):
        resp = self.admin.post("/admin/qcm", data={"title": "X"},
                               content_type="multipart/form-data")
        self.assertIn("fichier", self.refusal(resp))

    def test_importing_requires_an_admin_session(self):
        anon = self.app.test_client()
        self.assertEqual(anon.post("/admin/qcm").status_code, 302)
        self.assertEqual(anon.get("/admin/qcm/modele.xlsx").status_code, 302)

    # -- le modèle ---------------------------------------------------------

    def test_the_model_can_be_imported_back(self):
        """Le format documenté et le format accepté ne peuvent pas diverger."""
        model = self.admin.get("/admin/qcm/modele.xlsx")
        self.assertEqual(model.status_code, 200)
        self.assertIn("modele-qcm.xlsx", model.headers["Content-Disposition"])

        self.upload(data=model.data, title="Docker relu",
                    filename="modele-qcm.xlsx")
        livre = ex.MODULE_BY_KEY["qcm_docker"]
        relu = ex.MODULE_BY_KEY["docker-relu"]
        self.assertEqual(len(relu.keys), len(livre.keys))
        for avant, apres in zip(livre.keys, relu.keys):
            with self.subTest(question=avant):
                a, b = ex.PATTERNS[avant], ex.PATTERNS[apres]
                self.assertEqual(a.brief, b.brief)
                self.assertEqual(a.level, b.level)
                self.assertEqual([o.c for o in a.blanks["choix"][1]],
                                 [o.c for o in b.blanks["choix"][1]])
                self.assertEqual(a.ref["choix"], b.ref["choix"])

    def test_the_application_runs_without_openpyxl(self):
        """L'hébergeur n'installe pas les paquets : l'absence doit se dire."""
        import builtins
        classeur = self.workbook()      # fabriqué tant qu'openpyxl est là
        vrai_import = builtins.__import__

        def sans_openpyxl(name, *args, **kwargs):
            if name == "openpyxl" or name.startswith("openpyxl."):
                raise ImportError("No module named 'openpyxl'")
            return vrai_import(name, *args, **kwargs)

        builtins.__import__ = sans_openpyxl
        try:
            # Les pages continuent de répondre : seul l'import est indisponible.
            self.assertEqual(self.admin.get("/admin/").status_code, 200)
            self.assertIn("pip install --user openpyxl",
                          self.refusal(self.upload(data=classeur)))
            modele = self.admin.get("/admin/qcm/modele.xlsx")
            self.assertIn("openpyxl",
                          urllib.parse.unquote_plus(modele.headers["Location"]))
        finally:
            builtins.__import__ = vrai_import

    # -- suppression -------------------------------------------------------

    def test_an_unused_module_can_be_deleted(self):
        self.upload()
        resp = self.admin.post("/admin/qcm/git-les-bases/delete")
        self.assertIn("ok=", resp.headers["Location"])
        self.assertNotIn("git-les-bases", [m.key for m in ex.MODULES])
        self.assertNotIn("qcm_git_les_bases_001", ex.PATTERNS)

    def test_a_module_used_by_a_session_is_not_deleted(self):
        """Supprimer ses questions viderait les copies qui les citent."""
        self.upload()
        keys = ex.MODULE_BY_KEY["git-les-bases"].keys
        self.session_on(keys)
        message = self.refusal(self.admin.post("/admin/qcm/git-les-bases/delete"))
        self.assertIn("TP QCM", message)
        self.assertIn("git-les-bases", [m.key for m in ex.MODULES])

    def test_deleting_an_unknown_module_says_so(self):
        self.assertIn("introuvable",
                      self.refusal(self.admin.post("/admin/qcm/néant/delete")))

    # -- retrait depuis le catalogue ---------------------------------------

    def test_every_sub_module_offers_a_delete_button(self):
        self.upload()
        html = self.admin.get("/admin/").get_data(as_text=True)
        for module in ex.MODULES:
            self.assertIn('form="retrait-%s"' % module.key, html)
            self.assertIn('id="retrait-%s"' % module.key, html)

    def test_an_imported_qcm_is_deleted_from_the_catalogue(self):
        self.upload()
        resp = self.admin.post("/admin/modules/git-les-bases/delete")
        self.assertIn("ok=", resp.headers["Location"])
        self.assertNotIn("git-les-bases", [m.key for m in ex.MODULES])
        with self.app.app_context():
            self.assertEqual(qcm.imported(), [])

    def test_an_imported_qcm_in_use_is_still_refused(self):
        self.upload()
        self.session_on(ex.MODULE_BY_KEY["git-les-bases"].keys)
        message = self.refusal(self.admin.post("/admin/modules/git-les-bases/delete"))
        self.assertIn("TP QCM", message)

    def test_a_shipped_module_is_hidden_then_restored(self):
        module = ex.MODULES[0]
        cle = module.keys[0]
        resp = self.admin.post("/admin/modules/%s/delete" % module.key)
        self.assertIn("ok=", resp.headers["Location"])
        html = self.admin.get("/admin/").get_data(as_text=True)
        self.assertNotIn('id="pick-%s"' % cle, html)
        self.assertIn("Rétablir", html)
        # Le code ne bouge pas : l'exercice reste connu du registre.
        self.assertIn(cle, ex.PATTERNS)

        self.admin.post("/admin/modules/%s/restore" % module.key)
        html = self.admin.get("/admin/").get_data(as_text=True)
        self.assertIn('id="pick-%s"' % cle, html)
        self.assertNotIn("Rétablir", html)

    def test_a_hidden_module_leaves_its_sessions_intact(self):
        module = ex.MODULE_BY_KEY["qcm_docker"]
        session_id, client = self.session_on(module.keys[:2])
        self.admin.post("/admin/modules/qcm_docker/delete")
        self.assertEqual(self.admin.get("/admin/sessions/%d" % session_id)
                         .status_code, 200)
        self.assertEqual(client.get("/api/task/%s" % module.keys[0])
                         .status_code, 200)
        self.assertEqual(self.admin.get("/admin/api/sessions/%d/live"
                                        % session_id).status_code, 200)

    def test_a_hidden_module_cannot_be_put_in_a_new_session(self):
        module = ex.MODULE_BY_KEY["qcm_docker"]
        self.admin.post("/admin/modules/qcm_docker/delete")
        resp = self.admin.post("/admin/sessions",
                               data={"title": "X", "patterns": list(module.keys)})
        self.assertIn("error=", resp.headers["Location"])

    def test_a_chapter_emptied_of_its_modules_disappears(self):
        for module in ex.CHAPTER_OF["qcm_docker"].modules:
            self.admin.post("/admin/modules/%s/delete" % module.key)
        html = self.admin.get("/admin/").get_data(as_text=True)
        self.assertNotIn('data-chapter="qcm"', html)

    def test_deleting_an_unknown_sub_module_says_so(self):
        self.assertIn("introuvable",
                      self.refusal(self.admin.post("/admin/modules/néant/delete")))

    def test_removing_a_module_requires_an_admin_session(self):
        anon = self.app.test_client()
        self.assertEqual(anon.post("/admin/modules/qcm_docker/delete")
                         .status_code, 302)
        self.assertEqual(anon.post("/admin/modules/qcm_docker/restore")
                         .status_code, 302)
        self.assertIn('id="pick-%s"' % ex.MODULE_BY_KEY["qcm_docker"].keys[0],
                      self.admin.get("/admin/").get_data(as_text=True))

    # -- côté élève --------------------------------------------------------

    def test_a_student_answers_a_question(self):
        self.upload()
        keys = ex.MODULE_BY_KEY["git-les-bases"].keys
        _, client = self.session_on(keys)

        task = client.get("/api/task/" + keys[0]).get_json()
        self.assertEqual(task["mode"], "qcm")
        self.assertEqual(task["question"], "Que fait `git clone` ?")
        self.assertEqual(task["module"], "Git : les bases")
        # Ni code ni sortie : la question se suffit.
        self.assertNotIn("code", task)
        self.assertNotIn("target", task)
        self.assertEqual(len(task["blanks"][0]["options"]), 4)

        juste = ex.PATTERNS[keys[0]].ref["choix"]
        faux = [o.id for o in ex.PATTERNS[keys[0]].blanks["choix"][1]
                if o.id != juste][0]
        rate = client.post("/api/task/%s/check" % keys[0],
                           json={"selection": {"choix": faux}}).get_json()
        self.assertFalse(rate["ok"])
        self.assertEqual(rate["note"], "")       # la réponse n'est pas donnée
        self.assertEqual(rate["stakes"]["wrong"], 1)

        gagne = client.post("/api/task/%s/check" % keys[0],
                            json={"selection": {"choix": juste}}).get_json()
        self.assertTrue(gagne["ok"])
        self.assertIn("première commande", gagne["note"])
        # Quatre propositions, trois fausses : un tiers de 10 points.
        self.assertEqual(gagne["progress"]["score"], 6.67)

    def test_the_options_are_shuffled_per_student(self):
        """Deux voisins n'ont pas les propositions dans le même ordre."""
        self.upload()
        key = ex.MODULE_BY_KEY["git-les-bases"].keys[0]
        session_id, first = self.session_on([key])
        html = self.admin.get("/admin/sessions/%d" % session_id) \
                         .get_data(as_text=True)
        code = html.split('class="joincode mono">')[1].split("<")[0].strip()
        second = self.app.test_client()
        second.post("/join", data={"first_name": "Grace", "last_name": "Hopper",
                                   "code": code})
        ordres = [[o["c"] for o in client.get("/api/task/" + key)
                                          .get_json()["blanks"][0]["options"]]
                  for client in (first, second)]
        self.assertNotEqual(ordres[0], ordres[1])
        self.assertEqual(sorted(ordres[0]), sorted(ordres[1]))

    def test_no_answer_chosen_is_not_an_attempt(self):
        self.upload()
        key = ex.MODULE_BY_KEY["git-les-bases"].keys[0]
        _, client = self.session_on([key])
        res = client.post("/api/task/%s/check" % key,
                          json={"selection": {}}).get_json()
        self.assertFalse(res["complete"])
        self.assertIn("réponse", res["message"])
        self.assertEqual(client.get("/api/task/" + key)
                               .get_json()["stakes"]["wrong"], 0)

    def test_the_api_never_sends_the_right_answer_before_it_is_found(self):
        self.upload()
        key = ex.MODULE_BY_KEY["git-les-bases"].keys[0]
        _, client = self.session_on([key])
        envoye = json.dumps(client.get("/api/task/" + key).get_json())
        self.assertNotIn("choix", json.loads(envoye).get("selection", {}))
        self.assertNotIn("ref", envoye)
        self.assertNotIn("première commande", envoye)   # l'explication

    def test_a_qcm_session_is_proctored_like_any_other(self):
        """Un QCM se passe sous les mêmes règles : plein écran et surveillance."""
        self.upload()
        keys = ex.MODULE_BY_KEY["git-les-bases"].keys
        _, client = self.session_on(keys)
        page = client.get("/exercice").get_data(as_text=True)
        self.assertIn("plein écran", page)
        self.assertIn("js/proctor.js", page)
        res = client.post("/api/incident", json={"kind": "blur"}).get_json()
        self.assertEqual(res["ordinal"], 1)

    def test_a_session_may_mix_a_qcm_and_c_exercises(self):
        self.upload()
        keys = [ex.MODULE_BY_KEY["git-les-bases"].keys[0], "carre"]
        _, client = self.session_on(keys)
        me = client.get("/api/me").get_json()
        self.assertEqual(me["modules"], ["Les boucles", "Git : les bases"])
        self.assertEqual(me["progress"]["total"], 2)

    def test_the_report_situates_short_question_names(self):
        """« Q1 » ne dit rien hors de son module : on le nomme si besoin."""
        self.upload()
        keys = [ex.MODULE_BY_KEY["git-les-bases"].keys[0], "carre"]
        _, client = self.session_on(keys)
        client.post("/api/finish")
        page = client.get("/termine").get_data(as_text=True)
        self.assertIn("Git : les bases · Q1", page)

        # Un seul module : le préfixe n'apporterait que du bruit.
        _, seul = self.session_on([ex.MODULE_BY_KEY["git-les-bases"].keys[0]])
        seul.post("/api/finish")
        page = seul.get("/termine").get_data(as_text=True)
        self.assertNotIn("Git : les bases · Q1", page)

    # -- rechargement entre processus --------------------------------------

    def test_another_process_picks_up_the_import(self):
        """Un import fait ailleurs doit apparaître à la requête suivante."""
        self.upload()
        autre = create_app({
            "TESTING": True, "DATABASE": self.path, "SECRET_KEY": "test",
            "ADMIN_USER": "prof", "ADMIN_PASSWORD": "secret",
        })
        # On simule un processus resté sur le catalogue d'avant l'import :
        # son empreinte est celle d'une base sans aucun QCM importé.
        ex.refresh([])
        qcm._loaded = (0, 0, 0)
        self.assertNotIn("git-les-bases", [m.key for m in ex.MODULES])

        client = autre.test_client()
        client.post("/admin/login",
                    data={"username": "prof", "password": "secret"})
        client.get("/admin/")
        self.assertIn("git-les-bases", [m.key for m in ex.MODULES])


class QcmSectionTest(unittest.TestCase):
    """Chapitre QCM : les sections de l'enseignant et le rangement des QCM."""

    EN_TETE, QUESTIONS = QcmTest.EN_TETE, QcmTest.QUESTIONS
    setUp, tearDown = QcmTest.setUp, QcmTest.tearDown
    workbook, upload = QcmTest.workbook, QcmTest.upload

    def section(self, title):
        self.admin.post("/admin/qcm/sections", data={"title": title})
        row = [r for r in self.rows() if r["title"] == title]
        self.assertEqual(len(row), 1)
        return row[0]["id"]

    def rows(self):
        with self.app.app_context():
            return [dict(r) for r in sections.listing()]

    def place(self, section_id, modules):
        return self.admin.post("/admin/api/qcm/sections/place",
                               json={"section": section_id, "modules": modules})

    def grouping(self):
        """Ce que montre la composition : {section ou None: [modules]}."""
        html = self.admin.get("/admin/").get_data(as_text=True)
        qcm_part = html.split('data-chapter="qcm"')[1]
        out = {}
        for zone in qcm_part.split('class="drop-zone" data-section="')[1:]:
            section_id, body = zone.split('"', 1)
            body = body.split('class="drop-hint"')[0]
            out[int(section_id) if section_id else None] = [
                chunk.split('"', 1)[0]
                for chunk in body.split('<details class="module" data-module="')[1:]]
        return out

    def test_a_section_is_created_and_shown(self):
        section_id = self.section("Partiel de janvier")
        html = self.admin.get("/admin/").get_data(as_text=True)
        self.assertIn("Partiel de janvier", html)
        self.assertEqual(self.grouping()[section_id], [])
        self.assertIn("qcm_docker", self.grouping()[None])

    def test_a_nameless_section_is_refused(self):
        resp = self.admin.post("/admin/qcm/sections", data={"title": "   "})
        self.assertIn("error=", resp.headers["Location"])
        self.assertEqual(self.rows(), [])

    def test_modules_are_placed_in_order(self):
        self.upload()
        git = [m.key for m in ex.MODULES if m.title == "Git : les bases"][0]
        section_id = self.section("Outils")
        self.assertEqual(self.place(section_id, [git, "qcm_docker"]).status_code, 200)
        self.assertEqual(self.grouping()[section_id], [git, "qcm_docker"])
        self.assertEqual(self.grouping()[None], [])
        self.place(section_id, ["qcm_docker", git])
        self.assertEqual(self.grouping()[section_id], ["qcm_docker", git])

    def test_a_module_moves_from_one_section_to_another(self):
        first, second = self.section("A"), self.section("B")
        self.place(first, ["qcm_docker"])
        self.place(second, ["qcm_docker"])
        grouping = self.grouping()
        self.assertEqual(grouping[first], [])
        self.assertEqual(grouping[second], ["qcm_docker"])
        self.place(None, ["qcm_docker"])
        self.assertEqual(self.grouping()[None], ["qcm_docker"])

    def test_deleting_a_section_keeps_its_modules(self):
        section_id = self.section("Éphémère")
        self.place(section_id, ["qcm_docker"])
        self.admin.post("/admin/qcm/sections/%d/delete" % section_id)
        self.assertEqual(self.rows(), [])
        self.assertIn("qcm_docker", self.grouping()[None])
        self.assertIn("qcm_docker", ex.MODULE_BY_KEY)

    def test_a_section_can_be_renamed(self):
        section_id = self.section("Brouillon")
        self.admin.post("/admin/qcm/sections/%d/rename" % section_id,
                        data={"title": "Docker"})
        self.assertEqual(self.rows()[0]["title"], "Docker")

    def test_only_qcm_modules_are_placed(self):
        section_id = self.section("Mélange")
        resp = self.place(section_id, [ex.module_of(un_exercice("complete")).key])
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(self.place(section_id, ["inconnu"]).status_code, 400)
        self.assertEqual(self.place(999, ["qcm_docker"]).status_code, 404)
        self.assertEqual(self.place(True, ["qcm_docker"]).status_code, 404)
        self.assertEqual(self.admin.post("/admin/api/qcm/sections/place",
                                         json={"section": section_id,
                                               "modules": "qcm_docker"})
                         .status_code, 400)

    def test_sections_require_a_teacher(self):
        anonyme = self.app.test_client()
        anonyme.post("/admin/qcm/sections", data={"title": "Pirate"})
        self.assertEqual(self.rows(), [])
        resp = anonyme.post("/admin/api/qcm/sections/place",
                            json={"section": None, "modules": ["qcm_docker"]})
        self.assertIn(resp.status_code, (302, 401, 403))

    def test_a_deleted_import_forgets_its_place(self):
        self.upload()
        git = [m.key for m in ex.MODULES if m.title == "Git : les bases"][0]
        section_id = self.section("Outils")
        self.place(section_id, [git])
        self.admin.post("/admin/qcm/%s/delete" % git)
        with self.app.app_context():
            from atelier.db import query
            self.assertIsNone(query(
                "SELECT 1 FROM qcm_placement WHERE module_key = ?", (git,),
                one=True))

    def test_handles_appear_once_a_section_exists(self):
        self.assertNotIn("drag-handle", self.admin.get("/admin/")
                         .get_data(as_text=True))
        self.section("Docker")
        html = self.admin.get("/admin/").get_data(as_text=True)
        self.assertIn("drag-handle", html)
        self.assertIn("data-move", html)

    def test_a_session_is_composed_from_a_section(self):
        section_id = self.section("Docker")
        self.place(section_id, ["qcm_docker"])
        key = ex.MODULE_BY_KEY["qcm_docker"].keys[0]
        resp = self.admin.post("/admin/sessions",
                               data={"title": "TP", "patterns": [key]})
        self.assertIn("/admin/sessions/", resp.headers["Location"])


class ExamModeTest(unittest.TestCase):
    """Mode examen : l'eleve repond, et n'apprend rien de sa reussite.

    Les tests portent sur ce que le serveur envoie, pas sur l'habillage :
    une case cachee en CSS resterait lisible dans la reponse JSON, et
    l'eleve n'a pas besoin de la page pour interroger l'API.
    """

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.app = create_app({
            "TESTING": True, "DATABASE": self.path, "SECRET_KEY": "test",
            "ADMIN_USER": "prof", "ADMIN_PASSWORD": "secret",
        })
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})
        # Les quatre modes du catalogue : compléter, prédire, diagnostiquer,
        # répondre à un QCM. Chacun a sa propre réponse à cacher.
        self.keys = [un_exercice(m) for m in
                     ("complete", "predict", "debug", "qcm")]

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    # -- utilitaires -------------------------------------------------------

    def session_on(self, exam=True, patterns=None):
        data = {"title": "Épreuve", "patterns": patterns or self.keys}
        if exam:
            data["exam_mode"] = "1"
        resp = self.admin.post("/admin/sessions", data=data)
        session_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
        self.admin.post("/admin/sessions/%d/open" % session_id)
        page = self.admin.get("/admin/sessions/%d" % session_id)
        code = page.get_data(as_text=True) \
                   .split('class="joincode mono">')[1].split("<")[0].strip()
        return session_id, code

    def join(self, code, first="Ada", last="Lovelace"):
        client = self.app.test_client()
        client.post("/join", data={"first_name": first, "last_name": last,
                                   "code": code})
        return client

    def answer(self, client, key, right=True):
        """Repond a un exercice, juste ou faux, quel que soit son mode."""
        task = client.get("/api/task/" + key).get_json()
        pattern = ex.PATTERNS[key]
        if pattern.mode == "predict":
            lignes = ex.target_rows(key, task["params"])
            body = {"answer": "\n".join(lignes) if right else "n'importe quoi"}
        elif right:
            body = {"selection": dict(pattern.ref)}
        else:
            blank_id = next(iter(pattern.blanks))
            faux = [o.id for o in pattern.blanks[blank_id][1]
                    if o.id != pattern.ref[blank_id]][0]
            body = {"selection": dict(pattern.ref, **{blank_id: faux})}
        return client.post("/api/task/%s/check" % key, json=body).get_json()

    def solved_count(self, session_id):
        """Exercices reussis, tels que l'enseignant les voit."""
        live = self.admin.get(
            "/admin/api/sessions/%d/live" % session_id).get_json()
        return live["students"][0]["solved"]

    # -- ce que l'eleve ne doit pas apprendre ------------------------------

    def test_an_exam_attempt_returns_the_output_but_no_verdict(self):
        """L'eleve voit ce que produit son code ; a lui de le comparer."""
        key = un_exercice("complete")
        _, code = self.session_on(patterns=[key])
        eleve = self.join(code)
        for right in (True, False):
            res = self.answer(eleve, key, right=right)
            self.assertIn("rows", res)
            for champ in ("ok", "diff", "target"):
                self.assertNotIn(champ, res)

    # Tout ce qui, dans une reponse du serveur, dirait « juste » ou « faux ».
    VERDICTS = ("ok", "first_time", "diff", "target", "note",
                "count_mismatch", "stakes")

    def test_no_answer_ever_carries_a_verdict(self):
        """Ni juste, ni faux, ni la cible, ni la valeur de l'exercice."""
        _, code = self.session_on()
        eleve = self.join(code)
        for key in self.keys:
            for right in (True, False):
                with self.subTest(pattern=key, juste=right):
                    res = self.answer(eleve, key, right=right)
                    self.assertTrue(res["complete"])
                    self.assertTrue(res["exam"])
                    for champ in self.VERDICTS:
                        self.assertNotIn(champ, res)

    def test_a_task_never_says_it_is_solved(self):
        _, code = self.session_on()
        eleve = self.join(code)
        for key in self.keys:
            self.answer(eleve, key)
        for key in self.keys:
            with self.subTest(pattern=key):
                task = eleve.get("/api/task/" + key).get_json()
                self.assertIsNone(task["solved"])
                self.assertIsNone(task["stakes"])
                self.assertTrue(task["answered"])
                self.assertTrue(task["exam"])
        for task in eleve.get("/api/me").get_json()["tasks"]:
            self.assertIsNone(task["solved"])
            self.assertIsNone(task["stakes"])
            self.assertTrue(task["answered"])

    def test_the_expected_output_of_a_prediction_stays_hidden(self):
        """En mode ordinaire, trouver devoile la cible. En examen, jamais."""
        key = un_exercice("predict")
        _, code = self.session_on(patterns=[key])
        eleve = self.join(code)
        self.assertIsNone(self.answer(eleve, key).get("target"))
        self.assertIsNone(eleve.get("/api/task/" + key).get_json()["target"])

    def test_the_progress_counts_answers_and_hides_the_score(self):
        _, code = self.session_on()
        eleve = self.join(code)
        self.answer(eleve, self.keys[0])
        progress = eleve.get("/api/me").get_json()["progress"]
        self.assertTrue(progress["exam"])
        self.assertEqual(progress["answered"], 1)
        self.assertEqual(progress["total"], len(self.keys))
        self.assertIsNone(progress["score"])
        self.assertIsNone(progress["solved"])
        self.assertIsNone(progress["lost"])

    def test_the_penalties_stay_visible(self):
        """L'eleve voit ce que ses sorties lui coutent : c'etait annonce."""
        _, code = self.session_on()
        eleve = self.join(code)
        for _ in range(2):
            sortie = eleve.post("/api/incident", json={"kind": "blur"})
        data = sortie.get_json()
        self.assertEqual(data["ordinal"], 2)
        self.assertEqual(data["total_penalty"], 2.0)
        self.assertEqual(data["progress"]["penalty"], 2.0)
        self.assertEqual(data["progress"]["exits"], 2)

    def test_the_final_page_gives_no_result(self):
        _, code = self.session_on()
        eleve = self.join(code)
        self.answer(eleve, self.keys[0])
        eleve.post("/api/incident", json={"kind": "blur"})
        eleve.post("/api/finish")
        page = eleve.get("/termine").get_data(as_text=True)
        self.assertIn("Questions traitées", page)
        self.assertIn("Pénalités", page)          # les sorties, elles, restent
        self.assertNotIn("/ 20", page)
        self.assertNotIn("réussi", page)
        self.assertNotIn("Détail par motif", page)

    # -- ce que l'enseignant garde -----------------------------------------

    def test_the_teacher_keeps_the_whole_truth(self):
        """Le mode examen cache a l'eleve, jamais a l'enseignant."""
        session_id, code = self.session_on()
        eleve = self.join(code)
        for key in self.keys:
            self.answer(eleve, key, right=False)
            self.answer(eleve, key, right=True)

        live = self.admin.get(
            "/admin/api/sessions/%d/live" % session_id).get_json()
        self.assertTrue(live["exam_mode"])
        copie = live["students"][0]
        self.assertEqual(copie["solved"], len(self.keys))
        # Les essais manques sont comptes — l'enseignant les lit — mais ne
        # retirent rien : la copie vaut 20, et rien n'est « perdu ».
        self.assertEqual(copie["wrong"], len(self.keys))
        self.assertEqual(copie["score"], 20.0)
        self.assertEqual(copie["lost"], 0.0)

        # Et la note est figee a la cloture, comme pour toute session.
        self.admin.post("/admin/sessions/%d/close" % session_id)
        csv_export = self.admin.get(
            "/admin/sessions/%d/export.csv" % session_id).get_data(as_text=True)
        self.assertIn("LOVELACE Ada", csv_export)

    # -- ce qu'un essai manque coute en examen : rien ---------------------

    def test_a_wrong_attempt_costs_nothing(self):
        """Sans retour, l'eleve ne peut pas chercher : on ne le sanctionne pas.

        En entrainement, epuiser les reponses ramene l'exercice a zero — la
        regle existe pour qu'on ne trouve pas la bonne en tatonnant. En
        examen l'application ne dit plus quand on tombe juste : la sanction
        n'a plus de cible.
        """
        key = un_exercice("qcm")
        session_id, code = self.session_on(patterns=[key])
        eleve = self.join(code)
        for _ in range(3):
            self.answer(eleve, key, right=False)
        self.answer(eleve, key, right=True)

        copie = self.admin.get(
            "/admin/api/sessions/%d/live" % session_id).get_json()["students"][0]
        self.assertEqual(copie["wrong"], 3)     # comptes pour l'enseignant
        self.assertEqual(copie["lost"], 0.0)    # mais gratuits
        self.assertEqual(copie["score"], 20.0)

        # Et la note figee a la cloture suit la meme regle.
        self.admin.post("/admin/sessions/%d/close" % session_id)
        fige = self.admin.get(
            "/admin/api/sessions/%d/live" % session_id).get_json()["students"][0]
        self.assertEqual(fige["score"], 20.0)

    def test_the_same_copy_is_punished_in_training(self):
        """Le contre-exemple : hors examen, ces trois essais coutent tout."""
        key = un_exercice("qcm")
        session_id, code = self.session_on(exam=False, patterns=[key])
        eleve = self.join(code)
        for _ in range(3):
            self.answer(eleve, key, right=False)
        self.answer(eleve, key, right=True)

        copie = self.admin.get(
            "/admin/api/sessions/%d/live" % session_id).get_json()["students"][0]
        self.assertEqual(copie["wrong"], 3)
        self.assertEqual(copie["score"], 0.0)   # quatre reponses, trois ratees

    def test_the_copy_is_judged_on_the_answer_it_holds(self):
        """Trouver puis changer d'avis : c'est la derniere reponse qui compte.

        Sans cela, un essai manque gratuit et une reussite acquise pour
        toujours se combineraient en une faille : essayer les quatre
        propositions garantirait le point.
        """
        for mode in ("qcm", "debug", "complete", "predict"):
            key = un_exercice(mode)
            session_id, code = self.session_on(patterns=[key])
            eleve = self.join(code, last="Mode%s" % mode)
            with self.subTest(mode=mode):
                self.answer(eleve, key, right=True)
                self.assertEqual(self.solved_count(session_id), 1)
                self.answer(eleve, key, right=False)
                self.assertEqual(self.solved_count(session_id), 0)
                # Et l'on peut revenir : rien n'est definitif avant la remise.
                self.answer(eleve, key, right=True)
                self.assertEqual(self.solved_count(session_id), 1)

    def test_exhausting_the_options_earns_nothing_by_itself(self):
        """Passer en revue les quatre propositions ne garantit pas le point."""
        key = un_exercice("qcm")
        session_id, code = self.session_on(patterns=[key])
        eleve = self.join(code)
        pattern = ex.PATTERNS[key]
        blank_id = next(iter(pattern.blanks))
        # Toutes les propositions, dans l'ordre, la bonne au milieu.
        for option in pattern.blanks[blank_id][1]:
            eleve.post("/api/task/%s/check" % key,
                       json={"selection": {blank_id: option.id}})
        derniere = pattern.blanks[blank_id][1][-1].id
        attendu = 1 if derniere == pattern.ref[blank_id] else 0
        self.assertEqual(self.solved_count(session_id), attendu)

    def test_an_emptied_answer_is_no_longer_acquired(self):
        """Vider ses menus retire l'acquis : la copie ne porte plus rien."""
        key = un_exercice("complete")
        session_id, code = self.session_on(patterns=[key])
        eleve = self.join(code)
        self.answer(eleve, key, right=True)
        self.assertEqual(self.solved_count(session_id), 1)
        vide = eleve.post("/api/task/%s/check" % key,
                          json={"selection": {}}).get_json()
        self.assertFalse(vide["complete"])
        self.assertEqual(self.solved_count(session_id), 0)

    def test_a_training_answer_stays_acquired(self):
        """Hors examen, un exercice trouve reste trouve : on peut y revenir."""
        key = un_exercice("qcm")
        session_id, code = self.session_on(exam=False, patterns=[key])
        eleve = self.join(code)
        self.answer(eleve, key, right=True)
        self.answer(eleve, key, right=False)
        self.assertEqual(self.solved_count(session_id), 1)

    def test_the_session_view_says_it_is_an_exam(self):
        session_id, _ = self.session_on()
        page = self.admin.get("/admin/sessions/%d" % session_id)
        self.assertIn("mode examen", page.get_data(as_text=True))

    # -- et sans la case cochee, rien ne change ----------------------------

    def test_an_ordinary_session_is_untouched(self):
        _, code = self.session_on(exam=False)
        eleve = self.join(code)
        self.assertFalse(eleve.get("/api/me").get_json()["exam"])
        for key in self.keys:
            with self.subTest(pattern=key):
                res = self.answer(eleve, key)
                self.assertTrue(res["ok"])
                self.assertTrue(res["first_time"])
                self.assertFalse(res["exam"])
                self.assertIsNotNone(res["stakes"])
                self.assertIsNotNone(res["progress"]["score"])
                task = eleve.get("/api/task/" + key).get_json()
                self.assertTrue(task["solved"])
        eleve.post("/api/finish")
        self.assertIn("/ 20", eleve.get("/termine").get_data(as_text=True))

    def test_exam_mode_is_off_unless_asked(self):
        _, code = self.session_on(exam=False)
        eleve = self.join(code)
        progress = eleve.get("/api/me").get_json()["progress"]
        self.assertFalse(progress["exam"])
        self.assertEqual(progress["score"], 0.0)


class RevisionModeTest(unittest.TestCase):
    """Mode revision : l'eleve peut relire son cours, sans penalite de sortie."""

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.app = create_app({
            "TESTING": True, "DATABASE": self.path, "SECRET_KEY": "test",
            "ADMIN_USER": "prof", "ADMIN_PASSWORD": "secret",
        })
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})
        self.key = un_exercice("qcm")

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    def session_on(self, revision=True, exam=False):
        data = {"title": "Révisions", "patterns": [self.key]}
        if revision:
            data["revision_mode"] = "1"
        if exam:
            data["exam_mode"] = "1"
        resp = self.admin.post("/admin/sessions", data=data)
        session_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
        self.admin.post("/admin/sessions/%d/open" % session_id)
        page = self.admin.get("/admin/sessions/%d" % session_id)
        code = page.get_data(as_text=True) \
                   .split('class="joincode mono">')[1].split("<")[0].strip()
        return session_id, code

    def join(self, code):
        client = self.app.test_client()
        client.post("/join", data={"first_name": "Ada", "last_name": "Lovelace",
                                   "code": code})
        return client

    def test_window_exits_cost_nothing(self):
        session_id, code = self.session_on()
        eleve = self.join(code)
        for _ in range(4):
            res = eleve.post("/api/incident", json={"kind": "blur"}).get_json()
            self.assertTrue(res["ignored"])
        progress = eleve.get("/api/me").get_json()["progress"]
        self.assertEqual(progress["penalty"], 0.0)
        self.assertEqual(progress["exits"], 0)
        live = self.admin.get(
            "/admin/api/sessions/%d/live" % session_id).get_json()
        self.assertEqual(live["students"][0]["penalty"], 0.0)

    def test_the_page_neither_asks_for_fullscreen_nor_watches(self):
        _, code = self.session_on()
        page = self.join(code).get("/exercice").get_data(as_text=True)
        self.assertIn("Mode révision", page)
        self.assertIn("revision: true", page)
        self.assertNotIn("Passer en plein écran", page)

    def test_the_mode_is_announced(self):
        session_id, code = self.session_on()
        self.assertIn("Session de révision",
                      self.app.test_client().get("/s/" + code)
                          .get_data(as_text=True))
        self.assertIn(">révision<", self.admin.get(
            "/admin/sessions/%d" % session_id).get_data(as_text=True))
        self.assertIn(">révision<", self.admin.get("/admin/")
                      .get_data(as_text=True))

    def test_wrong_attempts_still_count(self):
        _, code = self.session_on()
        eleve = self.join(code)
        pattern = ex.PATTERNS[self.key]
        eleve.get("/api/task/" + self.key)
        blank_id = next(iter(pattern.blanks))
        faux = [o.id for o in pattern.blanks[blank_id][1]
                if o.id != pattern.ref[blank_id]][0]
        eleve.post("/api/task/%s/check" % self.key,
                   json={"selection": dict(pattern.ref, **{blank_id: faux})})
        res = eleve.post("/api/task/%s/check" % self.key,
                         json={"selection": dict(pattern.ref)}).get_json()
        self.assertTrue(res["ok"])
        self.assertLess(res["progress"]["score"], 20.0)

    def test_revision_is_off_unless_asked(self):
        _, code = self.session_on(revision=False)
        eleve = self.join(code)
        eleve.post("/api/incident", json={"kind": "blur"})
        res = eleve.post("/api/incident", json={"kind": "blur"}).get_json()
        self.assertEqual(res["penalty"], 2.0)
        page = eleve.get("/exercice").get_data(as_text=True)
        self.assertIn("Passer en plein écran", page)
        self.assertIn("revision: false", page)

    def test_revision_and_exam_combine(self):
        _, code = self.session_on(exam=True)
        eleve = self.join(code)
        res = eleve.post("/api/incident", json={"kind": "blur"}).get_json()
        self.assertTrue(res["ignored"])
        self.assertTrue(eleve.get("/api/me").get_json()["progress"]["exam"])


class AccountsTest(unittest.TestCase):
    """Comptes enseignants : l'administrateur les cree, eux ne peuvent pas."""

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.app = create_app({
            "TESTING": True, "DATABASE": self.path, "SECRET_KEY": "test",
            "ADMIN_USER": "prof", "ADMIN_PASSWORD": "secret",
        })
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    # -- utilitaires -------------------------------------------------------

    def create(self, username="c.durand", password="motdepasse"):
        return self.admin.post("/admin/comptes",
                               data={"username": username,
                                     "password": password})

    def refusal(self, response):
        location = response.headers["Location"]
        self.assertIn("error=", location)
        return urllib.parse.unquote_plus(location.split("error=")[1])

    def signed_in(self, username="c.durand", password="motdepasse"):
        client = self.app.test_client()
        resp = client.post("/admin/login",
                           data={"username": username, "password": password})
        return client, resp

    def rows(self, sql, args=()):
        import sqlite3
        conn = sqlite3.connect(self.path)
        try:
            return conn.execute(sql, args).fetchall()
        finally:
            conn.close()

    # -- ce qu'un profil peut faire ----------------------------------------

    def test_a_profile_runs_sessions_like_the_administrator(self):
        self.create()
        prof2, resp = self.signed_in()
        self.assertEqual(resp.headers["Location"], "/admin/")

        created = prof2.post("/admin/sessions",
                             data={"title": "TP de C. Durand",
                                   "patterns": ["carre"]})
        session_id = int(created.headers["Location"].rstrip("/").split("/")[-1])
        self.assertEqual(prof2.post("/admin/sessions/%d/open" % session_id)
                         .status_code, 302)
        self.assertEqual(prof2.get("/admin/sessions/%d" % session_id)
                         .status_code, 200)
        self.assertEqual(prof2.get("/admin/api/sessions/%d/live" % session_id)
                         .status_code, 200)
        self.assertEqual(prof2.get("/admin/sessions/%d/export.csv" % session_id)
                         .status_code, 200)
        self.assertEqual(prof2.get("/admin/historique").status_code, 200)

        # La session porte le nom de son auteur : nous sommes plusieurs.
        self.assertEqual(
            self.rows("SELECT created_by FROM session")[0][0], "c.durand")
        self.assertIn("c.durand",
                      self.admin.get("/admin/").get_data(as_text=True))

    def test_a_cookie_without_an_account_name_logs_in_again(self):
        """Un cookie d'avant les comptes créerait des sessions sans auteur."""
        ancien = self.app.test_client()
        with ancien.session_transaction() as cookie:
            cookie["is_admin"] = True
        res = ancien.post("/admin/sessions",
                          data={"title": "Anonyme", "patterns": ["carre"]})
        self.assertEqual(res.status_code, 302)
        self.assertIn("/admin/login", res.headers["Location"])
        self.assertEqual(self.rows("SELECT COUNT(*) FROM session")[0][0], 0)
        self.assertEqual(ancien.get("/admin/api/sessions/1/live").status_code,
                         401)

    # -- ce qu'un profil ne peut pas faire ---------------------------------

    def test_a_profile_cannot_touch_the_accounts(self):
        self.create()
        self.create("a.martin")
        victime = self.rows(
            "SELECT id FROM teacher WHERE username = 'a.martin'")[0][0]
        prof2, _ = self.signed_in()
        self.assertEqual(prof2.get("/admin/comptes").status_code, 403)
        self.assertEqual(prof2.post("/admin/comptes",
                                    data={"username": "intrus",
                                          "password": "motdepasse"}).status_code,
                         403)
        self.assertEqual(prof2.post("/admin/comptes/%d/password" % victime,
                                    data={"password": "autrechose"}).status_code,
                         403)
        self.assertEqual(prof2.post("/admin/comptes/%d/delete" % victime)
                         .status_code, 403)
        # Aucun compte cree, aucun mot de passe change, personne supprime.
        self.assertEqual(len(self.rows("SELECT id FROM teacher")), 2)
        self.assertIsNotNone(self.signed_in("a.martin")[1]
                             .headers.get("Location"))
        self.assertEqual(self.signed_in("a.martin")[1].headers["Location"],
                         "/admin/")
        # Et le lien vers les comptes ne lui est meme pas propose.
        self.assertNotIn("/admin/comptes",
                         prof2.get("/admin/").get_data(as_text=True))

    def test_the_accounts_page_needs_a_session_at_all(self):
        anon = self.app.test_client()
        self.assertEqual(anon.get("/admin/comptes").status_code, 302)
        self.assertEqual(anon.post("/admin/comptes",
                                   data={"username": "intrus",
                                         "password": "motdepasse"}).status_code,
                         302)
        self.assertEqual(len(self.rows("SELECT id FROM teacher")), 0)

    # -- garde-fous a la creation ------------------------------------------

    def test_a_duplicate_identifier_is_refused(self):
        self.create()
        self.assertIn("déjà", self.refusal(self.create()))
        # Meme a la casse pres : deux « c.durand » seraient indiscernables.
        self.assertIn("déjà", self.refusal(self.create("C.Durand")))
        self.assertEqual(len(self.rows("SELECT id FROM teacher")), 1)

    def test_the_administrator_identifier_cannot_be_taken(self):
        self.assertIn("administrateur", self.refusal(self.create("prof")))
        self.assertIn("administrateur", self.refusal(self.create("PROF")))

    def test_a_short_password_is_refused(self):
        self.assertIn("caractères", self.refusal(self.create(password="court")))
        self.assertEqual(len(self.rows("SELECT id FROM teacher")), 0)

    def test_an_empty_identifier_is_refused(self):
        self.assertIn("obligatoire", self.refusal(self.create("   ")))

    def test_a_password_is_never_stored_in_clear(self):
        self.create(password="motdepasse")
        stored = self.rows("SELECT password_hash FROM teacher")[0][0]
        self.assertNotIn("motdepasse", stored)
        self.assertGreater(len(stored), 30)

    def test_a_wrong_password_opens_nothing(self):
        self.create()
        _, resp = self.signed_in(password="pas-le-bon")
        self.assertEqual(resp.status_code, 200)     # la page de connexion
        self.assertIn("incorrects", resp.get_data(as_text=True))

    # -- reinitialisation et suppression -----------------------------------

    def test_the_administrator_replaces_a_password(self):
        self.create()
        teacher_id = self.rows("SELECT id FROM teacher")[0][0]
        self.admin.post("/admin/comptes/%d/password" % teacher_id,
                        data={"password": "nouveau-mot"})
        self.assertEqual(self.signed_in(password="nouveau-mot")[1]
                         .headers["Location"], "/admin/")
        self.assertEqual(self.signed_in(password="motdepasse")[1].status_code,
                         200)
        court = self.admin.post("/admin/comptes/%d/password" % teacher_id,
                                data={"password": "court"})
        self.assertIn("caractères", self.refusal(court))

    def test_a_deleted_profile_cannot_sign_in_anymore(self):
        self.create()
        prof2, _ = self.signed_in()
        created = prof2.post("/admin/sessions",
                             data={"title": "TP", "patterns": ["carre"]})
        teacher_id = self.rows("SELECT id FROM teacher")[0][0]
        self.admin.post("/admin/comptes/%d/delete" % teacher_id)
        self.assertEqual(len(self.rows("SELECT id FROM teacher")), 0)
        self.assertEqual(self.signed_in()[1].status_code, 200)
        # Sa session reste : elle porte les copies des eleves.
        self.assertEqual(len(self.rows("SELECT id FROM session")), 1)
        self.assertIsNotNone(created)

    def test_deleting_an_unknown_account_says_so(self):
        self.assertIn("introuvable",
                      self.refusal(self.admin.post("/admin/comptes/404/delete")))

    def test_the_environment_administrator_is_not_in_the_list(self):
        self.create()
        page = self.admin.get("/admin/comptes").get_data(as_text=True)
        self.assertIn("c.durand", page)
        self.assertIn("ATELIER_ADMIN_USER", page)
        self.assertNotIn("<td class=\"strong\">prof</td>", page)


class MigrationTest(unittest.TestCase):
    """Une base deja deployee doit survivre a l'ajout d'une colonne."""

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        os.remove(self.path)

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    def _old_database(self):
        """Le schéma courant, privé des colonnes ajoutées après coup."""
        import sqlite3
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "atelier", "schema.sql"),
                  encoding="utf-8") as fh:
            schema = fh.read()

        # Le rattrapage se fait par (table, colonne) : on ne retire la ligne
        # que de la table concernée. Une même colonne peut exister dans deux
        # tables — `created_by` est sur `session` comme sur `teacher`.
        retirer = {(t, c) for t, c, _decl in db.ADDED_COLUMNS}
        table, gardees = None, []
        marqueur = "CREATE TABLE IF NOT EXISTS "
        for line in schema.splitlines():
            nu = line.strip()
            if nu.startswith(marqueur):
                table = nu[len(marqueur):].split("(")[0].strip()
            if (table, nu.split(" ")[0]) not in retirer:
                gardees.append(line)
        schema = "\n".join(gardees)

        conn = sqlite3.connect(self.path)
        conn.executescript(schema)
        conn.execute("""INSERT INTO session (code, title, patterns, created_at)
                        VALUES ('ABC123', 'ancienne', '["carre"]', '2026-01-01')""")
        conn.execute("""INSERT INTO student (session_id, first_name, last_name,
                                             token, joined_at)
                        VALUES (1, 'Ada', 'Lovelace', 'jeton', '2026-01-01')""")
        conn.execute("""INSERT INTO task (student_id, pattern_key, position,
                                          params, attempts, solved)
                        VALUES (1, 'carre', 0, '{"n": 4}', 5, 1)""")
        conn.commit()
        conn.close()

    def _columns(self, table="task"):
        import sqlite3
        conn = sqlite3.connect(self.path)
        try:
            return [row[1] for row in
                    conn.execute("PRAGMA table_info(%s)" % table)]
        finally:
            conn.close()

    def test_a_missing_column_is_added_without_losing_anything(self):
        self._old_database()
        self.assertNotIn("wrong_attempts", self._columns())

        app = create_app({"TESTING": True, "DATABASE": self.path,
                          "SECRET_KEY": "test", "ADMIN_USER": "prof",
                          "ADMIN_PASSWORD": "secret"})
        self.assertIn("wrong_attempts", self._columns())

        import sqlite3
        conn = sqlite3.connect(self.path)
        row = conn.execute(
            "SELECT attempts, solved, wrong_attempts FROM task").fetchone()
        conn.close()
        # Les copies d'avant ne sont pas sanctionnées rétroactivement.
        self.assertEqual(row, (5, 1, 0))

        # Idempotent : un deuxième démarrage ne rejoue pas l'ajout.
        create_app({"TESTING": True, "DATABASE": self.path,
                    "SECRET_KEY": "test", "ADMIN_USER": "prof",
                    "ADMIN_PASSWORD": "secret"})
        self.assertEqual(self._columns().count("wrong_attempts"), 1)
        self.assertIsNotNone(app)


    def test_the_session_columns_arrive_on_an_existing_base(self):
        """Une base d'avant le mode examen doit l'acquerir, sans rien perdre."""
        self._old_database()
        self.assertNotIn("exam_mode", self._columns("session"))
        self.assertNotIn("created_by", self._columns("session"))

        create_app({"TESTING": True, "DATABASE": self.path,
                    "SECRET_KEY": "test", "ADMIN_USER": "prof",
                    "ADMIN_PASSWORD": "secret"})
        self.assertIn("exam_mode", self._columns("session"))
        self.assertIn("created_by", self._columns("session"))
        self.assertIn("revision_mode", self._columns("session"))
        # Les listes d'avant la récupération d'e-mails restent des listes
        # de classe, sans adresse.
        self.assertIn("kind", self._columns("roster"))
        self.assertIn("email", self._columns("roster_entry"))

        import sqlite3
        conn = sqlite3.connect(self.path)
        row = conn.execute(
            "SELECT title, exam_mode, created_by FROM session").fetchone()
        conn.close()
        # Les sessions d'avant ne basculent pas en examen par surprise.
        self.assertEqual(row, ("ancienne", 0, ""))

    def test_the_accounts_table_appears_on_an_existing_base(self):
        """La table des comptes manque a une base d'avant : elle est creee."""
        import sqlite3
        self._old_database()
        # `_old_database` rejoue le schema courant : la table des comptes y
        # est. On la retire pour retrouver une base d'avant leur arrivee.
        conn = sqlite3.connect(self.path)
        conn.execute("DROP TABLE teacher")
        conn.commit()
        conn.close()
        self.assertEqual(self._columns("teacher"), [])

        app = create_app({"TESTING": True, "DATABASE": self.path,
                          "SECRET_KEY": "test", "ADMIN_USER": "prof",
                          "ADMIN_PASSWORD": "secret"})
        self.assertIn("password_hash", self._columns("teacher"))

        # Et l'administrateur peut y creer un compte des ce demarrage.
        client = app.test_client()
        client.post("/admin/login",
                    data={"username": "prof", "password": "secret"})
        resp = client.post("/admin/comptes", data={"username": "c.durand",
                                                   "password": "motdepasse"})
        self.assertIn("ok=", resp.headers["Location"])


class EnvFileTest(unittest.TestCase):
    """Le deploiement depose un .env : create_app doit le lire."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.env_path = os.path.join(self.dir, ".env")
        self.saved = dict(os.environ)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.saved)
        shutil.rmtree(self.dir, ignore_errors=True)

    def write(self, text):
        with open(self.env_path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def test_values_are_loaded(self):
        self.write("ATELIER_ADMIN_USER=prof\nATELIER_ADMIN_PASSWORD=motdepasse\n")
        os.environ.pop("ATELIER_ADMIN_USER", None)
        os.environ.pop("ATELIER_ADMIN_PASSWORD", None)
        loaded = load_env_file(self.env_path)
        self.assertEqual(sorted(loaded),
                         ["ATELIER_ADMIN_PASSWORD", "ATELIER_ADMIN_USER"])
        self.assertEqual(os.environ["ATELIER_ADMIN_USER"], "prof")

    def test_existing_environment_wins(self):
        self.write("ATELIER_ADMIN_USER=du-fichier\n")
        os.environ["ATELIER_ADMIN_USER"] = "de-l-environnement"
        self.assertEqual(load_env_file(self.env_path), [])
        self.assertEqual(os.environ["ATELIER_ADMIN_USER"], "de-l-environnement")

    def test_comments_blank_lines_and_quotes(self):
        self.write('# un commentaire\n\n'
                   'ATELIER_ADMIN_USER="entre guillemets"\n'
                   "ATELIER_ADMIN_PASSWORD='simples'\n"
                   'ligne_sans_egal\n')
        for name in ("ATELIER_ADMIN_USER", "ATELIER_ADMIN_PASSWORD"):
            os.environ.pop(name, None)
        load_env_file(self.env_path)
        self.assertEqual(os.environ["ATELIER_ADMIN_USER"], "entre guillemets")
        self.assertEqual(os.environ["ATELIER_ADMIN_PASSWORD"], "simples")

    def test_missing_file_is_not_an_error(self):
        self.assertEqual(load_env_file(os.path.join(self.dir, "absent")), [])

    def test_create_app_reads_the_file(self):
        self.write("ATELIER_SECRET_KEY=cle-venue-du-fichier\n"
                   "ATELIER_ADMIN_USER=prof\n"
                   "ATELIER_ADMIN_PASSWORD=secret\n")
        for name in ("ATELIER_SECRET_KEY", "ATELIER_ADMIN_USER",
                     "ATELIER_ADMIN_PASSWORD"):
            os.environ.pop(name, None)
        os.environ["ATELIER_ENV_FILE"] = self.env_path
        os.environ["ATELIER_DATABASE"] = os.path.join(self.dir, "t.sqlite")
        app = create_app()
        self.assertEqual(app.config["SECRET_KEY"], "cle-venue-du-fichier")
        self.assertEqual(app.config["ADMIN_USER"], "prof")

        # Et l'enseignant peut effectivement se connecter avec ces valeurs.
        client = app.test_client()
        resp = client.post("/admin/login",
                           data={"username": "prof", "password": "secret"})
        self.assertEqual(resp.headers["Location"], "/admin/")


class ScoringTest(unittest.TestCase):

    def test_penalty_table(self):
        self.assertEqual(scoring.penalty_for(1), 0.0)
        self.assertEqual(scoring.penalty_for(2), 2.0)
        self.assertEqual(scoring.penalty_for(3), 3.0)
        self.assertEqual(scoring.penalty_for(9), 3.0)

    def test_bounds(self):
        self.assertEqual(scoring.final_score([1.0] * 8, 8, 0), 20.0)
        self.assertEqual(scoring.final_score([], 8, 0), 0.0)
        self.assertEqual(scoring.final_score([1.0] * 4, 8, 20), 0.0)
        self.assertEqual(scoring.final_score([], 0, 0), 0.0)

    def test_a_failed_attempt_eats_a_share_of_the_exercise(self):
        """Quatre réponses possibles, trois fausses : un tiers par essai."""
        self.assertEqual(scoring.kept_share(4, 0), 1.0)
        self.assertAlmostEqual(scoring.kept_share(4, 1), 2 / 3)
        self.assertAlmostEqual(scoring.kept_share(4, 2), 1 / 3)
        self.assertEqual(scoring.kept_share(4, 3), 0.0)

    def test_the_share_follows_the_number_of_possible_answers(self):
        """Plus l'exercice offre de réponses, moins un essai coûte cher."""
        self.assertAlmostEqual(scoring.kept_share(16, 1), 14 / 15)
        self.assertEqual(scoring.kept_share(16, 15), 0.0)
        # Quinze réponses fausses au lieu de trois : l'essai coûte cinq
        # fois moins cher sur le même exercice.
        self.assertAlmostEqual(scoring.attempt_cost(8, 4),
                               5 * scoring.attempt_cost(8, 16))

    def test_trying_every_answer_earns_nothing(self):
        """Épuiser les réponses ramène l'exercice à zéro, jamais au-dessous."""
        for choices in (4, 16):
            for wrong in range(choices - 1, choices + 8):
                with self.subTest(choices=choices, wrong=wrong):
                    self.assertEqual(scoring.kept_share(choices, wrong), 0.0)

    def test_wrong_attempts_can_be_ignored_altogether(self):
        """Regime du mode examen : la reussite garde sa valeur pleine."""
        def quatre(_key):
            return 4

        taches = [{"pattern_key": "x", "wrong_attempts": 3, "solved": 1},
                  {"pattern_key": "x", "wrong_attempts": 0, "solved": 1},
                  {"pattern_key": "x", "wrong_attempts": 9, "solved": 0}]
        self.assertEqual(scoring.shares_of(taches, quatre), [0.0, 1.0])
        self.assertEqual(scoring.shares_of(taches, quatre, count_wrong=False),
                         [1.0, 1.0])
        # Un exercice jamais trouve ne rapporte rien dans les deux regimes.
        self.assertEqual(
            scoring.base_score(
                scoring.shares_of(taches, quatre, count_wrong=False), 3),
            round(20.0 * 2 / 3, 2))

    def test_the_cost_is_proportional_to_the_value_of_an_exercise(self):
        """Le même exercice coûte moins cher dans une session plus longue."""
        self.assertEqual(scoring.attempt_cost(4, 4), 5.0 / 3)
        self.assertEqual(scoring.attempt_cost(8, 4), 2.5 / 3)
        self.assertEqual(scoring.exercise_value(8), 2.5)
        self.assertEqual(scoring.exercise_value(0), 0.0)


class LinuxTest(unittest.TestCase):
    """Le chapitre Linux : des commandes, et leur vraie sortie.

    Les sorties attendues ci-dessous ont été relevées sur un vrai shell
    GNU, puis recopiées ici. Un exercice qui simule mal ce que fait une
    commande enseigne une chose fausse, et l'élève le découvrira dans
    son terminal.
    """

    LINUX_KEYS = ("lx_caches", "lx_un_par_ligne", "lx_parent", "lx_compter", "lx_fin_journal",
                  "lx_ranger", "lx_ajouter", "lx_chercher", "lx_colonne",
                  "lx_trier", "lx_dedoublonner", "lx_palmares",
                  "lx_chmod_octal", "lx_chmod_symbolique", "lx_trouver",
                  "lx_menage", "lx_args", "lx_enchainer", "lx_remplacer",
                  "lx_total", "lx_pour_chaque", "lx_jeu_lignes",
                  "lx_jeu_ornements", "lx_jeu_liste", "lx_jeu_merlin",
                  "lx_jeu_grep", "lx_jeu_dette", "lx_jeu_rubis")

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.app = create_app({
            "TESTING": True,
            "DATABASE": self.path,
            "SECRET_KEY": "test",
            "ADMIN_USER": "prof",
            "ADMIN_PASSWORD": "secret",
        })
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    def chapitre(self):
        for chapter in ex.CHAPTERS:
            if chapter.key == "linux":
                return chapter
        raise AssertionError("pas de chapitre Linux")

    def test_the_chapter_holds_five_modules(self):
        chapitre = self.chapitre()
        self.assertEqual([m.key for m in chapitre.modules],
                         ["linux_fichiers", "linux_filtres", "linux_droits",
                          "linux_shell", "linux_jeux"])
        for module in chapitre.modules:
            for key in module.keys:
                self.assertIn(key, ex.PATTERNS, key)

    def test_the_chapter_covers_every_difficulty(self):
        """Des exercices faciles, moyens et difficiles, pas un seul palier."""
        niveaux = {ex.PATTERNS[k].level
                   for m in self.chapitre().modules for k in m.keys}
        self.assertEqual(niveaux, set(ex.LEVELS))

    def test_the_chapter_uses_the_four_modes(self):
        modes = {ex.PATTERNS[k].mode
                 for m in self.chapitre().modules for k in m.keys}
        self.assertEqual(modes, {"complete", "debug", "predict", "qcm"})

    def test_every_exercise_shows_a_session_or_a_script(self):
        """Un bloc commence par une invite, ou c'est un script à lire.

        Les questions de cours n'ont pas de bloc : l'énoncé suffit.
        """
        for module in self.chapitre().modules:
            for key in module.keys:
                if ex.PATTERNS[key].mode == "qcm":
                    continue
                with self.subTest(exercice=key):
                    tpl = ex.PATTERNS[key].tpl
                    self.assertTrue(tpl.startswith("$ ")
                                    or tpl.startswith("#!/bin/bash"), tpl[:20])

    def test_every_session_explains_how_to_read_itself(self):
        """L'élève qui ne voit qu'un exercice doit savoir lire le bloc."""
        for module in self.chapitre().modules:
            for key in module.keys:
                pattern = ex.PATTERNS[key]
                if pattern.mode != "complete":
                    continue        # diagnostic et prédiction : un script,
                                    # ou un rappel qui leur est propre
                with self.subTest(exercice=key):
                    self.assertIn("session de terminal", pattern.lesson[0])

    def test_predictions_explain_the_session_not_c_loops(self):
        """Le rappel par défaut parle des boucles C : hors sujet ici."""
        for module in self.chapitre().modules:
            for key in module.keys:
                pattern = ex.PATTERNS[key]
                if pattern.mode != "predict":
                    continue
                with self.subTest(exercice=key):
                    self.assertIn("session de terminal", pattern.lesson[0])
                    self.assertIn("rejouez", pattern.lesson[1])
                    self.assertNotIn("exercices d'entrée",
                                     " ".join(pattern.lesson))

    def test_listing_the_hidden_entries(self):
        self.assertEqual(
            ex.target_rows("lx_caches", {"g": 0, **ex.PATTERNS["lx_caches"]
                                         .derive({"g": 0})}),
            [".", "..", ".bashrc", ".config", "notes.txt", "rapport.pdf"])

    def test_one_name_per_line_is_not_the_long_listing(self):
        """`-1` (chiffre un) et `-l` (lettre L) : sorties validées sur GNU ls."""
        params = dict(g=0, **ex.PATTERNS["lx_un_par_ligne"].derive({"g": 0}))
        self.assertEqual(ex.target_rows("lx_un_par_ligne", params),
                         ["notes.txt", "rapport.pdf"])
        self.assertEqual(
            ex.build_rows("lx_un_par_ligne", params, {"cmd": "b"}),
            ["total 8",
             "-rw-r--r-- 1 ada ada  812 Sep 12 10:15 notes.txt",
             "-rw-r--r-- 1 ada ada 3406 Sep 18 16:40 rapport.pdf"])

    def test_counting_the_lines_of_a_file(self):
        params = dict(g=0, **ex.PATTERNS["lx_compter"].derive({"g": 0}))
        self.assertEqual(ex.target_rows("lx_compter", params),
                         ["4 courses.txt"])

    def test_moving_a_file_into_another_directory(self):
        params = dict(g=0, n=1,
                      **ex.PATTERNS["lx_ranger"].derive({"g": 0, "n": 1}))
        self.assertEqual(ex.target_rows("lx_ranger", params),
                         [".:", "agenda.txt", "sauvegarde", "",
                          "sauvegarde:", "rapport.txt"])

    def test_the_ranking_pipeline_counts_and_sorts(self):
        """sort | uniq -c | sort -rn | head : comptes alignés sur 7 colonnes."""
        params = dict(g=0, **ex.PATTERNS["lx_palmares"].derive({"g": 0}))
        self.assertEqual(ex.target_rows("lx_palmares", params),
                         ["      4 lyon", "      3 paris", "      2 nice"])

    def test_a_symbolic_chmod_only_touches_what_it_names(self):
        tirage = {"g": 0, "d": 0}
        params = dict(tirage,
                      **ex.PATTERNS["lx_chmod_symbolique"].derive(tirage))
        self.assertEqual(
            ex.target_rows("lx_chmod_symbolique", params),
            ["-rwxrw-r-- 1 ada ada 128 Sep 22 12:28 sauvegarde.sh"])

    def test_find_descends_where_a_star_does_not(self):
        params = dict(g=0, **ex.PATTERNS["lx_trouver"].derive({"g": 0}))
        self.assertEqual(ex.target_rows("lx_trouver", params),
                         ["./erreurs.log", "./src/debug.log"])

    def test_an_unquoted_variable_is_split_on_its_spaces(self):
        tirage = {"g": 0, "n": 2}
        params = dict(tirage,
                      **ex.PATTERNS["lx_bug_guillemets"].derive(tirage))
        self.assertEqual(ex.target_rows("lx_bug_guillemets", params),
                         ["2 rapport final.txt"])
        self.assertEqual(ex.broken_rows("lx_bug_guillemets", params),
                         ["wc: rapport: No such file or directory",
                          "wc: final.txt: No such file or directory",
                          "0 total"])

    def test_a_menu_never_names_a_file_the_draw_can_rename(self):
        """Une option est un texte figé : elle ne suit pas le tirage.

        Si un menu propose `sort liste.txt`, le fichier doit s'appeler
        ainsi dans **tous** les tirages — ou dans aucun, pour un fichier
        qu'on cite justement parce qu'il n'existe pas. Un nom qui change
        d'un élève à l'autre donnerait une commande qui ne parle pas du
        fichier montré.
        """
        nom_de_fichier = re.compile(r"\b[a-z0-9_]+\.[a-z]+\b")
        for key in self.LINUX_KEYS:
            pattern = ex.PATTERNS[key]
            cites = {mot
                     for _label, options in pattern.blanks.values()
                     for opt in options
                     for mot in nom_de_fichier.findall(opt.c)}
            for nom in cites:
                presences = {nom in ex.render_code(key, params,
                                                   dict(pattern.ref))
                             for params in tirages(pattern)}
                with self.subTest(exercice=key, fichier=nom):
                    self.assertEqual(len(presences), 1, nom)

    def test_a_linux_exercise_is_solved_like_any_other(self):
        resp = self.admin.post("/admin/sessions", data={
            "title": "TP Linux", "patterns": ["lx_chercher", "carre"]})
        session_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
        self.admin.post("/admin/sessions/%d/open" % session_id)
        page = self.admin.get("/admin/sessions/%d" % session_id) \
                         .get_data(as_text=True)
        code = page.split('class="joincode mono">')[1].split("<")[0].strip()
        client = self.app.test_client()
        client.post("/join", data={"first_name": "Ada",
                                   "last_name": "Lovelace", "code": code})
        task = client.get("/api/task/lx_chercher").get_json()
        self.assertEqual(task["module"], "Filtrer, trier, compter")
        verdict = client.post("/api/task/lx_chercher/check",
                              json={"selection": {"cmd": "a"}}).get_json()
        self.assertTrue(verdict["ok"])

    def test_the_run_button_speaks_the_language_of_its_chapter(self):
        """On compile un programme, on exécute une commande."""
        resp = self.admin.post("/admin/sessions", data={
            "title": "TP mixte", "patterns": ["lx_chercher", "carre"]})
        session_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
        self.admin.post("/admin/sessions/%d/open" % session_id)
        page = self.admin.get("/admin/sessions/%d" % session_id) \
                         .get_data(as_text=True)
        code = page.split('class="joincode mono">')[1].split("<")[0].strip()
        client = self.app.test_client()
        client.post("/join", data={"first_name": "Ada",
                                   "last_name": "Lovelace", "code": code})
        self.assertEqual(client.get("/api/task/carre").get_json()["action"],
                         "Compiler et exécuter")
        self.assertEqual(
            client.get("/api/task/lx_chercher").get_json()["action"],
            "Exécuter la commande")


class ReseauTest(unittest.TestCase):
    """Le chapitre Réseau : des fiches de calcul, et leur vrai résultat.

    Les calculs de l'application sont faits bit à bit, comme sur papier.
    Ils sont confrontés ici au module `ipaddress` de la bibliothèque
    standard, pour chaque tirage : une fiche qui annoncerait un faux
    réseau enseignerait une chose fausse.
    """

    RESEAU_KEYS = ("net_reseau", "net_hotes", "net_diffusion",
                   "net_meme_reseau", "net_decoupage", "net_masque_coupe",
                   "net_bug_passerelle", "net_bug_plan", "net_predire_hotes",
                   "net_predire_masque")

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.app = create_app({
            "TESTING": True,
            "DATABASE": self.path,
            "SECRET_KEY": "test",
            "ADMIN_USER": "prof",
            "ADMIN_PASSWORD": "secret",
        })
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    def chapitre(self):
        for chapter in ex.CHAPTERS:
            if chapter.key == "reseau":
                return chapter
        raise AssertionError("pas de chapitre Réseau")

    @staticmethod
    def net(adresse, prefixe):
        return ipaddress.ip_network("%s/%d" % (adresse, prefixe), strict=False)

    def test_the_chapter_holds_the_masks_module(self):
        chapitre = self.chapitre()
        self.assertEqual([m.key for m in chapitre.modules], ["reseau_masques"])
        self.assertEqual(ex.MODULE_BY_KEY["reseau_masques"].title,
                         "Masques réseau")
        self.assertEqual(tuple(ex.MODULE_BY_KEY["reseau_masques"].keys),
                         self.RESEAU_KEYS)

    def test_the_chapter_covers_every_difficulty(self):
        """Des exercices faciles, moyens et difficiles, pas un seul palier."""
        niveaux = {ex.PATTERNS[k].level
                   for m in self.chapitre().modules for k in m.keys}
        self.assertEqual(niveaux, set(ex.LEVELS))

    def test_the_chapter_uses_the_three_modes(self):
        modes = {ex.PATTERNS[k].mode
                 for m in self.chapitre().modules for k in m.keys}
        self.assertEqual(modes, {"complete", "debug", "predict"})

    def test_every_sheet_explains_how_to_read_itself(self):
        """L'élève qui ne voit qu'un exercice doit savoir lire la fiche."""
        for key in self.RESEAU_KEYS:
            pattern = ex.PATTERNS[key]
            if pattern.mode != "complete":
                continue
            with self.subTest(exercice=key):
                self.assertIn("fiche de calcul", pattern.lesson[0])

    def test_nothing_speaks_of_programs_or_loops(self):
        """Une fiche d'adressage n'est ni un programme ni une boucle."""
        for key in self.RESEAU_KEYS:
            pattern = ex.PATTERNS[key]
            with self.subTest(exercice=key):
                self.assertNotIn("programme", pattern.brief)
                self.assertNotIn("boucle", " ".join(pattern.lesson))

    def test_the_bitwise_helpers_agree_with_ipaddress(self):
        from atelier.modules import reseau_commun as rc
        for adresse in ("192.168.1.37", "10.1.200.33", "172.20.130.250",
                        "0.0.0.0", "255.255.255.255"):
            for prefixe in range(0, 33):
                net = self.net(adresse, prefixe)
                masque = str(net.netmask)
                with self.subTest(adresse=adresse, prefixe=prefixe):
                    self.assertEqual(rc.pointee(rc.masque(prefixe)), masque)
                    self.assertEqual(rc.prefixe(masque), prefixe)
                    self.assertEqual(rc.reseau(adresse, masque),
                                     str(net.network_address))
                    self.assertEqual(rc.diffusion(adresse, masque),
                                     str(net.broadcast_address))
        for prefixe in range(16, 31):    # plus court, trop long à énumérer
            self.assertEqual(rc.hotes(prefixe),
                             len(list(self.net("10.0.0.0", prefixe).hosts())))

    def attendu(self, key, p):
        """La cible de l'exercice, recalculée avec `ipaddress`."""
        if key == "net_reseau":
            return ["Réseau : %s" % self.net(p["ip"], 24).network_address]
        if key in ("net_hotes", "net_predire_hotes"):
            return ["Hôtes : %d" % (self.net("192.168.1.0", p["p"])
                                    .num_addresses - 2)]
        if key == "net_diffusion":
            net = ipaddress.ip_network("%s/%s" % (p["ip"], p["masque"]),
                                       strict=False)
            return ["Diffusion : %s" % net.broadcast_address]
        if key == "net_meme_reseau":
            a = self.net(p["a"], 26)
            return ["%s : %s" % (v, "même réseau"
                                 if ipaddress.ip_address(v) in a
                                 else "autre réseau")
                    for v in p["voisins"]]
        if key == "net_decoupage":
            net = self.net("192.168.%d.0" % p["c"], 24)
            return ["%s à %s" % (s.network_address, s.broadcast_address)
                    for s in net.subnets(new_prefix=26)]
        if key in ("net_masque_coupe", "net_predire_masque"):
            net = self.net(p["ip"], 20)
            return ["Réseau : %s" % net.network_address,
                    "Diffusion : %s" % net.broadcast_address]
        if key == "net_bug_passerelle":
            net = self.net("192.168.%d.0" % p["c"], 24)
            passerelle = ipaddress.ip_address("192.168.%d.254" % p["c"])
            self.assertIn(ipaddress.ip_address(
                "192.168.%d.%d" % (p["c"], p["d"])), net)
            return ["Réseau : %s" % net.network_address,
                    "Diffusion : %s" % net.broadcast_address,
                    "Passerelle : %s" % ("joignable" if passerelle in net
                                         else "hors du réseau")]
        if key == "net_bug_plan":
            # Le plan voulu : le routeur en avant-dernière adresse, la
            # dernière d'un /27 étant sa diffusion.
            net = self.net("192.168.%d.%d" % (p["c"], p["base"]), 27)
            voulu = [p["s1"], p["s2"], p["s3"], p["r"] - 1]
            hotes = set(net.hosts())
            return ["%s : %s" % (nom, "adresse valable"
                                 if ipaddress.ip_address(
                                     "192.168.%d.%d" % (p["c"], x)) in hotes
                                 else "adresse refusée")
                    for nom, x in zip(("Serveur 1", "Serveur 2", "Serveur 3",
                                       "Routeur"), voulu)]
        raise AssertionError(key)

    def test_every_target_agrees_with_ipaddress_for_every_draw(self):
        for key in self.RESEAU_KEYS:
            pattern = ex.PATTERNS[key]
            for params in tirages(pattern):
                with self.subTest(exercice=key, tirage=params):
                    self.assertEqual(ex.target_rows(key, params),
                                     self.attendu(key, params))

    def test_every_wrong_mask_is_a_real_prefix(self):
        """Un distracteur est un masque valable : des 1, puis des 0."""
        from atelier.modules import reseau_commun as rc
        for key in ("net_reseau", "net_meme_reseau", "net_masque_coupe"):
            for option in ex.PATTERNS[key].blanks["masque"][1]:
                with self.subTest(exercice=key, masque=option.c):
                    prefixe = rc.prefixe(option.c)
                    self.assertEqual(rc.pointee(rc.masque(prefixe)), option.c)

    def test_the_debug_outputs_are_those_of_the_faulty_sheet(self):
        """L'obtenu est ce que donne vraiment la fiche fautive."""
        for params in tirages(ex.PATTERNS["net_bug_passerelle"]):
            poste = "192.168.%d.%d" % (params["c"], params["d"])
            net = self.net(poste, 25)
            passerelle = ipaddress.ip_address("192.168.%d.254" % params["c"])
            with self.subTest(tirage=params):
                self.assertEqual(
                    ex.broken_rows("net_bug_passerelle", params),
                    ["Réseau : %s" % net.network_address,
                     "Diffusion : %s" % net.broadcast_address,
                     "Passerelle : %s" % ("joignable" if passerelle in net
                                          else "hors du réseau")])
        for params in tirages(ex.PATTERNS["net_bug_plan"]):
            net = self.net("192.168.%d.%d" % (params["c"], params["base"]), 27)
            with self.subTest(tirage=params):
                self.assertEqual(params["r"], net.broadcast_address.packed[3])
                self.assertEqual(ex.broken_rows("net_bug_plan", params)[-1],
                                 "Routeur : adresse de diffusion, refusée")

    def test_a_network_in_slash_24(self):
        params = dict(g=0, **ex.PATTERNS["net_reseau"].derive({"g": 0}))
        self.assertEqual(ex.target_rows("net_reseau", params),
                         ["Réseau : 192.168.1.0"])

    def test_a_slash_20_cuts_the_third_octet(self):
        params = dict(g=1, **ex.PATTERNS["net_masque_coupe"].derive({"g": 1}))
        self.assertEqual(ex.target_rows("net_masque_coupe", params),
                         ["Réseau : 10.1.192.0", "Diffusion : 10.1.207.255"])

    def test_a_slash_24_splits_into_four(self):
        params = dict(g=1, **ex.PATTERNS["net_decoupage"].derive({"g": 1}))
        self.assertEqual(ex.target_rows("net_decoupage", params),
                         ["192.168.42.0 à 192.168.42.63",
                          "192.168.42.64 à 192.168.42.127",
                          "192.168.42.128 à 192.168.42.191",
                          "192.168.42.192 à 192.168.42.255"])

    def test_a_network_exercise_is_solved_like_any_other(self):
        resp = self.admin.post("/admin/sessions", data={
            "title": "TP Réseau", "patterns": ["net_reseau", "carre"]})
        session_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
        self.admin.post("/admin/sessions/%d/open" % session_id)
        page = self.admin.get("/admin/sessions/%d" % session_id) \
                         .get_data(as_text=True)
        code = page.split('class="joincode mono">')[1].split("<")[0].strip()
        client = self.app.test_client()
        client.post("/join", data={"first_name": "Ada",
                                   "last_name": "Lovelace", "code": code})
        task = client.get("/api/task/net_reseau").get_json()
        self.assertEqual(task["module"], "Masques réseau")
        self.assertEqual(task["action"], "Lancer le calcul")
        verdict = client.post("/api/task/net_reseau/check",
                              json={"selection": {"masque": "b"}}).get_json()
        self.assertFalse(verdict["ok"])
        verdict = client.post("/api/task/net_reseau/check",
                              json={"selection": {"masque": "a"}}).get_json()
        self.assertTrue(verdict["ok"])


class ChargeTest(unittest.TestCase):
    """Ce que chaque requête coûte à la base.

    L'hébergement monte le disque par le réseau : une écriture SQLite y
    prend un verrou exclusif et coûte cent fois ce qu'elle coûte ici.
    Avec trente copies qui sondent en boucle, le nombre de requêtes SQL
    par sondage n'est pas un détail d'implémentation, c'est un budget.
    """

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.app = create_app({
            "TESTING": True,
            "DATABASE": self.path,
            "SECRET_KEY": "test",
            "ADMIN_USER": "prof",
            "ADMIN_PASSWORD": "secret",
        })
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})
        resp = self.admin.post("/admin/sessions", data={
            "title": "TP", "patterns": ["ligne", "lx_chercher"]})
        self.session_id = int(
            resp.headers["Location"].rstrip("/").split("/")[-1])
        self.admin.post("/admin/sessions/%d/open" % self.session_id)
        page = self.admin.get("/admin/sessions/%d" % self.session_id) \
                         .get_data(as_text=True)
        code = page.split('class="joincode mono">')[1].split("<")[0].strip()
        self.client = self.app.test_client()
        self.client.post("/join", data={"first_name": "Ada",
                                        "last_name": "Lovelace",
                                        "code": code})

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    def sql(self, appel):
        """Les ordres SQL qu'une requête HTTP envoie à la base."""
        vus = []
        vrai_connect = sqlite3.connect

        def espion(*args, **kwargs):
            conn = vrai_connect(*args, **kwargs)
            conn.set_trace_callback(
                lambda ordre: vus.append(" ".join(ordre.split())))
            return conn

        sqlite3.connect = espion
        try:
            appel()
        finally:
            sqlite3.connect = vrai_connect
        return vus

    @staticmethod
    def ecritures(ordres):
        return [o for o in ordres
                if o.split(" ")[0].upper() in ("INSERT", "UPDATE", "DELETE")]

    def last_seen(self):
        with self.app.app_context():
            return db.query("SELECT last_seen_at FROM student WHERE id = 1",
                            one=True)["last_seen_at"]

    def set_last_seen(self, secondes):
        with self.app.app_context():
            db.execute("UPDATE student SET last_seen_at = ? WHERE id = 1",
                       (db.ago(secondes),))

    def test_a_recent_activity_is_not_rewritten(self):
        """Réécrire la même seconde à chaque tour ne dit rien de plus.

        L'ordre part quand même, mais il ne trouve aucune ligne : SQLite
        ne salit aucune page, ne prend pas le verrou d'écriture et n'a
        rien à confirmer sur le disque. C'est là qu'est l'économie.
        """
        self.set_last_seen(10)          # bien en deçà de SEEN_INTERVAL
        avant = self.last_seen()
        self.client.post("/api/heartbeat")
        self.assertEqual(self.last_seen(), avant)

    def test_an_old_activity_is_written_again(self):
        self.set_last_seen(student.SEEN_INTERVAL + 60)
        avant = self.last_seen()
        self.client.post("/api/heartbeat")
        self.assertGreater(self.last_seen(), avant)

    def test_the_heartbeat_says_when_the_session_is_over(self):
        """Un seul sondage sur la page : il doit porter la clôture aussi."""
        vivant = self.client.post("/api/heartbeat").get_json()
        self.assertEqual(vivant["session_status"], "open")
        self.admin.post("/admin/sessions/%d/close" % self.session_id)
        fini = self.client.post("/api/heartbeat").get_json()
        self.assertEqual(fini["session_status"], "closed")

    def test_the_progress_reads_the_tasks_only_once(self):
        lectures = [o for o in self.sql(lambda: self.client.get("/api/me"))
                    if "FROM task WHERE student_id" in o]
        self.assertEqual(len(lectures), 1, lectures)

    def test_the_student_flood_does_not_recheck_the_catalogue(self):
        """L'empreinte du catalogue ne bouge pas pendant une épreuve."""
        self.client.post("/api/heartbeat")
        ordres = self.sql(lambda: self.client.post("/api/heartbeat"))
        self.assertEqual([o for o in ordres if "FROM qcm_module" in o], [])

    def test_the_teacher_pages_still_see_an_import_at_once(self):
        """Ce que l'espacement ne doit pas coûter : l'import reste immédiat."""
        self.admin.get("/admin/")
        ordres = self.sql(lambda: self.admin.get("/admin/"))
        self.assertTrue([o for o in ordres if "FROM qcm_module" in o], ordres)

    def test_the_budget_of_a_polling_round(self):
        """Le budget complet d'un tour de sondage, verrouillé par un chiffre.

        Cinq ordres : identifier la copie, et lire ses tâches, autour
        d'un UPDATE conditionnel qui ne touche aucune ligne tant que
        l'activité est fraîche. Trente copies sondent toutes les trente
        secondes : ce nombre est multiplié par soixante chaque minute.
        """
        self.set_last_seen(10)
        ordres = [o for o in self.sql(lambda: self.client.post("/api/heartbeat"))
                  if not o.startswith("PRAGMA")]
        self.assertEqual(len(ordres), 5, ordres)
        self.assertEqual(len([o for o in ordres if "FROM task" in o]), 1)
        self.assertEqual([o for o in ordres if "FROM qcm_module" in o], [])

class JournalTest(unittest.TestCase):
    """Le mode de journalisation de SQLite, et le disque de l'hébergeur.

    Mesuré sur l'installation en service : `/home` y est monté en `nfs`.
    Le mode WAL exige de la mémoire partagée entre les processus qui
    ouvrent la base — SQLite le documente comme inutilisable sur un
    système de fichiers réseau. Le schéma demandait pourtant WAL, et
    `init_db()` le reposait à chaque démarrage de processus.
    """

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    def build(self):
        return create_app({
            "TESTING": True, "DATABASE": self.path, "SECRET_KEY": "test",
            "ADMIN_USER": "prof", "ADMIN_PASSWORD": "secret",
        })

    def mode(self):
        conn = sqlite3.connect(self.path)
        try:
            return conn.execute("PRAGMA journal_mode").fetchone()[0].lower()
        finally:
            conn.close()

    def test_the_schema_never_asks_for_wal(self):
        source = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "atelier", "schema.sql")
        with open(source, encoding="utf-8") as fh:
            schema = fh.read()
        demandes = re.findall(r"(?im)^\s*PRAGMA\s+journal_mode\s*=\s*(\w+)",
                              schema)
        self.assertEqual([d.lower() for d in demandes], ["delete"])

    def test_a_fresh_database_is_not_in_wal(self):
        self.build()
        self.assertEqual(self.mode(), "delete")

    def test_a_database_left_in_wal_is_converted_without_losing_anything(self):
        """Le cas réel : une base déjà en service, à faire basculer."""
        self.build()
        conn = sqlite3.connect(self.path)
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("INSERT INTO session (code, title, patterns, created_at)"
                     " VALUES ('ABC123', 'TP du lundi', '[\"ligne\"]', 'hier')")
        conn.commit()
        conn.close()
        self.assertEqual(self.mode(), "wal")

        self.build()                    # le redémarrage rejoue le schéma

        self.assertEqual(self.mode(), "delete")
        conn = sqlite3.connect(self.path)
        try:
            self.assertEqual(
                conn.execute("SELECT title FROM session").fetchone()[0],
                "TP du lundi")
            self.assertEqual(
                conn.execute("PRAGMA quick_check").fetchone()[0], "ok")
        finally:
            conn.close()


class DockerTest(unittest.TestCase):
    """Le chapitre Docker : des questions de cours, rien au-delà."""

    # Les commandes vues en séance, et elles seules.
    VUES = {"run", "ps", "stop", "start", "rm"}

    def module(self):
        return ex.MODULE_BY_KEY["docker_bases"]

    def test_the_chapter_holds_the_basics_module(self):
        chapitre = [c for c in ex.CHAPTERS if c.key == "docker"]
        self.assertEqual(len(chapitre), 1)
        self.assertEqual([m.key for m in chapitre[0].modules],
                         ["docker_bases", "docker_actions",
                          "docker_securite"])
        self.assertEqual(ex.chapter_of(self.module().keys[0]).key, "docker")

    def test_every_exercise_is_a_course_question(self):
        for key in self.module().keys:
            pattern = ex.PATTERNS[key]
            with self.subTest(exercice=key):
                self.assertEqual(pattern.mode, "qcm")
                self.assertEqual(len(pattern.blanks["choix"][1]), 4)

    def test_the_right_answers_move_around(self):
        places = {ex.PATTERNS[k].ref["choix"] for k in self.module().keys}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})

    def test_nothing_beyond_the_session(self):
        """Énoncé, bonne réponse, explication : seules les commandes vues.

        Les propositions fausses, elles, peuvent inventer `docker end`.
        """
        for key in self.module().keys:
            pattern = ex.PATTERNS[key]
            question, options = pattern.blanks["choix"]
            bonne = [o for o in options if o.id == pattern.ref["choix"]][0]
            texte = " ".join((question, bonne.c, bonne.note))
            with self.subTest(exercice=key):
                self.assertLessEqual(
                    set(re.findall(r"docker (\w+)", texte)), self.VUES)


class DockerActionsTest(unittest.TestCase):
    """Le module « Tests Actions » : six questions de cours."""

    def module(self):
        return ex.MODULE_BY_KEY["docker_actions"]

    def test_six_course_questions(self):
        keys = self.module().keys
        self.assertEqual(len(keys), 6)
        for key in keys:
            pattern = ex.PATTERNS[key]
            options = pattern.blanks["choix"][1]
            with self.subTest(exercice=key):
                self.assertEqual(pattern.mode, "qcm")
                self.assertEqual(len(options), 4)
                self.assertEqual(len({o.c for o in options}), 4)
                self.assertIn(pattern.level, (1, 2, 3, 4))
                self.assertEqual(ex.chapter_of(key).key, "docker")

    def test_the_right_answers_move_around(self):
        places = {ex.PATTERNS[k].ref["choix"] for k in self.module().keys}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})


class LinuxJeuxTest(unittest.TestCase):
    """Le module « Jeux Linux » : quatre modes, niveaux moyen et avancé."""

    def motifs(self):
        return [ex.PATTERNS[k] for k in ex.MODULE_BY_KEY["linux_jeux"].keys]

    def test_twenty_exercises_in_the_linux_chapter(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("lx_jeu_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "linux")

    def test_every_mode_at_medium_and_hard_levels(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, {3, 4})

    def test_debug_sessions_explain_how_to_read_themselves(self):
        for pattern in self.motifs():
            if pattern.mode != "debug":
                continue
            with self.subTest(exercice=pattern.key):
                self.assertIn("session de terminal", pattern.lesson[0])

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(len(places), 4)

    def test_head_then_tail_cuts_lines_nine_to_eleven(self):
        params = ex.draw_params("lx_jeu_lignes")
        self.assertEqual(ex.target_rows("lx_jeu_lignes", params),
                         params["lignes"][8:11])

    def test_a_short_pattern_catches_the_duchesne_too(self):
        pattern = ex.PATTERNS["lx_jeu_dette"]
        params = ex.draw_params("lx_jeu_dette")
        large = ex.build_rows("lx_jeu_dette", params,
                              dict(pattern.ref, motif="b"))
        self.assertTrue(any("Duchesne" in l for l in large))
        self.assertFalse(any("Duchesne" in l for l in
                             ex.target_rows("lx_jeu_dette", params)))


class DockerSecuriteTest(unittest.TestCase):
    """Le module « Sécurisation Docker » : les quatre modes, tous niveaux."""

    def motifs(self):
        return [ex.PATTERNS[k]
                for k in ex.MODULE_BY_KEY["docker_securite"].keys]

    def test_twenty_exercises_in_the_docker_chapter(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("dk_secu_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "docker")

    def test_every_mode_and_every_level(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, set(ex.LEVELS))

    def test_every_session_explains_how_to_read_itself(self):
        for pattern in self.motifs():
            if pattern.mode == "qcm":
                continue
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.tpl.startswith("$ "))
                self.assertIn("session de terminal", pattern.lesson[0])

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})

    def test_the_run_button_speaks_of_commands(self):
        self.assertEqual(ex.chapter_of("dk_secu_user").action,
                         "Exécuter la commande")


class EbiosTest(unittest.TestCase):
    """Le module « EBIOS RM » : des fiches d'analyse, dans les quatre modes."""

    def motifs(self):
        return [ex.PATTERNS[k] for k in ex.MODULE_BY_KEY["cyber_ebios"].keys]

    def test_twenty_exercises_in_the_cyber_chapter(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("ebios_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "cyber")
        chapitre = ex.chapter_of("ebios_srov")
        self.assertEqual(chapitre.title, "Cybersécurité")
        self.assertEqual(chapitre.action, "Vérifier mon analyse")

    def test_every_mode_and_every_level(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, set(ex.LEVELS))

    def test_every_sheet_explains_how_to_read_itself(self):
        for pattern in self.motifs():
            if pattern.mode == "qcm":
                continue
            with self.subTest(exercice=pattern.key):
                self.assertIn("fiche d'analyse", pattern.lesson[0])

    def test_nothing_speaks_of_programs(self):
        """Une fiche d'analyse n'est ni un programme ni du code."""
        for pattern in self.motifs():
            with self.subTest(exercice=pattern.key):
                texte = " ".join((pattern.brief, pattern.why)
                                 + tuple(pattern.lesson))
                for mot in ("programme", "instruction", "code", "boucle",
                            "Il n'y arrive"):
                    self.assertNotIn(mot, texte)

    def test_no_combination_of_menus_reproduces_the_target(self):
        """Pas même en se trompant sur deux menus à la fois."""
        for pattern in self.motifs():
            if pattern.mode != "complete":
                continue
            menus = [[(b, o.id) for o in options]
                     for b, (_label, options) in pattern.blanks.items()]
            for params in tirages(pattern):
                cible = ex.target_rows(pattern.key, params)
                for combinaison in itertools.product(*menus):
                    selection = dict(combinaison)
                    if selection == pattern.ref:
                        continue
                    with self.subTest(exercice=pattern.key,
                                      selection=selection):
                        self.assertNotEqual(
                            ex.build_rows(pattern.key, params, selection),
                            cible)

    def test_the_threat_follows_the_formula(self):
        """(Dépendance × Pénétration) / (Maturité × Confiance), arrondie."""
        params = {"g": 0}
        params.update(ex.PATTERNS["ebios_menace"].derive(params))
        self.assertEqual(ex.target_rows("ebios_menace", params),
                         ["Menace : 8,00"])
        params = {"cas": 0}
        params.update(ex.PATTERNS["ebios_zones"].derive(params))
        self.assertEqual(ex.target_rows("ebios_zones", params),
                         ["PP-ORBIS : 2,67 (danger)",
                          "PP-CAISSIO : 2,25 (contrôle)",
                          "PP-LOGIVIA : 1,33 (contrôle)",
                          "PP-BANQUE : 0,67 (veille)"])

    def test_the_residual_risk_never_exceeds_the_initial_one(self):
        from atelier.modules import cyber_ebios
        for tirage in cyber_ebios.RISQUES:
            for g, v, rg, rv in tirage:
                with self.subTest(risque=(g, v, rg, rv)):
                    self.assertLessEqual(rg, g)
                    self.assertLessEqual(rv, v)
                    self.assertLess(rg * rv, g * v)

    def test_a_sixth_couple_is_set_aside_and_a_seventh_kept(self):
        params = {"cas": 0}
        params.update(ex.PATTERNS["ebios_srov"].derive(params))
        self.assertEqual(ex.target_rows("ebios_srov", params),
                         ["SROV-01 : 8 (retenu)", "SROV-02 : 7 (retenu)",
                          "SROV-03 : 6 (écarté)", "SROV-04 : 5 (écarté)"])

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})


class IamTest(unittest.TestCase):
    """Le module « IAM » : des fiches de règles, dans les quatre modes."""

    def motifs(self):
        return [ex.PATTERNS[k] for k in ex.MODULE_BY_KEY["cyber_iam"].keys]

    def test_twenty_exercises_in_the_cyber_chapter(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("iam_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "cyber")

    def test_every_mode_and_every_level(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, set(ex.LEVELS))

    def test_every_sheet_explains_how_to_read_itself(self):
        for pattern in self.motifs():
            if pattern.mode == "qcm":
                continue
            with self.subTest(exercice=pattern.key):
                self.assertIn("fiche d'analyse", pattern.lesson[0])

    def test_nothing_speaks_of_programs(self):
        """Les scripts de l'atelier deviennent des règles écrites."""
        for pattern in self.motifs():
            with self.subTest(exercice=pattern.key):
                texte = " ".join((pattern.brief, pattern.why)
                                 + tuple(pattern.lesson))
                for mot in ("programme", "instruction", "code", "boucle",
                            "Il n'y arrive"):
                    self.assertNotIn(mot, texte)

    def test_no_combination_of_menus_reproduces_the_target(self):
        """Pas même en se trompant sur deux menus à la fois."""
        for pattern in self.motifs():
            if pattern.mode != "complete":
                continue
            menus = [[(b, o.id) for o in options]
                     for b, (_label, options) in pattern.blanks.items()]
            for params in tirages(pattern):
                cible = ex.target_rows(pattern.key, params)
                for combinaison in itertools.product(*menus):
                    selection = dict(combinaison)
                    if selection == pattern.ref:
                        continue
                    with self.subTest(exercice=pattern.key,
                                      selection=selection):
                        self.assertNotEqual(
                            ex.build_rows(pattern.key, params, selection),
                            cible)

    def test_homonyms_never_share_an_uid(self):
        params = {"cas": 0}
        params.update(ex.PATTERNS["iam_uid"].derive(params))
        self.assertEqual(ex.target_rows("iam_uid", params),
                         ["Lucie Martin -> lmartin3", "Paul Noel -> pnoel2",
                          "Léo Martin -> lmartin4"])

    def test_a_mission_ending_today_stays_open(self):
        params = {"cas": 0}
        params.update(ex.PATTERNS["iam_bug_expiration"].derive(params))
        self.assertIn("ext-mrey : actif",
                      ex.target_rows("iam_bug_expiration", params))

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})


class SsoTest(unittest.TestCase):
    """Le module « Authentification, SSO » : les mêmes fiches que l'IAM."""

    def motifs(self):
        return [ex.PATTERNS[k] for k in ex.MODULE_BY_KEY["cyber_sso"].keys]

    def cible(self, key, cas=0):
        params = {"cas": cas}
        params.update(ex.PATTERNS[key].derive(params))
        return ex.target_rows(key, params)

    def test_twenty_exercises_in_the_cyber_chapter(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("sso_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "cyber")

    def test_every_mode_and_every_level(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, set(ex.LEVELS))

    def test_every_sheet_explains_how_to_read_itself(self):
        for pattern in self.motifs():
            if pattern.mode == "qcm":
                continue
            with self.subTest(exercice=pattern.key):
                self.assertIn("fiche d'analyse", pattern.lesson[0])

    def test_nothing_speaks_of_programs(self):
        """« code » est ici un facteur (code TOTP, code d'autorisation)."""
        for pattern in self.motifs():
            with self.subTest(exercice=pattern.key):
                texte = " ".join((pattern.brief, pattern.why)
                                 + tuple(pattern.lesson))
                for mot in ("programme", "instruction", "boucle",
                            "Il n'y arrive"):
                    self.assertNotIn(mot, texte)

    def test_no_combination_of_menus_reproduces_the_target(self):
        """Pas même en se trompant sur deux menus à la fois."""
        for pattern in self.motifs():
            if pattern.mode != "complete":
                continue
            menus = [[(b, o.id) for o in options]
                     for b, (_label, options) in pattern.blanks.items()]
            for params in tirages(pattern):
                cible = ex.target_rows(pattern.key, params)
                for combinaison in itertools.product(*menus):
                    selection = dict(combinaison)
                    if selection == pattern.ref:
                        continue
                    with self.subTest(exercice=pattern.key,
                                      selection=selection):
                        self.assertNotEqual(
                            ex.build_rows(pattern.key, params, selection),
                            cible)

    def test_a_token_expiring_now_is_refused(self):
        self.assertIn("J-06 : refusé (règle 3)", self.cible("sso_jwt"))

    def test_a_locked_account_keeps_its_open_session(self):
        self.assertIn("pgarnier : accès jusqu'à 16 h 00",
                      self.cible("sso_session"))

    def test_a_new_treasurer_must_register_a_second_factor(self):
        self.assertIn("mduval : mot de passe, puis enregistrement d'un code "
                      "TOTP", self.cible("sso_mfa"))

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})


class IgaTest(unittest.TestCase):
    """Le module « Habilitations » : les mêmes fiches que l'IAM."""

    def motifs(self):
        return [ex.PATTERNS[k] for k in ex.MODULE_BY_KEY["cyber_iga"].keys]

    def cible(self, key, cas=0):
        params = {"cas": cas}
        params.update(ex.PATTERNS[key].derive(params))
        return ex.target_rows(key, params)

    def test_twenty_exercises_in_the_cyber_chapter(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("iga_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "cyber")

    def test_every_mode_and_every_level(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, set(ex.LEVELS))

    def test_every_sheet_explains_how_to_read_itself(self):
        for pattern in self.motifs():
            if pattern.mode == "qcm":
                continue
            with self.subTest(exercice=pattern.key):
                self.assertIn("fiche d'analyse", pattern.lesson[0])

    def test_nothing_speaks_of_programs(self):
        """Les scripts de l'atelier deviennent des règles écrites."""
        for pattern in self.motifs():
            with self.subTest(exercice=pattern.key):
                texte = " ".join((pattern.brief, pattern.why)
                                 + tuple(pattern.lesson))
                for mot in ("programme", "instruction", "code", "boucle",
                            "Il n'y arrive"):
                    self.assertNotIn(mot, texte)

    def test_no_combination_of_menus_reproduces_the_target(self):
        """Pas même en se trompant sur deux menus à la fois."""
        for pattern in self.motifs():
            if pattern.mode != "complete":
                continue
            menus = [[(b, o.id) for o in options]
                     for b, (_label, options) in pattern.blanks.items()]
            for params in tirages(pattern):
                cible = ex.target_rows(pattern.key, params)
                for combinaison in itertools.product(*menus):
                    selection = dict(combinaison)
                    if selection == pattern.ref:
                        continue
                    with self.subTest(exercice=pattern.key,
                                      selection=selection):
                        self.assertNotEqual(
                            ex.build_rows(pattern.key, params, selection),
                            cible)

    def test_the_cumul_is_forbidden_not_the_step(self):
        cible = self.cible("iga_conflits")
        self.assertIn("nblanc : aucun conflit", cible)
        self.assertIn("z-reprise : R1", cible)

    def test_an_unknown_account_is_closed_first(self):
        self.assertEqual(self.cible("iga_orphelins")[0],
                         "1. SAP z-reprise (titulaire inconnu)")

    def test_an_exception_without_end_date_is_refused(self):
        self.assertIn("EXC-06 : refusée (durée)",
                      self.cible("iga_exceptions"))

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})


class HashTest(unittest.TestCase):
    """Le module « Séance 1 : Hash » du chapitre Programmation sécurisée."""

    def motifs(self):
        return [ex.PATTERNS[k] for k in ex.MODULE_BY_KEY["secu_hash"].keys]

    def cible(self, key, cas=0):
        params = {"cas": cas}
        params.update(ex.PATTERNS[key].derive(params))
        return ex.target_rows(key, params)

    def test_twenty_exercises_in_a_chapter_of_their_own(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("hash_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "secu")
        self.assertEqual(ex.MODULE_BY_KEY["secu_hash"].title,
                         "Séance 1 : Hash")

    def test_every_mode_and_every_level(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, set(ex.LEVELS))

    def test_no_combination_of_menus_reproduces_the_target(self):
        """Pas même en se trompant sur deux menus à la fois."""
        for pattern in self.motifs():
            if pattern.mode != "complete":
                continue
            menus = [[(b, o.id) for o in options]
                     for b, (_label, options) in pattern.blanks.items()]
            for params in tirages(pattern):
                cible = ex.target_rows(pattern.key, params)
                for combinaison in itertools.product(*menus):
                    selection = dict(combinaison)
                    if selection == pattern.ref:
                        continue
                    with self.subTest(exercice=pattern.key,
                                      selection=selection):
                        self.assertNotEqual(
                            ex.build_rows(pattern.key, params, selection),
                            cible)

    def test_the_sha256_digest_is_the_real_one(self):
        self.assertEqual(self.cible("hash_empreinte")[0],
                         "'arabica' 64 %s"
                         % hashlib.sha256(b"arabica").hexdigest()[:16])

    def test_a_long_but_common_password_is_refused(self):
        self.assertIn("motdepasse12345 15 → refusé",
                      self.cible("hash_regle_moderne"))

    def test_a_neighbour_suffix_is_not_counted(self):
        self.assertTrue(self.cible("hash_fuites")[1].endswith(" 0"))

    def test_same_password_different_salts(self):
        lignes = self.cible("hash_sel")
        self.assertTrue(all(l.endswith("unique") for l in lignes))

    def test_the_small_rsa_signature_checks_out(self):
        self.assertEqual(self.cible("hash_rsa"),
                         ["n = 77 phi = 60 d = 37", "signature = 62",
                          "hash 13 : valide", "hash 14 : refusée"])

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})


class ScapyTest(unittest.TestCase):
    """Le module « Séance 2 : Scapy » du chapitre Programmation sécurisée."""

    def motifs(self):
        return [ex.PATTERNS[k] for k in ex.MODULE_BY_KEY["secu_scapy"].keys]

    def cible(self, key, cas=0):
        params = {"cas": cas}
        params.update(ex.PATTERNS[key].derive(params))
        return ex.target_rows(key, params)

    def test_twenty_exercises_after_the_first_session(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("scapy_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "secu")
        chapitre = [m.key for m in ex.CHAPTER_OF["secu_scapy"].modules]
        self.assertEqual(chapitre[:2], ["secu_hash", "secu_scapy"])
        self.assertEqual(ex.MODULE_BY_KEY["secu_scapy"].title,
                         "Séance 2 : Scapy")

    def test_every_mode_and_every_level(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, set(ex.LEVELS))

    def test_no_combination_of_menus_reproduces_the_target(self):
        """Pas même en se trompant sur deux menus à la fois."""
        for pattern in self.motifs():
            if pattern.mode != "complete":
                continue
            menus = [[(b, o.id) for o in options]
                     for b, (_label, options) in pattern.blanks.items()]
            for params in tirages(pattern):
                cible = ex.target_rows(pattern.key, params)
                for combinaison in itertools.product(*menus):
                    selection = dict(combinaison)
                    if selection == pattern.ref:
                        continue
                    with self.subTest(exercice=pattern.key,
                                      selection=selection):
                        self.assertNotEqual(
                            ex.build_rows(pattern.key, params, selection),
                            cible)

    def test_a_silent_port_is_filtered_not_closed(self):
        self.assertIn("port 8080 filtré", self.cible("scapy_interpreter"))
        self.assertIn("port 443 fermé", self.cible("scapy_interpreter"))

    def test_an_authorised_router_raises_no_alert(self):
        self.assertEqual(self.cible("scapy_detecteur"), [
            "normal : 02:7a:14:00:07:01 10.20.7.1, 10.20.7.254",
            "normal : 02:7a:14:00:07:05 10.20.7.5",
            "ALERTE : 02:7a:14:00:07:06 utilisée par 10.20.7.6, "
            "10.20.7.9"])

    def test_the_last_day_of_the_agreement_still_counts(self):
        self.assertIn("10.20.7.1 2027-03-12 autorisé",
                      self.cible("scapy_perimetre"))

    def test_the_gateway_is_the_disputed_address(self):
        self.assertTrue(self.cible("scapy_empoisonnement")[0].startswith(
            "ALERTE : 10.20.7.1 annoncée par"))

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})


class SurveillanceTest(unittest.TestCase):
    """Le module « Séance 3 : Surveillance » du chapitre Programmation
    sécurisée."""

    def motifs(self):
        return [ex.PATTERNS[k]
                for k in ex.MODULE_BY_KEY["secu_surveillance"].keys]

    def cible(self, key, cas=0):
        params = {"cas": cas}
        params.update(ex.PATTERNS[key].derive(params))
        return ex.target_rows(key, params)

    def test_twenty_exercises_after_the_second_session(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("surv_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "secu")
        chapitre = [m.key for m in ex.CHAPTER_OF["secu_surveillance"].modules]
        self.assertEqual(chapitre[:3],
                         ["secu_hash", "secu_scapy", "secu_surveillance"])
        self.assertEqual(ex.MODULE_BY_KEY["secu_surveillance"].title,
                         "Séance 3 : Surveillance")

    def test_every_mode_and_every_level(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, set(ex.LEVELS))

    def test_no_combination_of_menus_reproduces_the_target(self):
        """Pas même en se trompant sur deux menus à la fois."""
        for pattern in self.motifs():
            if pattern.mode != "complete":
                continue
            menus = [[(b, o.id) for o in options]
                     for b, (_label, options) in pattern.blanks.items()]
            for params in tirages(pattern):
                cible = ex.target_rows(pattern.key, params)
                for combinaison in itertools.product(*menus):
                    selection = dict(combinaison)
                    if selection == pattern.ref:
                        continue
                    with self.subTest(exercice=pattern.key,
                                      selection=selection):
                        self.assertNotEqual(
                            ex.build_rows(pattern.key, params, selection),
                            cible)

    def test_only_the_request_is_http(self):
        self.assertEqual([l for l in self.cible("surv_est_http")
                          if l.endswith("True")], ["requête True"])

    def test_a_total_equal_to_the_threshold_raises_nothing(self):
        self.assertIn("08:20 ''", self.cible("surv_alerte"))

    def test_a_syn_ack_is_not_an_opening(self):
        self.assertIn("acceptation False", self.cible("surv_est_syn"))

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})


class ChiffrementTest(unittest.TestCase):
    """Le module « Séance 4 : Chiffrement » du chapitre Programmation
    sécurisée."""

    def motifs(self):
        return [ex.PATTERNS[k]
                for k in ex.MODULE_BY_KEY["secu_chiffrement"].keys]

    def cible(self, key, cas=0):
        params = {"cas": cas}
        params.update(ex.PATTERNS[key].derive(params))
        return ex.target_rows(key, params)

    def test_twenty_exercises_after_the_third_session(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("chif_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "secu")
        chapitre = [m.key for m in ex.CHAPTER_OF["secu_chiffrement"].modules]
        self.assertEqual(chapitre[:4], ["secu_hash", "secu_scapy",
                                        "secu_surveillance",
                                        "secu_chiffrement"])
        self.assertEqual(ex.MODULE_BY_KEY["secu_chiffrement"].title,
                         "Séance 4 : Chiffrement")

    def test_every_mode_and_every_level(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, set(ex.LEVELS))

    def test_no_combination_of_menus_reproduces_the_target(self):
        """Pas même en se trompant sur deux menus à la fois."""
        for pattern in self.motifs():
            if pattern.mode != "complete":
                continue
            menus = [[(b, o.id) for o in options]
                     for b, (_label, options) in pattern.blanks.items()]
            for params in tirages(pattern):
                cible = ex.target_rows(pattern.key, params)
                for combinaison in itertools.product(*menus):
                    selection = dict(combinaison)
                    if selection == pattern.ref:
                        continue
                    with self.subTest(exercice=pattern.key,
                                      selection=selection):
                        self.assertNotEqual(
                            ex.build_rows(pattern.key, params, selection),
                            cible)

    def test_no_sheet_writes_the_key_of_its_tokens(self):
        """Les jetons sont en dur, leur clé jamais : on la lit dans
        FERNET_KEY."""
        for pattern in self.motifs():
            with self.subTest(exercice=pattern.key):
                self.assertNotIn("generate_key()).decrypt", pattern.tpl)
                if "jetons" in pattern.tpl and pattern.key != \
                        "chif_bug_cle_neuve":
                    self.assertIn("os.environ", pattern.tpl)

    def test_the_date_of_a_token_reads_without_the_key(self):
        self.assertIn("date : 2027-03-08 09:30:00+00:00",
                      self.cible("chif_jeton"))

    def test_a_damaged_token_is_refused(self):
        self.assertEqual(self.cible("chif_ouvrir")[1:],
                         ["abîmé : refusé", "autre clé : refusé"])

    def test_a_key_left_on_the_disk_is_like_no_encryption(self):
        self.assertIn("clé USB du commercial : registre, CNIL, personnes",
                      self.cible("chif_rgpd"))

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})


class BddTest(unittest.TestCase):
    """Le module « Séance 1 : Atelier maintenance » du chapitre Base de
    données."""

    def motifs(self):
        return [ex.PATTERNS[k]
                for k in ex.MODULE_BY_KEY["bdd_maintenance"].keys]

    def cible(self, key, cas=None):
        pattern = ex.PATTERNS[key]
        params = {} if cas is None else {"cas": cas}
        if pattern.derive:
            params.update(pattern.derive(params))
        return ex.target_rows(key, params)

    def test_twenty_exercises_in_a_chapter_of_their_own(self):
        motifs = self.motifs()
        self.assertEqual(len(motifs), 20)
        for pattern in motifs:
            with self.subTest(exercice=pattern.key):
                self.assertTrue(pattern.key.startswith("sql_"))
                self.assertEqual(ex.chapter_of(pattern.key).key, "bdd")
        chapitre = ex.CHAPTER_OF["bdd_maintenance"]
        self.assertEqual(chapitre.title, "Base de données")
        self.assertEqual(chapitre.action, "Exécuter la requête")
        self.assertEqual(ex.MODULE_BY_KEY["bdd_maintenance"].title,
                         "Séance 1 : Atelier maintenance")

    def test_every_mode_and_every_level(self):
        motifs = self.motifs()
        self.assertEqual({p.mode for p in motifs},
                         {"complete", "predict", "debug", "qcm"})
        self.assertEqual({p.level for p in motifs}, set(ex.LEVELS))

    def test_no_combination_of_menus_reproduces_the_target(self):
        """Pas même en se trompant sur deux menus à la fois."""
        for pattern in self.motifs():
            if pattern.mode != "complete":
                continue
            menus = [[(b, o.id) for o in options]
                     for b, (_label, options) in pattern.blanks.items()]
            for params in tirages(pattern):
                cible = ex.target_rows(pattern.key, params)
                for combinaison in itertools.product(*menus):
                    selection = dict(combinaison)
                    if selection == pattern.ref:
                        continue
                    with self.subTest(exercice=pattern.key,
                                      selection=selection):
                        self.assertNotEqual(
                            ex.build_rows(pattern.key, params, selection),
                            cible)

    def test_the_query_shown_is_the_query_run(self):
        """La sortie vient de la requête affichée, exécutée telle quelle."""
        from atelier.modules.bdd_maintenance import executer
        for pattern in self.motifs():
            if pattern.mode not in ("complete", "predict"):
                continue
            for params in tirages(pattern):
                with self.subTest(exercice=pattern.key, params=params):
                    code = ex.render_code(pattern.key, params, pattern.ref)
                    self.assertEqual(executer(code),
                                     ex.target_rows(pattern.key, params))

    def test_a_null_is_not_equal_to_null(self):
        self.assertEqual(ex.broken_rows("sql_bug_null", {})[1:],
                         ["(aucune ligne)"])
        self.assertEqual(len(self.cible("sql_bug_null")), 4)

    def test_a_machine_without_fault_counts_zero(self):
        self.assertIn("ETI-01 | 0", self.cible("sql_toutes", 0))

    def test_the_costliest_line_is_not_the_most_stopped_one(self):
        self.assertEqual(self.cible("sql_cout")[1:3],
                         ["Cuisson | 27.0 | 24300.0",
                          "Conditionnement | 7.5 | 4500.0"])

    def test_the_right_answers_move_around(self):
        places = {p.ref["choix"] for p in self.motifs() if p.mode == "qcm"}
        self.assertEqual(places, {"c0", "c1", "c2", "c3"})


class AllemandTest(unittest.TestCase):
    """Chapitre Allemand : chaque erreur reçoit un indice, jamais la réponse."""

    setUp, tearDown = AtelierTest.setUp, AtelierTest.tearDown
    make_session, join = AtelierTest.make_session, AtelierTest.join

    # Numéro de l'unité dans le cours : il n'y a pas (encore) d'unité 4.
    UNITES = {1: "allemand_u01", 2: "allemand_u02", 3: "allemand_u03",
              5: "allemand_u05"}

    def motifs(self):
        return [ex.PATTERNS[k] for unite in self.UNITES.values()
                for k in ex.MODULE_BY_KEY[unite].keys]

    def test_every_unit_sits_in_the_german_chapter(self):
        for rang, unite in self.UNITES.items():
            module = ex.MODULE_BY_KEY[unite]
            with self.subTest(unite=unite):
                self.assertEqual(ex.CHAPTER_OF[unite].title, "Allemand")
                self.assertTrue(module.title.startswith("Unité %d " % rang))
                self.assertGreaterEqual(len(module.keys), 30)
                modes = {ex.PATTERNS[k].mode for k in module.keys}
                self.assertEqual(modes, {"complete", "qcm"})
                for key in module.keys:
                    self.assertTrue(key.startswith("all_u%02d_" % rang), key)
                    self.assertIn("unité %d." % rang,
                                  ex.PATTERNS[key].lesson[0])

    def test_every_wrong_choice_carries_a_hint(self):
        for pattern in self.motifs():
            for trou, (_label, options) in pattern.blanks.items():
                juste = pattern.ref[trou]
                for option in options:
                    if option.id == juste:
                        continue
                    indice = option.note if pattern.mode == "qcm" \
                        else option.fn({})
                    with self.subTest(exercice=pattern.key, choix=option.c):
                        self.assertTrue(indice.strip())

    def test_a_hint_never_names_the_answer(self):
        """L'indice explique l'erreur ; nommer la bonne réponse la donnerait."""
        for pattern in self.motifs():
            for trou, (_label, options) in pattern.blanks.items():
                juste = next(o for o in options if o.id == pattern.ref[trou])
                for option in options:
                    if option is juste:
                        continue
                    indice = option.note if pattern.mode == "qcm" \
                        else option.fn({})
                    with self.subTest(exercice=pattern.key, choix=option.c):
                        self.assertNotIn("« %s »" % juste.c, indice)
                        if pattern.mode == "qcm":
                            self.assertNotIn(juste.c, indice)

    def test_a_wrong_answer_returns_its_hint(self):
        key = "all_u01_q_wer"
        _, code = self.make_session(patterns=(key,))
        client, _ = self.join(code)
        pattern = ex.PATTERNS[key]
        mauvaise = next(o for o in pattern.blanks["choix"][1]
                        if o.id != pattern.ref["choix"])
        res = client.post("/api/task/%s/check" % key,
                          json={"selection": {"choix": mauvaise.id}}).get_json()
        self.assertFalse(res["ok"])
        self.assertEqual(res["note"], mauvaise.note)

    def test_a_wrong_blank_shows_its_hint_in_place_of_the_line(self):
        key = "all_u01_in_nach"
        _, code = self.make_session(patterns=(key,))
        client, _ = self.join(code)
        pattern = ex.PATTERNS[key]
        selection = dict(pattern.ref)
        selection["d1"] = "b"                       # « nach Lyon »
        res = client.post("/api/task/%s/check" % key,
                          json={"selection": selection}).get_json()
        self.assertFalse(res["ok"])
        fausses = [d for d in res["diff"] if not d["ok"]]
        self.assertEqual(len(fausses), 1)
        self.assertIn("direction", fausses[0]["got"])
        self.assertEqual(fausses[0]["want"], "1 : j'habite à Lyon")


class CatalogueTest(unittest.TestCase):
    """Le catalogue doit rester cohérent quand on ajoute des modules."""

    def test_every_exercise_belongs_to_exactly_one_module(self):
        vus = []
        for module in ex.MODULES:
            vus.extend(module.keys)
        self.assertEqual(sorted(vus), sorted(ex.ALL_KEYS))
        self.assertEqual(len(vus), len(set(vus)), "exercice dans deux modules")

    def test_module_keys_all_exist(self):
        for module in ex.MODULES:
            for key in module.keys:
                self.assertIn(key, ex.PATTERNS, "%s/%s" % (module.key, key))

    def test_every_exercise_can_be_brought_to_zero(self):
        """Épuiser les réponses d'un exercice doit toujours l'annuler."""
        for key in ex.ALL_KEYS:
            with self.subTest(exercice=key):
                choices = ex.answer_space(key)
                self.assertGreaterEqual(choices, 2, key)
                self.assertEqual(scoring.kept_share(choices, choices - 1), 0.0)
                self.assertGreater(scoring.kept_share(choices, choices - 2), 0.0)

    def test_the_answer_space_counts_the_menu_combinations(self):
        """Deux menus de quatre options font seize réponses, pas huit."""
        self.assertEqual(ex.answer_space("carre"), 4)
        self.assertEqual(ex.answer_space("triangle_droite"), 16)
        # La prédiction n'a pas de menu : elle reçoit l'allocation par défaut.
        for key in ex.ALL_KEYS:
            if ex.PATTERNS[key].mode == "predict":
                with self.subTest(exercice=key):
                    self.assertEqual(ex.answer_space(key), ex.PREDICT_CHOICES)

    def test_a_fiche_with_one_line_per_menu_adds_its_errors(self):
        """Le diff y dit quel trou est faux : on additionne, on ne multiplie pas."""
        # Cinq menus de quatre options : 15 erreurs possibles, pas 1 023.
        self.assertEqual(ex.answer_space("all_u01_in_nach"), 16)
        self.assertEqual(scoring.allowance(16), 15)
        # Les fiches de C gardent le produit des combinaisons.
        self.assertFalse(ex.PATTERNS["triangle_droite"].per_blank)

    def test_a_fiche_is_marked_one_line_per_menu_rightly(self):
        """Un mauvais choix n'y change que la ligne de son propre menu."""
        marquees = [k for k in ex.ALL_KEYS if ex.PATTERNS[k].per_blank]
        self.assertGreater(len(marquees), 0)
        for key in marquees:
            pattern = ex.PATTERNS[key]
            for params in tirages(pattern):
                cible = ex.target_rows(key, params)
                self.assertEqual(len(cible), len(pattern.blanks), key)
                for rang, (trou, (_label, options)) in \
                        enumerate(pattern.blanks.items()):
                    for option in options:
                        if option.id == pattern.ref[trou]:
                            continue
                        selection = dict(pattern.ref, **{trou: option.id})
                        lignes = ex.build_rows(key, params, selection)
                        changees = [i for i, (a, b)
                                    in enumerate(zip(lignes, cible)) if a != b]
                        with self.subTest(exercice=key, trou=trou,
                                          choix=option.c):
                            self.assertEqual(changees, [rang])

    def test_every_module_is_described(self):
        for module in ex.MODULES:
            self.assertTrue(module.title.strip(), module.key)
            self.assertTrue(module.summary.strip(), module.key)
            self.assertIn(module.level, ex.LEVELS, module.key)

    def test_catalogue_covers_every_exercise(self):
        vus = [p.key
               for _chapitre, modules in ex.catalogue()
               for _module, niveaux in modules
               for _lvl, _nom, motifs in niveaux
               for p in motifs]
        self.assertEqual(sorted(vus), sorted(ex.ALL_KEYS))

    def test_every_module_belongs_to_a_chapter(self):
        dans_chapitres = [m.key for c in ex.CHAPTERS for m in c.modules]
        self.assertEqual(sorted(dans_chapitres),
                         sorted(m.key for m in ex.MODULES))
        for key in ex.ALL_KEYS:
            self.assertIsNotNone(ex.chapter_of(key), key)


class TraceConsistencyTest(unittest.TestCase):
    """La trace doit raconter exactement ce que produit la sortie."""

    def test_last_step_matches_the_produced_output(self):
        for key, pattern in ex.PATTERNS.items():
            if pattern.trace is None:
                continue
            blank_id = list(pattern.blanks)[0]
            for params in tirages(pattern):
                for option in pattern.blanks[blank_id][1]:
                    selection = {blank_id: option.id}
                    with self.subTest(pattern=key, params=params,
                                      choix=option.c):
                        steps = ex.build_trace(key, params, selection)
                        try:
                            rows = ex.build_rows(key, params, selection)
                        except ex.InfiniteLoop:
                            self.assertTrue(steps[-1]["infinite"])
                            continue
                        self.assertFalse(steps[-1].get("infinite", False))
                        self.assertEqual(steps[-1]["sortie"], rows[0].rstrip())

    def test_every_level_is_named(self):
        for pattern in ex.PATTERNS.values():
            self.assertIn(pattern.level, ex.LEVELS, pattern.key)


class SubstituteTest(unittest.TestCase):

    def test_variables_are_replaced_by_their_values(self):
        self.assertEqual(ex.substitute("j < n", {"j": 2, "n": 5}), "2 < 5")
        self.assertEqual(ex.substitute("j < n - 1", {"j": 4, "n": 5}), "4 < 5 - 1")

    def test_unknown_names_are_left_alone(self):
        self.assertEqual(ex.substitute("j <= h", {"j": 1}), "1 <= h")


class PatternTest(unittest.TestCase):
    """La cible doit differer des mauvais choix, sinon l'exercice est vain."""

    def test_reference_output_is_unique_per_blank(self):
        for key, pattern in ex.PATTERNS.items():
            if pattern.mode != "complete":
                continue    # prediction : aucun menu ; diagnostic : pas de
                            # sortie a comparer, la reponse est une cause
            for params in tirages(pattern):
                target = ex.target_rows(key, params)
                for blank_id, (_label, options) in pattern.blanks.items():
                    for opt in options:
                        if opt.id == pattern.ref[blank_id]:
                            continue
                        selection = dict(pattern.ref)
                        selection[blank_id] = opt.id
                        try:
                            produced = ex.build_rows(key, params, selection)
                        except ex.InfiniteLoop:
                            continue    # ne peut pas coincider avec la cible
                        except (ValueError, ZeroDivisionError):
                            continue
                        ok, _ = ex.compare(produced, target)
                        self.assertFalse(
                            ok,
                            "%s/%s : l'option %r produit la meme sortie que la "
                            "reference pour %s" % (key, blank_id, opt.c, params))


class GenerationTest(unittest.TestCase):
    """Demandes d'exercices : formulaire, issue GitHub, documents éphémères."""

    KEY = "k" * 40

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.dir = tempfile.mkdtemp()
        self.app = self.make_app(enabled=True)
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})
        # Aucune issue n'est ouverte pour de vrai : on retient les appels.
        self.issues = []
        self.github_error = None
        self._real = generation.create_issue

        def fake(config, title, body):
            if self.github_error:
                raise generation.GitHubError(self.github_error)
            self.issues.append((title, body))
            return 42, "https://github.com/moi/evalio/issues/42"
        generation.create_issue = fake

    def tearDown(self):
        generation.create_issue = self._real
        shutil.rmtree(self.dir, ignore_errors=True)
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    def make_app(self, enabled):
        config = {"TESTING": True, "DATABASE": self.path, "SECRET_KEY": "test",
                  "ADMIN_USER": "prof", "ADMIN_PASSWORD": "secret",
                  "REQUESTS_DIR": self.dir,
                  "GITHUB_TOKEN": "", "GITHUB_REPO": "", "DOCS_KEY": ""}
        if enabled:
            config.update(GITHUB_TOKEN="ghp_test", GITHUB_REPO="moi/evalio",
                          DOCS_KEY=self.KEY)
        return create_app(config)

    def send(self, files=None, **fields):
        data = {"title": "Les pointeurs", "quantity": "4",
                "kinds": ["complete", "debug"], "placement": "existing",
                "chapter_key": "c", "instructions": "Niveau débutant."}
        data.update(fields)
        if files is None:
            files = [(b"cours sur les pointeurs", "cours.pdf")]
        data["documents"] = [(io.BytesIO(content), name)
                             for content, name in files]
        return self.admin.post("/admin/demandes", data=data,
                               content_type="multipart/form-data")

    def rows(self):
        with self.app.app_context():
            return db.query("SELECT * FROM generation_request")

    def auth(self, key=None):
        return {"Authorization": "Bearer %s" % (key or self.KEY)}

    # -- formulaire --------------------------------------------------------

    def test_the_nav_links_to_the_requests_page(self):
        html = self.admin.get("/admin/").get_data(as_text=True)
        self.assertIn('href="/admin/demandes"', html)

    def test_without_settings_the_page_explains_and_refuses(self):
        self.app = self.make_app(enabled=False)
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})
        html = self.admin.get("/admin/demandes").get_data(as_text=True)
        self.assertIn("ATELIER_GITHUB_TOKEN", html)
        self.assertNotIn('name="documents"', html)
        self.assertEqual(self.send().status_code, 404)
        self.assertEqual(self.issues, [])

    def test_documents_can_be_chosen_in_several_goes(self):
        """Le champ fichier remplace sa sélection : un script la cumule."""
        html = self.admin.get("/admin/demandes").get_data(as_text=True)
        self.assertIn('id="doc-list"', html)
        self.assertIn("js/admin_requests.js", html)
        self.assertIn('data-max-files="%d"' % generation.MAX_FILES, html)

    def test_the_page_requires_a_teacher(self):
        resp = self.app.test_client().get("/admin/demandes")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/admin/login", resp.headers["Location"])

    def test_a_request_opens_an_issue_and_keeps_the_documents(self):
        resp = self.send(files=[(b"un", "cours.pdf"), (b"deux", "tp.docx")])
        self.assertEqual(resp.status_code, 302)
        self.assertIn("ok=", resp.headers["Location"])

        (row,) = self.rows()
        self.assertEqual(row["issue_number"], 42)
        self.assertEqual(json.loads(row["kinds"]), ["complete", "debug"])
        self.assertEqual(row["created_by"], "prof")
        self.assertEqual(sorted(os.listdir(os.path.join(self.dir, str(row["id"])))),
                         ["cours.pdf", "tp.docx"])

        (title, body), = self.issues
        self.assertEqual(title, "Exercices : Les pointeurs")
        self.assertIn("<!-- evalio-demande: %d -->" % row["id"], body)
        self.assertIn("Langage C", body)
        self.assertIn("Niveau débutant.", body)

    def test_the_issue_never_carries_the_documents_or_the_key(self):
        """Le dépôt est public : l'issue aussi."""
        self.send(files=[(b"contenu confidentiel", "cours.pdf")])
        (_title, body), = self.issues
        self.assertNotIn(self.KEY, body)
        self.assertNotIn("contenu confidentiel", body)
        self.assertNotIn("documents.zip", body)
        self.assertNotIn("http", body)

    def test_a_pipe_in_the_title_keeps_the_issue_table(self):
        self.send(title="Entrées | sorties")
        (_title, body), = self.issues
        self.assertIn("| Intitulé du module | Entrées \\| sorties |", body)

    def test_a_new_chapter_is_named_in_the_issue(self):
        self.send(placement="new", new_chapter="Python")
        (_title, body), = self.issues
        self.assertIn("nouveau chapitre « Python »", body)

    def test_refused_requests_leave_nothing_behind(self):
        cases = (
            ({"files": [(b"MZ", "virus.exe")]}, "n'est pas accepté"),
            ({"files": []}, "au moins un document"),
            ({"files": [(b"", "vide.pdf")]}, "est vide"),
            ({"quantity": "0"}, "de 1 à"),
            ({"quantity": "99"}, "de 1 à"),
            ({"kinds": []}, "au moins une nature"),
            ({"title": "  "}, "intitulé"),
            ({"chapter_key": "inconnu"}, "Choisissez le chapitre"),
            ({"chapter_key": ""}, "Choisissez le chapitre"),
            ({"placement": "new", "new_chapter": ""}, "nouveau chapitre"),
        )
        for fields, message in cases:
            with self.subTest(champs=fields):
                html = self.send(**fields).get_data(as_text=True)
                self.assertIn(str(escape(message)), html)
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.issues, [])
        self.assertEqual(os.listdir(self.dir), [])

    def test_too_many_documents_are_refused(self):
        files = [(b"x", "f%d.txt" % i) for i in range(generation.MAX_FILES + 1)]
        self.assertIn("au plus", self.send(files=files).get_data(as_text=True))
        self.assertEqual(self.rows(), [])

    def test_same_names_do_not_overwrite_each_other(self):
        self.send(files=[(b"un", "cours.pdf"), (b"deux", "cours.pdf")])
        (row,) = self.rows()
        names = sorted(os.listdir(os.path.join(self.dir, str(row["id"]))))
        self.assertEqual(names, ["cours-2.pdf", "cours.pdf"])

    def test_a_github_failure_deletes_the_documents(self):
        self.github_error = "GitHub a refusé l'issue (HTTP 401)"
        html = self.send().get_data(as_text=True)
        self.assertIn("HTTP 401", html)
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.issues, [])
        self.assertEqual(os.listdir(self.dir), [])

    def test_a_failed_form_keeps_what_was_typed(self):
        html = self.send(files=[(b"MZ", "virus.exe")],
                         title="Mon module").get_data(as_text=True)
        self.assertIn('value="Mon module"', html)

    def test_the_issue_request_sent_to_github(self):
        import urllib.error
        sent = []

        class Answer(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *exc): return False

        def urlopen(req, timeout):
            sent.append(req)
            return Answer(json.dumps({"number": 7, "html_url": "u"}).encode())

        real = generation.urllib.request.urlopen
        generation.urllib.request.urlopen = urlopen
        try:
            config = {"GITHUB_TOKEN": "ghp_x", "GITHUB_REPO": "moi/evalio"}
            self.assertEqual(self._real(config, "T", "B"), (7, "u"))
            (req,) = sent
            self.assertEqual(req.full_url,
                             "https://api.github.com/repos/moi/evalio/issues")
            self.assertEqual(req.get_header("Authorization"), "Bearer ghp_x")
            self.assertEqual(json.loads(req.data)["labels"],
                             [generation.ISSUE_LABEL])

            def refuse(req, timeout):
                raise urllib.error.HTTPError(req.full_url, 401, "no", {},
                                             io.BytesIO(b"Bad credentials"))
            generation.urllib.request.urlopen = refuse
            with self.assertRaises(generation.GitHubError) as caught:
                self._real(config, "T", "B")
            self.assertIn("Bad credentials", str(caught.exception))
        finally:
            generation.urllib.request.urlopen = real

    # -- accès de l'Action -------------------------------------------------

    def test_the_documents_need_the_shared_key(self):
        self.send()
        (row,) = self.rows()
        url = "/demandes/%d/documents.zip" % row["id"]
        client = self.app.test_client()
        self.assertEqual(client.get(url).status_code, 401)
        self.assertEqual(client.get(url, headers=self.auth("faux" * 10))
                         .status_code, 401)
        self.assertEqual(client.post("/demandes/%d/termine" % row["id"])
                         .status_code, 401)
        # Une session enseignant ne suffit pas : seule la clé ouvre.
        self.assertEqual(self.admin.get(url).status_code, 401)

    def test_no_key_configured_means_no_access(self):
        self.app = self.make_app(enabled=False)
        resp = self.app.test_client().get("/demandes/1/documents.zip",
                                          headers={"Authorization": "Bearer "})
        self.assertEqual(resp.status_code, 401)

    def test_the_action_downloads_then_the_documents_are_deleted(self):
        self.send(files=[(b"un", "cours.pdf"), (b"deux", "notes.txt")])
        (row,) = self.rows()
        client = self.app.test_client()

        resp = client.get("/demandes/%d/documents.zip" % row["id"],
                          headers=self.auth())
        self.assertEqual(resp.status_code, 200)
        import zipfile
        with zipfile.ZipFile(io.BytesIO(resp.data)) as zf:
            self.assertEqual(sorted(zf.namelist()), ["cours.pdf", "notes.txt"])
            self.assertEqual(zf.read("notes.txt"), b"deux")
        (row,) = self.rows()
        self.assertIsNotNone(row["fetched_at"])

        resp = client.post("/demandes/%d/termine" % row["id"], headers=self.auth())
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(os.path.exists(os.path.join(self.dir, str(row["id"]))))
        (row,) = self.rows()
        self.assertIsNotNone(row["purged_at"])
        self.assertEqual(client.get("/demandes/%d/documents.zip" % row["id"],
                                    headers=self.auth()).status_code, 410)
        # Une seconde fin de travail ne casse rien.
        self.assertEqual(client.post("/demandes/%d/termine" % row["id"],
                                     headers=self.auth()).status_code, 200)

    def test_unknown_request_is_404(self):
        self.assertEqual(self.app.test_client().get(
            "/demandes/999/documents.zip", headers=self.auth()).status_code, 404)

    def test_old_documents_are_purged(self):
        self.send()
        (row,) = self.rows()
        with self.app.app_context():
            db.execute("UPDATE generation_request SET created_at = ?",
                       ("2000-01-01T00:00:00+00:00",))
        html = self.admin.get("/admin/demandes").get_data(as_text=True)
        self.assertFalse(os.path.exists(os.path.join(self.dir, str(row["id"]))))
        self.assertIn("supprimés", html)

    def test_the_page_lists_the_requests(self):
        self.send()
        html = self.admin.get("/admin/demandes").get_data(as_text=True)
        self.assertIn("Les pointeurs", html)
        self.assertIn("https://github.com/moi/evalio/issues/42", html)
        self.assertIn("Compléter, Trouver le bug", html)


class RosterTest(unittest.TestCase):
    """Listes de classe : un QR code, un nom, un prenom, un classeur."""

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        os.close(fd)
        self.app = create_app({
            "TESTING": True, "DATABASE": self.path, "SECRET_KEY": "test",
            "ADMIN_USER": "prof", "ADMIN_PASSWORD": "secret",
        })
        self.admin = self.app.test_client()
        self.admin.post("/admin/login",
                        data={"username": "prof", "password": "secret"})

    def tearDown(self):
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(self.path + suffix)
            except OSError:
                pass

    def make_roster(self, title="B2 CDA"):
        resp = self.admin.post("/admin/listes", data={"title": title})
        roster_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
        page = self.admin.get("/admin/listes/%d" % roster_id) \
                         .get_data(as_text=True)
        url = re.search(r'data-url="([^"]+)"', page).group(1)
        return roster_id, urllib.parse.urlparse(url).path

    def register(self, path, last="Lovelace", first="Ada"):
        return self.app.test_client().post(
            path, data={"last_name": last, "first_name": first})

    def entries(self, roster_id):
        return self.admin.get("/admin/api/listes/%d" % roster_id).get_json()

    def test_the_dashboard_offers_lists_above_new_session(self):
        page = self.admin.get("/admin/").get_data(as_text=True)
        self.assertLess(page.index("Listes de classe"),
                        page.index("Nouvelle session"))

    def test_a_student_registers_from_the_qr_link(self):
        roster_id, path = self.make_roster()
        self.assertTrue(path.startswith("/l/"))
        page = self.app.test_client().get(path).get_data(as_text=True)
        self.assertIn("B2 CDA", page)
        self.assertIn("Enregistrer", page)

        page = self.register(path, "  Lovelace ", " Ada  ").get_data(as_text=True)
        self.assertIn("votre nom est", page)
        data = self.entries(roster_id)
        self.assertEqual(data["count"], 1)
        entry = data["entries"][0]
        self.assertEqual((entry["last_name"], entry["first_name"]),
                         ("Lovelace", "Ada"))
        # Date et heure, a la francaise.
        self.assertRegex(entry["at"], r"^\d\d/\d\d/\d{4} \d\d:\d\d:\d\d$")

    def test_registering_twice_keeps_one_line(self):
        roster_id, path = self.make_roster()
        self.register(path)
        page = self.register(path, "LOVELACE", "ada").get_data(as_text=True)
        self.assertIn("figurait déjà", page)
        self.assertEqual(self.entries(roster_id)["count"], 1)

    def test_names_are_required(self):
        roster_id, path = self.make_roster()
        page = self.register(path, "Lovelace", "  ").get_data(as_text=True)
        self.assertIn("obligatoires", page)
        self.assertEqual(self.entries(roster_id)["count"], 0)

    def test_a_closed_list_refuses_then_reopens(self):
        roster_id, path = self.make_roster()
        self.admin.post("/admin/listes/%d/close" % roster_id)
        page = self.register(path).get_data(as_text=True)
        self.assertIn("close", page)
        self.assertEqual(self.entries(roster_id)["count"], 0)
        self.admin.post("/admin/listes/%d/open" % roster_id)
        self.register(path)
        self.assertEqual(self.entries(roster_id)["count"], 1)

    def test_an_unknown_link_says_so(self):
        resp = self.app.test_client().get("/l/ZZZZZZ")
        self.assertEqual(resp.status_code, 404)
        self.assertIn("Liste introuvable", resp.get_data(as_text=True))

    def test_the_list_is_kept_and_an_entry_can_be_removed(self):
        roster_id, path = self.make_roster()
        self.register(path, "Lovelace", "Ada")
        self.register(path, "Hopper", "Grace")
        data = self.entries(roster_id)
        # Ordre alphabetique, celui d'une liste d'appel.
        self.assertEqual([e["last_name"] for e in data["entries"]],
                         ["Hopper", "Lovelace"])
        page = self.admin.get("/admin/").get_data(as_text=True)
        self.assertIn("B2 CDA", page)
        self.admin.post("/admin/listes/%d/entrees/%d/delete"
                        % (roster_id, data["entries"][0]["id"]))
        self.assertEqual(self.entries(roster_id)["count"], 1)

    def test_deleting_a_list_removes_its_entries(self):
        roster_id, path = self.make_roster()
        self.register(path)
        self.admin.post("/admin/listes/%d/delete" % roster_id)
        self.assertEqual(
            self.admin.get("/admin/listes/%d" % roster_id).status_code, 404)
        conn = sqlite3.connect(self.path)
        self.assertEqual(
            conn.execute("SELECT COUNT(*) FROM roster_entry").fetchone()[0], 0)
        conn.close()

    def test_excel_export(self):
        from openpyxl import load_workbook
        roster_id, path = self.make_roster()
        self.register(path, "Lovelace", "Ada")
        self.register(path, "=1+1", "Bob")      # restera du texte
        resp = self.admin.get("/admin/listes/%d/export.xlsx" % roster_id)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("liste-B2_CDA.xlsx", resp.headers["Content-Disposition"])
        sheet = load_workbook(io.BytesIO(resp.data)).active
        rows = list(sheet.iter_rows(values_only=True))
        self.assertEqual(rows[0], ("Nom", "Prénom",
                                   "Date et heure d'enregistrement"))
        self.assertEqual([r[:2] for r in rows[1:]],
                         [("=1+1", "Bob"), ("Lovelace", "Ada")])
        self.assertEqual(sheet.cell(2, 1).data_type, "s")
        self.assertIsInstance(rows[1][2], datetime.datetime)

    def test_the_teacher_pages_require_login(self):
        roster_id, path = self.make_roster()
        anon = self.app.test_client()
        self.assertEqual(anon.get("/admin/listes/%d" % roster_id).status_code,
                         302)
        self.assertEqual(
            anon.get("/admin/api/listes/%d" % roster_id).status_code, 401)
        self.assertEqual(anon.get("/admin/listes/%d/export.xlsx"
                                  % roster_id).status_code, 302)
        self.assertEqual(anon.post("/admin/listes",
                                   data={"title": "X"}).status_code, 302)

    def test_the_projection_opens_in_its_own_window(self):
        roster_id, path = self.make_roster()
        page = self.admin.get("/admin/listes/%d" % roster_id) \
                         .get_data(as_text=True)
        url = "/admin/listes/%d/projection" % roster_id
        # Un lien vers une fenetre nommee : la page de la liste reste libre.
        self.assertRegex(page, r'href="%s"' % re.escape(url))
        self.assertIn('target="evalio-projection-%d"' % roster_id, page)
        self.assertNotIn('id="projection"', page)

        projection = self.admin.get(url).get_data(as_text=True)
        self.assertIn("B2 CDA", projection)
        self.assertIn('data-url="http://localhost%s"' % path, projection)
        self.assertIn("projecting", projection)
        self.assertEqual(self.app.test_client().get(url).status_code, 302)

    def test_a_list_can_be_deleted_from_the_dashboard(self):
        roster_id, path = self.make_roster()
        self.register(path)
        page = self.admin.get("/admin/").get_data(as_text=True)
        action = 'action="/admin/listes/%d/delete"' % roster_id
        self.assertIn(action, page)
        # A cote du bouton Excel, et avec une confirmation.
        excel = page.index("/admin/listes/%d/export.xlsx" % roster_id)
        self.assertLess(excel, page.index(action))
        self.assertIn("Supprimer définitivement la liste « B2 CDA » et ses "
                      "1 inscrit ?", page)
        self.admin.post("/admin/listes/%d/delete" % roster_id)
        page = self.admin.get("/admin/").get_data(as_text=True)
        self.assertNotIn(action, page)

    def test_a_list_is_capped(self):
        from atelier import roster
        roster_id, path = self.make_roster()
        saved, roster.MAX_ENTRIES = roster.MAX_ENTRIES, 2
        try:
            for i in range(3):
                page = self.register(path, "Eleve%d" % i, "Test") \
                           .get_data(as_text=True)
        finally:
            roster.MAX_ENTRIES = saved
        self.assertIn("complète", page)
        self.assertEqual(self.entries(roster_id)["count"], 2)


class EmailRosterTest(RosterTest):
    """La case « adresse e-mail » : la liste de classe, plus une adresse.

    Hérite de `RosterTest` pour ses outils ; ses propres tests rejouent ceux
    de la liste de classe, qui doivent rester verts.
    """

    def make_email_roster(self, title="Formation cyber"):
        resp = self.admin.post("/admin/listes",
                               data={"title": title, "ask_email": "1"})
        roster_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
        page = self.admin.get("/admin/listes/%d" % roster_id) \
                         .get_data(as_text=True)
        url = re.search(r'data-url="([^"]+)"', page).group(1)
        return roster_id, urllib.parse.urlparse(url).path

    def register_email(self, path, email, last="Lovelace", first="Ada"):
        return self.app.test_client().post(
            path, data={"last_name": last, "first_name": first,
                        "email": email})

    def test_one_folding_card_with_an_email_box(self):
        page = self.admin.get("/admin/").get_data(as_text=True)
        self.assertIn('<details class="card fold" data-fold="roster" open>',
                      page)
        self.assertIn("admin_folds.js", page)
        self.assertIn('type="checkbox" name="ask_email"', page)
        self.assertIn("Demander aussi l'adresse e-mail", page)
        # Plus de carte à part pour les e-mails.
        self.assertNotIn("Récupération e-mail", page)
        self.assertEqual(page.count('class="card fold"'), 1)

    def test_both_kinds_share_the_card_and_the_email_one_is_tagged(self):
        self.make_roster("B2 CDA")
        self.make_email_roster("Formation cyber")
        page = self.admin.get("/admin/").get_data(as_text=True)
        fin = page.index("</details>", page.index('data-fold="roster"'))
        self.assertLess(page.index("B2 CDA"), fin)
        self.assertLess(page.index("Formation cyber"), fin)
        cellules = dict(re.findall(
            r'<td class="strong">([^<{]+?)\s*(<span class="tag".*?)?</td>',
            page, re.S))
        self.assertEqual(sorted(cellules), ["B2 CDA", "Formation cyber"])
        self.assertIn("e-mail", cellules["Formation cyber"])
        self.assertEqual(cellules["B2 CDA"], "")

    def test_only_the_email_list_asks_for_an_address(self):
        _, classe = self.make_roster()
        _, emails = self.make_email_roster()
        client = self.app.test_client()
        self.assertNotIn('name="email"', client.get(classe)
                         .get_data(as_text=True))
        form = client.get(emails).get_data(as_text=True)
        self.assertIn('type="email" name="email"', form)
        self.assertIn('autocomplete="email"', form)

    def test_an_auditor_leaves_an_address(self):
        roster_id, path = self.make_email_roster()
        page = self.register_email(path, " ada@exemple.fr ") \
                   .get_data(as_text=True)
        self.assertIn("ada@exemple.fr", page)
        self.assertIn("est enregistrée", page)
        entry = self.entries(roster_id)["entries"][0]
        self.assertEqual((entry["last_name"], entry["first_name"],
                          entry["email"]),
                         ("Lovelace", "Ada", "ada@exemple.fr"))
        teacher = self.admin.get("/admin/listes/%d" % roster_id) \
                            .get_data(as_text=True)
        self.assertIn("<th>Adresse e-mail</th>", teacher)
        self.assertIn("window.ROSTER_EMAIL = true", teacher)

    def test_a_malformed_address_is_refused(self):
        roster_id, path = self.make_email_roster()
        for faute in ("", "ada.exemple.fr", "ada@exemple", "ada @exemple.fr"):
            with self.subTest(adresse=faute):
                page = self.register_email(path, faute).get_data(as_text=True)
                self.assertIn("pas valide", page)
                # Le nom saisi n'est pas perdu.
                self.assertIn('value="Lovelace"', page)
        self.assertEqual(self.entries(roster_id)["count"], 0)

    def test_coming_back_corrects_the_address(self):
        roster_id, path = self.make_email_roster()
        self.register_email(path, "ada@exemple.fr")
        page = self.register_email(path, "ada.lovelace@exemple.fr",
                                   "LOVELACE", "ada").get_data(as_text=True)
        self.assertIn("a été remplacée", page)
        data = self.entries(roster_id)
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["entries"][0]["email"],
                         "ada.lovelace@exemple.fr")
        page = self.register_email(path, "ada.lovelace@exemple.fr") \
                   .get_data(as_text=True)
        self.assertIn("Rien n'a été ajouté", page)

    def test_a_class_list_ignores_an_address(self):
        roster_id, path = self.make_roster()
        self.register_email(path, "ada@exemple.fr")
        self.assertEqual(self.entries(roster_id)["entries"][0]["email"], "")

    def test_an_unchecked_box_makes_a_class_list(self):
        """Ni case ni ancien champ `kind` : une liste de classe ordinaire."""
        resp = self.admin.post("/admin/listes",
                               data={"title": "X", "kind": "email"})
        roster_id = int(resp.headers["Location"].rstrip("/").split("/")[-1])
        page = self.admin.get("/admin/listes/%d" % roster_id) \
                         .get_data(as_text=True)
        self.assertIn("Liste de classe créée", page)
        self.assertNotIn("<th>Adresse e-mail</th>", page)

    def test_excel_export_with_addresses(self):
        from openpyxl import load_workbook
        roster_id, path = self.make_email_roster()
        self.register_email(path, "ada@exemple.fr")
        resp = self.admin.get("/admin/listes/%d/export.xlsx" % roster_id)
        self.assertIn("emails-Formation_cyber.xlsx",
                      resp.headers["Content-Disposition"])
        sheet = load_workbook(io.BytesIO(resp.data)).active
        rows = list(sheet.iter_rows(values_only=True))
        self.assertEqual(rows[0], ("Nom", "Prénom", "Adresse e-mail",
                                   "Date et heure d'enregistrement"))
        self.assertEqual(rows[1][:3], ("Lovelace", "Ada", "ada@exemple.fr"))
        self.assertEqual(sheet.cell(2, 3).data_type, "s")
        self.assertIsInstance(rows[1][3], datetime.datetime)
        self.assertEqual(sheet.auto_filter.ref, "A1:D2")

    def test_the_projection_mentions_the_address(self):
        roster_id, _path = self.make_email_roster()
        page = self.admin.get("/admin/listes/%d/projection" % roster_id) \
                         .get_data(as_text=True)
        self.assertIn("et votre adresse e-mail", page)


if __name__ == "__main__":
    unittest.main(verbosity=2)
