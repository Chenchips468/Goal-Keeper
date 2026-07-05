# Skill: Goal Classifier

## Purpose
Determine the type of intake goal to tailor the coaching strategy.

## Classification Categories
1. **One-Time Achievement**: Single landmark completions (e.g. "build a compiler", "finish a project").
2. **Learn a Skill for the First Time**: Acquisition of new knowledge, syntax, or tutorials (e.g. "learn C++ syntax", "learn Python").
3. **Develop a Habit**: Recurring daily or weekly practices (e.g. "practice daily", "do exercises every evening").
4. **Improving an Existing Skill**: Enhancing or refining a skill you already have (e.g. "learn to smile more sweetly", "improve typing speed").

## Instructions
1. Check for explicit keywords:
   - Check for recurring keywords ("daily", "day", "every", "morning", "evening", "habit", "weekly", "period") $\rightarrow$ Classify as **Develop a Habit**.
   - Check for improvement keywords ("improve", "improving", "more sweetly", "better") $\rightarrow$ Classify as **Improving an Existing Skill**.
   - Check for learning keywords ("learn", "understand", "tutorial", "syntax", "basics", "fundamentals") $\rightarrow$ Classify as **Learn a Skill for the First Time**.
2. If no keywords match, the AI uses semantic intent analysis/judgement to classify the goal:
   - Goals centered on one-off outcomes or milestones (e.g., reaching a milestone, completing a product, winning a match) $\rightarrow$ **One-Time Achievement**.
   - Goals centered on ongoing behavioral patterns (e.g., physical routines, lifestyle changes) $\rightarrow$ **Develop a Habit**.
   - Goals centered on initial comprehension, study, or mental training $\rightarrow$ **Learn a Skill for the First Time**.
