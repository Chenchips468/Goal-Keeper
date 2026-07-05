import json
from typing import Dict, Any, List
from a2ui.schema.manager import A2uiSchemaManager
from a2ui.basic_catalog.provider import BasicCatalog
from a2ui.schema.constants import VERSION_0_9
from src.engine import AdaptiveCoachingEngine

# Load catalog schema definitions to enforce layout constraints
schema_manager = A2uiSchemaManager(
    version=VERSION_0_9,
    catalogs=[BasicCatalog.get_config(version=VERSION_0_9)]
)
catalog = schema_manager.get_selected_catalog()
engine_helper = AdaptiveCoachingEngine()

def load_initial_ui() -> Dict[str, Any]:
    path = ".agents/skills/Gamification Engine/Assets/LayoutTemplates.json"
    with open(path, "r") as f:
        layout = json.load(f)
    
    # Remove header_card from root children for a clean, simplified UI
    for comp in layout["updateComponents"]["components"]:
        if comp["id"] == "root":
            if "header_card" in comp["children"]:
                comp["children"].remove("header_card")
            break
            
    catalog.validator.validate(layout)
    return layout

def format_a2ui_block(layout: Dict[str, Any]) -> str:
    """Formats layout JSON into <a2ui-json> string block."""
    json_str = json.dumps(layout, indent=2)
    return f"<a2ui-json>\n{json_str}\n</a2ui-json>"

def render_vague_refinement_overlay(goal_statement: str, alternatives: List[str]) -> str:
    """
    Renders the layout template with quest_card replaced by a vague refinement overlay
    containing specific alternative suggestions.
    """
    layout = load_initial_ui()
    components = layout["updateComponents"]["components"]
    
    for comp in components:
        if comp["id"] == "quest_card":
            comp["child"] = "vague_overlay"
            break
            
    vague_children = ["vague_title", "vague_msg"]
    for i in range(len(alternatives)):
        vague_children.append(f"option_vague_refine_{i}")
        
    new_components = [
        {
            "id": "vague_overlay",
            "component": "Column",
            "children": vague_children
        },
        {
            "id": "vague_title",
            "component": "Text",
            "text": "Refine Vague Goal",
            "variant": "h2"
        },
        {
            "id": "vague_msg",
            "component": "Text",
            "text": f"Warning: '{goal_statement}' is too vague. Please choose a specific alternative below:"
        }
    ]
    
    for i, alt in enumerate(alternatives):
        new_components.extend([
            {
                "id": f"option_vague_refine_{i}",
                "component": "Button",
                "child": f"lbl_vague_refine_{i}",
                "action": {
                    "event": {
                        "name": "select_vague_refinement",
                        "params": {
                            "refined_goal": alt
                        }
                    }
                }
            },
            {
                "id": f"lbl_vague_refine_{i}",
                "component": "Text",
                "text": alt
            }
        ])
        
    components.extend(new_components)
    
    catalog.validator.validate(layout)
    return format_a2ui_block(layout)

def render_intake_warning(goal_statement: str, warning_message: str) -> str:
    """
    Renders the layout template with quest_card replaced by a warning overlay
    containing options: Modify Deadline, Adjust Scope, Proceed Anyways.
    """
    layout = load_initial_ui()
    components = layout["updateComponents"]["components"]
    
    for comp in components:
        if comp["id"] == "quest_card":
            comp["child"] = "warning_overlay"
            break
            
    new_components = [
        {
            "id": "warning_overlay",
            "component": "Column",
            "children": [
                "warning_title",
                "warning_msg",
                "option_modify_deadline",
                "option_adjust_scope",
                "option_proceed"
            ]
        },
        {
            "id": "warning_title",
            "component": "Text",
            "text": "Feasibility Warning",
            "variant": "h2"
        },
        {
            "id": "warning_msg",
            "component": "Text",
            "text": warning_message
        },
        {
            "id": "option_modify_deadline",
            "component": "Button",
            "child": "lbl_modify_deadline",
            "action": {
                "event": {
                    "name": "modify_deadline"
                }
            }
        },
        {
            "id": "lbl_modify_deadline",
            "component": "Text",
            "text": "Modify Deadline"
        },
        {
            "id": "option_adjust_scope",
            "component": "Button",
            "child": "lbl_adjust_scope",
            "action": {
                "event": {
                    "name": "adjust_scope"
                }
            }
        },
        {
            "id": "lbl_adjust_scope",
            "component": "Text",
            "text": "Adjust Scope"
        },
        {
            "id": "option_proceed",
            "component": "Button",
            "child": "lbl_proceed",
            "action": {
                "event": {
                    "name": "proceed_anyways"
                }
            }
        },
        {
            "id": "lbl_proceed",
            "component": "Text",
            "text": "Proceed Anyways"
        }
    ]
    
    components.extend(new_components)
    
    catalog.validator.validate(layout)
    return format_a2ui_block(layout)

