from typing import List, Dict, Any
from src.engine import AdaptiveCoachingEngine
from src.agents import Orchestrator
from src.app_renderer import render_reflection_report, render_successful_intake

class GameMaster:
    def __init__(self):
        self.engine = AdaptiveCoachingEngine()
        self.orchestrator = Orchestrator(self.engine)
        self.trajectory: List[str] = []

    def get_trajectory(self) -> List[str]:
        return self.trajectory

    def clear_trajectory(self):
        self.trajectory.clear()

    def run_intake(
        self,
        goal_statement: str,
        deadline: str,
        max_hours_per_week: float,
        max_hours_per_day: float,
        user_level: str = None,
        provider: str = None,
        model: str = None,
        api_key: str = None
    ) -> Dict[str, Any]:
        """Runs the goal intake stage and returns the A2UI block for the first task."""
        self.engine.provider, self.engine.model, self.engine.api_key = provider, model, api_key
        result = self.engine.process_intake(
            goal_statement=goal_statement,
            deadline=deadline,
            max_hours_per_week=max_hours_per_week,
            max_hours_per_day=max_hours_per_day,
            trajectory=self.trajectory,
            user_level=user_level
        )

        tasks = result.get("decomposed_tasks") or []
        if not tasks:
            # Generation was unavailable (no key / quota / error) — no fallback.
            result["a2ui_block"] = None
            result["generation_failed"] = True
            print("\n[Intake] Task generation unavailable — no fallback.")
            return result

        a2ui_block = render_successful_intake(
            goal_statement=result["refined_goal"],
            deadline=deadline,
            max_hours_per_week=max_hours_per_week,
            max_hours_per_day=max_hours_per_day,
            first_task=tasks[0],
            user_intent=result.get("user_intent", "Goal Intake")
        )
        result["a2ui_block"] = a2ui_block
        print(f"\n[Intake Success UI Output]:\n{a2ui_block}")

        return result

    def run_reflection(
        self,
        current_user_level: str,
        assigned_quest_estimate_minutes: int,
        reflection_report: Dict[str, Any],
        goal_statement: str = None,
        completed_titles: List[str] = None,
        goal_type: str = None,
        provider: str = None,
        model: str = None,
        api_key: str = None
    ) -> Dict[str, Any]:
        """Runs the reflection stage and outputs A2UI block."""
        self.engine.provider, self.engine.model, self.engine.api_key = provider, model, api_key
        result = self.engine.calibrate_end_of_day(
            current_user_level=current_user_level,
            assigned_quest_estimate_minutes=assigned_quest_estimate_minutes,
            reflection_report=reflection_report,
            trajectory=self.trajectory,
            goal_statement=goal_statement,
            completed_titles=completed_titles,
            goal_type=goal_type
        )
        
        # Output choice picker layout as A2UI block
        a2ui_block = render_reflection_report(current_user_level, assigned_quest_estimate_minutes)
        result["a2ui_block"] = a2ui_block
        print(f"\n[Reflection UI Output]:\n{a2ui_block}")
        
        return result

    def run_chat(
        self,
        goal_statement: str,
        messages: List[Dict[str, str]] = None,
        current_tasks: List[Dict[str, Any]] = None,
        user_level: str = None,
        experience: str = None,
        provider: str = None,
        model: str = None,
        api_key: str = None
    ) -> Dict[str, Any]:
        """Conversational task refinement for the goal page."""
        self.engine.provider, self.engine.model, self.engine.api_key = provider, model, api_key
        return self.engine.chat_tasks(
            goal_statement=goal_statement,
            messages=messages,
            current_tasks=current_tasks,
            user_level=user_level,
            experience=experience,
        )

    def run_classify_experience(
        self,
        text: str,
        known_tags: List[str] = None,
        provider: str = None,
        model: str = None,
        api_key: str = None
    ) -> Dict[str, Any]:
        """Classifies a free-text experience note into a category tag + summary."""
        self.engine.provider, self.engine.model, self.engine.api_key = provider, model, api_key
        return self.engine.classify_experience(text=text, known_tags=known_tags)

    def run_chat_experience(
        self,
        messages: List[Dict[str, str]] = None,
        categories: List[str] = None,
        skills: List[Dict[str, str]] = None,
        provider: str = None,
        model: str = None,
        api_key: str = None
    ) -> Dict[str, Any]:
        """Conversational experience-profile builder for the Experience page."""
        self.engine.provider, self.engine.model, self.engine.api_key = provider, model, api_key
        return self.engine.chat_experience(messages=messages, categories=categories, skills=skills)

    def run_agent_chat(
        self,
        messages: List[Dict[str, str]] = None,
        goal_title: str = None,
        current_tasks: List[Dict[str, Any]] = None,
        skills: List[Dict[str, str]] = None,
        situation: str = None,
        daily_planner: bool = False,
        goal_titles: List[str] = None,
        provider: str = None,
        model: str = None,
        api_key: str = None
    ) -> Dict[str, Any]:
        """Multi-agent coach: the Orchestrator routes the turn to the Planner or the
        Mentor specialist (one LLM call), across all the chatbot pages."""
        self.engine.provider, self.engine.model, self.engine.api_key = provider, model, api_key
        return self.orchestrator.handle({
            "messages": messages, "goal_title": goal_title,
            "current_tasks": current_tasks, "skills": skills, "situation": situation,
            "daily_planner": daily_planner, "goal_titles": goal_titles,
        })

    def check_daily_time(self, micro_steps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validates daily micro-steps total time budget."""
        res = self.engine.validate_daily_time(micro_steps)
        if res.get("status") == "overload_warning":
            self.trajectory.append("overload_intervention")
        return res
