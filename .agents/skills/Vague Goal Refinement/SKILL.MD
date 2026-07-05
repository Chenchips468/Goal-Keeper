# Skill: Vague Goal Refinement

## Purpose
Detect vague, abstract, or non-actionable goals and guide the user to make them specific, measurable, and action-oriented.

## Instructions
1. **Detect Vague Goals**: A goal is vague if it is less than 3 words, or contains generic terms (e.g. "learn code", "get fit", "be happy", "learn math", "smile", "read") without a concrete target.
2. **Formulate Specific Alternatives**:
   - For C++: Suggest "Build a simple memory allocator in C++" or "Complete the C++ systems tutorial".
   - For Personal Habits (smiling, fitness, etc.): Suggest "Practice mirror smile drills for 5 minutes daily" or "Smile at 3 colleagues each morning".
   - For Machine Learning: Suggest "Build a baseline model pipeline for the Kaggle House Prices competition".
   - For Generic Goals: Suggest "Complete 3 research tasks to narrow down scope" or "Establish a 1-week daily trial routine".
3. **Trigger A2UI Overlay**: Instead of accepting the vague goal directly, prompt the user with a warning overlay containing these specific refinement options or a text input to refine their statement.