def render_reflection_report(current_user_level: str, assigned_quest_estimate_minutes: int) -> str:
    """
    Renders the layout template with user level updated and quest_card replaced by
    an interactive ChoicePicker for score performance rating.
    """
    layout = load_initial_ui()
    components = layout["updateComponents"]["components"]
    
    for comp in components:
        if comp["id"] == "user_level":
            comp["text"] = f"Level: {current_user_level}"
        elif comp["id"] == "quest_card":
            comp["child"] = "reflection_layout"
            
    new_components = [
        {
            "id": "reflection_layout",
            "component": "Column",
            "children": [
                "reflection_title",
                "performance_picker",
                "submit_reflection_button"
            ]
        },
        {
            "id": "reflection_title",
            "component": "Text",
            "text": f"End of Day Reflection (Estimate: {assigned_quest_estimate_minutes}m)",
            "variant": "h2"
        },
        {
            "id": "performance_picker",
            "component": "ChoicePicker",
            "choices": ["Low (0-40)", "Medium (41-70)", "High (71-100)"],
            "selectedValue": "Low (0-40)"
        },
        {
            "id": "submit_reflection_button",
            "component": "Button",
            "child": "submit_lbl",
            "action": {
                "event": {
                    "name": "submit_score"
                }
            }
        },
        {
            "id": "submit_lbl",
            "component": "Text",
            "text": "Submit Rating"
        }
    ]
    
    components.extend(new_components)
    
    catalog.validator.validate(layout)
    return format_a2ui_block(layout)

def render_successful_intake(
    goal_statement: str,
    deadline: str,
    max_hours_per_week: float,
    max_hours_per_day: float,
    first_task: Dict[str, Any],
    user_intent: str = "Goal Intake"
) -> str:
    """
    Renders the layout template with quest_card updated to show the first task,
    and appends a new card showing the goal and goal type.
    """
    layout = load_initial_ui()
    components = layout["updateComponents"]["components"]
    
    # Classify goal type
    goal_type = engine_helper.classify_goal_type(goal_statement)
    
    for comp in components:
        if comp["id"] == "quest_title":
            comp["text"] = f"Daily Quest: {first_task['title']}"
        elif comp["id"] == "quest_timer":
            comp["text"] = f"Phase: {first_task['phase']} | Est: {first_task['time_estimation']} mins"
        elif comp["id"] == "root":
            if "goal_info_card" not in comp["children"]:
                comp["children"].insert(1, "goal_info_card")
                
    new_components = [
        {
            "id": "goal_info_card",
            "component": "Card",
            "child": "goal_info_layout"
        },
        {
            "id": "goal_info_layout",
            "component": "Column",
            "children": [
                "info_title",
                "info_goal",
                "info_type"
            ]
        },
        {
            "id": "info_title",
            "component": "Text",
            "text": "Intake Goal & Specs",
            "variant": "h2"
        },
        {
            "id": "info_goal",
            "component": "Text",
            "text": f"Goal: {goal_statement}"
        },
        {
          "id": "info_type",
          "component": "Text",
          "text": f"Type: {goal_type}"
        }
    ]
    
    components.extend(new_components)
    
    catalog.validator.validate(layout)
    return format_a2ui_block(layout)

if __name__ == "__main__":
    initial = load_initial_ui()
    print("Initial UI layout loaded and validated:")
    print(format_a2ui_block(initial))
