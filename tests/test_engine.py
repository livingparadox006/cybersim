import os
import sys
import unittest

APP_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app")
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import engine  # noqa: E402


class TestScenarios(unittest.TestCase):
    def setUp(self):
        self.scenarios = engine.load_scenarios()

    def test_at_least_six_scenarios(self):
        self.assertGreaterEqual(len(self.scenarios), 6)

    def test_validation_no_errors(self):
        for sid, s in self.scenarios.items():
            self.assertEqual(engine.validate_scenario(s), [], msg=sid)

    def test_start_node_exists(self):
        for sid, s in self.scenarios.items():
            self.assertIn(s["start"], s["nodes"])

    def test_all_choices_resolve(self):
        for sid, s in self.scenarios.items():
            for nid, node in s["nodes"].items():
                if node.get("type") != "decision":
                    continue
                for c in node.get("choices", []):
                    nxt = c.get("next")
                    if nxt is not None:
                        self.assertIn(nxt, s["nodes"], msg="%s/%s -> %s" % (sid, nid, nxt))

    def test_reachability_and_no_deadends(self):
        for sid, s in self.scenarios.items():
            reachable = engine.reachable_nodes(s)
            # all nodes should be reachable
            self.assertEqual(set(s["nodes"].keys()), reachable, msg=sid)
            # every decision node has at least one choice leading somewhere
            for nid, node in s["nodes"].items():
                if node.get("type") == "decision":
                    self.assertTrue(node.get("choices"), msg="%s/%s" % (sid, nid))

    def test_outcome_reachable_expert_path(self):
        for sid, s in self.scenarios.items():
            state = engine.start_session(sid)
            # follow best-practice choices
            steps = 0
            while state["status"] == "in_progress" and steps < 50:
                node = s["nodes"].get(state["currentNode"])
                if node is None or node.get("type") != "decision":
                    break
                bp = None
                for c in node.get("choices", []):
                    if c.get("bestPractice"):
                        bp = c
                        break
                if bp is None:
                    bp = node["choices"][0]
                state, fb, outcome = engine.apply_choice(state, bp["id"])
                steps += 1
            self.assertEqual(state["status"], "completed", msg=sid)
            self.assertIsNotNone(outcome, msg=sid)

    def test_bad_path_reaches_outcome(self):
        for sid, s in self.scenarios.items():
            state = engine.start_session(sid)
            steps = 0
            while state["status"] == "in_progress" and steps < 50:
                node = s["nodes"].get(state["currentNode"])
                if node is None or node.get("type") != "decision":
                    break
                # pick worst (non-best-practice) choice
                pick = None
                for c in node.get("choices", []):
                    if not c.get("bestPractice"):
                        pick = c
                        break
                if pick is None:
                    pick = node["choices"][0]
                state, fb, outcome = engine.apply_choice(state, pick["id"])
                steps += 1
            self.assertEqual(state["status"], "completed", msg=sid)

    def test_scoring_math(self):
        sid = list(self.scenarios.keys())[0]
        state = engine.start_session(sid)
        s = self.scenarios[sid]
        node = s["nodes"][state["currentNode"]]
        c = node["choices"][0]
        new_state, fb, outcome = engine.apply_choice(state, c["id"])
        # if not terminal, force by walking
        steps = 0
        while new_state["status"] == "in_progress" and steps < 50:
            node = s["nodes"].get(new_state["currentNode"])
            if node is None or node.get("type") != "decision":
                break
            c = node["choices"][0]
            new_state, fb, outcome = engine.apply_choice(new_state, c["id"])
            steps += 1
        if new_state["status"] == "completed":
            o = engine.score_outcome(new_state)
            self.assertIn(o["grade"], "ABCDF")
            self.assertGreaterEqual(o["overall"], 0)
            self.assertLessEqual(o["overall"], 100)
            self.assertEqual(o["totalDecisions"], len(new_state["history"]))

    def test_unknown_choice_raises(self):
        sid = list(self.scenarios.keys())[0]
        state = engine.start_session(sid)
        with self.assertRaises(ValueError):
            engine.apply_choice(state, "nope-xyz")

    def test_unknown_scenario_raises(self):
        with self.assertRaises(KeyError):
            engine.start_session("does-not-exist")


class TestExport(unittest.TestCase):
    def test_export_markdown_and_json(self):
        import export as ex
        scs = engine.load_scenarios()
        sid = list(scs.keys())[0]
        s = scs[sid]
        state = engine.start_session(sid)
        # walk expert path to completion
        steps = 0
        while state["status"] == "in_progress" and steps < 50:
            node = s["nodes"].get(state["currentNode"])
            if node is None or node.get("type") != "decision":
                break
            bp = None
            for c in node.get("choices", []):
                if c.get("bestPractice"):
                    bp = c
                    break
            if bp is None:
                bp = node["choices"][0]
            state, fb, outcome = engine.apply_choice(state, bp["id"])
            steps += 1
        self.assertEqual(state["status"], "completed")
        md = ex.to_markdown(state, s)
        self.assertTrue(len(md) > 100)
        j = ex.to_json(state, s)
        self.assertIn("session", j)
        self.assertIn("outcome", j)


if __name__ == "__main__":
    unittest.main()
