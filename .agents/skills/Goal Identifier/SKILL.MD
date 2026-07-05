# Skill: Goal Identifier

## Purpose
Extract the core actionable goal from conversational or conversational-style user statements. Directly feeds the raw statement to the AI model to identify the goal.

## Core Conversion Rules
Conversational inputs are mapped directly to their actionable core:
* `"I want to learn piano"` $\rightarrow$ **`"learn piano"`**
* `"my goal is to cook"` $\rightarrow$ **`"cook"`**
* `"I would like to practice smash 2 hours every day"` $\rightarrow$ **`"practice smash 2 hours every day"`**

## AI Direct Identification
Directly feeds the user's sentence into the Gemini model:
1. **Prompt**: `"Extract the core actionable goal from the user input: \"{goal_statement}\". Return only the core goal, stripping all conversational filler."`
2. The AI uses semantic intent mapping and verb-extraction to isolate the primary goal action (e.g., *learn*, *practice*, *cook*, *build*, *run*) and extracts the core target.
