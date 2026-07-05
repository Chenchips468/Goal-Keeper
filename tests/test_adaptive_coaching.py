import os
import json
import unittest
from src.game_master import GameMaster
from src import llm

# Deterministic stub for task generation. The engine is LLM-only (no heuristic
# fallback), so tests inject canned tasks instead of calling Gemini / the network.
_STUB_TASKS = [
    {"title": "Stub generated task one", "phase": "Phase A", "time_estimation": 30},
    {"title": "Stub generated task two", "phase": "Phase B", "time_estimation": 45},
]

class TestAdaptiveCoaching(unittest.TestCase):
    def setUp(self):
        self.gm = GameMaster()
        self._orig_generate_json = llm.generate_json
        llm.generate_json = lambda prompt, temperature=0.4, provider=None, model=None, api_key=None: list(_STUB_TASKS)

    def tearDown(self):
        llm.generate_json = self._orig_generate_json

    def test_scenarios_from_json(self):
        # Resolve path to the JSON file
        current_dir = os.path.dirname(os.path.abspath(__file__))
        json_path = os.path.join(current_dir, "test_adaptive_coaching.json")
        
        with open(json_path, "r") as f:
            data = json.load(f)
            
        scenarios = data.get("scenarios", [])
        self.assertEqual(len(scenarios), 2, "Expected 2 scenarios in the JSON file.")
        
        for scenario in scenarios:
            stage = scenario["stage"]
            inputs = scenario["input"]
            expected = scenario["expected_trajectory"]
            
            self.gm.clear_trajectory()
            
            print(f"\nRunning stage scenario: {stage}")
            if stage == "intake_success":
                result = self.gm.run_intake(
                    goal_statement=inputs["goal_statement"],
                    deadline=inputs["deadline"],
                    max_hours_per_week=inputs["max_hours_per_week"],
                    max_hours_per_day=inputs["max_hours_per_day"]
                )
                print(f"Intake assessment output: {result}")

                # Assert A2UI success block is present with the first decomposed task
                self.assertIn("a2ui_block", result)
                self.assertTrue(result["a2ui_block"].startswith("<a2ui-json>"))
                self.assertTrue(result["a2ui_block"].endswith("</a2ui-json>"))
                self.assertIn("goal_info_card", result["a2ui_block"])
                self.assertIn("Daily Quest", result["a2ui_block"])
                self.assertTrue(result["decomposed_tasks"])

            elif stage == "end_of_day_reflection":
                result = self.gm.run_reflection(
                    current_user_level=inputs["current_user_level"],
                    assigned_quest_estimate_minutes=inputs["assigned_quest_estimate_minutes"],
                    reflection_report=inputs["reflection_report"]
                )
                print(f"End-of-day reflection output: {result}")
                
                # Assert A2UI ChoicePicker block is present
                self.assertIn("a2ui_block", result)
                self.assertTrue(result["a2ui_block"].startswith("<a2ui-json>"))
                self.assertTrue(result["a2ui_block"].endswith("</a2ui-json>"))
                self.assertIn("ChoicePicker", result["a2ui_block"])
                self.assertIn("Low (0-40)", result["a2ui_block"])
                
            else:
                self.fail(f"Unknown stage: {stage}")
                
            actual = self.gm.get_trajectory()
            print(f"Expected Trajectory: {expected}")
            print(f"Actual Trajectory:   {actual}")
            self.assertEqual(actual, expected, f"Trajectory mismatch for stage: {stage}")

    def test_vague_goal_refinement(self):
        self.gm.clear_trajectory()
        result = self.gm.run_intake(
            goal_statement="learn c++",
            deadline="unlimited",
            max_hours_per_week=10,
            max_hours_per_day=2
        )
        
        self.assertIn("a2ui_block", result)
        self.assertFalse(result["is_vague"])
        self.assertEqual(result["goal_classification"], "Learn a Skill for the First Time")
        
        actual = self.gm.get_trajectory()
        expected = ["classify_user_intent", "identify_goal", "classify_goal_type", "classify_ongoing_vs_finishable", "decompose_goal"]
        self.assertEqual(actual, expected)

if __name__ == "__main__":
    unittest.main()
