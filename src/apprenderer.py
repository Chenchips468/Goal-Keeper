from src.app_renderer import (
    load_initial_ui,
    render_intake_warning,
    render_reflection_report,
    format_a2ui_block
)

if __name__ == "__main__":
    initial = load_initial_ui()
    print("UI Layout Validation Successful!")
    print(format_a2ui_block(initial))
