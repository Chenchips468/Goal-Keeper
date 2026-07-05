# Skill: User Intent Classifier

## Purpose
Analyze a user's input statement to identify, interpret, and grammatically correct their core intent in a descriptive sentence format (e.g. `"User wants to..."`).

## Grammar-Fixed & Interpreted Output Rules
The output must represent a grammar-corrected, natural language description of what the user wants to do:
* `"i wanna learn piano"` $\rightarrow$ **`"User wants to learn piano"`**
* `"my goal is to cook"` $\rightarrow$ **`"User wants to cook"`**
* `"I would like to practice smash 2 hours every day"` $\rightarrow$ **`"User wants to practice smash 2 hours every day"`**

## Classification Intent Formulations

1. **`Goal Intake`**
   * **Interpretation**: `"User wants to [action/goal]"` (with verbs corrected like `"wanna"` $\rightarrow$ `"want to"`).
   
2. **`Progress Reflection`**
   * **Interpretation**: `"User wants to reflect on and log progress for [topic] practice"`.

3. **`Status Check`**
   * **Interpretation**: `"User wants to check their current streak, level, or quest status"`.

4. **`Limit Adjustment`**
   * **Interpretation**: `"User wants to adjust their daily/weekly study limits to: [value]"`.

## AI Prompt Formulation
1. **Prompt**: `"Interpret and describe what the user wants to say/achieve from this message: \"{text}\", correcting any spelling or grammar (e.g. \"User wants to...\"). Return only the interpreted sentence."`
2. **Grammar Correction heuristics**: Matches verbs and removes conversational contractions.
