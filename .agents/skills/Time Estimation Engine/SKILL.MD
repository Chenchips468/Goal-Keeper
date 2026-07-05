---
name: time-estimation-engine
description: |
  Analyzes user goals, constraints, and initial metrics to estimate the total required effort 
  and break milestones down into individual time-stamped tasks. Use this skill immediately 
  after intake or when a user requests a feasibility triage.
  Do NOT use for tracking daily XP, streaks, or processing end-of-day progress logs.
version: 1.0.0
license: MIT
allowed-tools: [Read, Write]
metadata:
  author: william-chen
---

# Skill: Time-Estimation Engine

## Purpose
Analyze any user-provided goal (no matter how vague) and generate realistic time estimations for its milestones and tasks while validating workload feasibility against user-defined deadlines.

## When to use
- Use immediately after a new goal statement is submitted to calculate the initial project scope[cite: 4].
- Use when performing the Feasibility Triage check to see if a deadline matches a user's weekly time caps[cite: 4].
- Use to assign a precise `time_estimation` parameter to freshly generated micro-tasks[cite: 1, 4].

## When NOT to use
- Do not use for managing daily game mechanics like leveling up, tracking streaks, or processing reflection XP.

## Time-Estimation Logic

### 1. Algorithmic Calibration Base
- Parse intake metadata parameters: `goal_statement`, `deadline`, `max_hours_per_week`, and `initial_metrics`[cite: 4].
- Break down the objective into functional sub-tasks, matching complexity directly to the user's starting proficiency level scores[cite: 1, 4].
- Assign an upfront `time_estimation` value in minutes to every atomic task[cite: 1, 4].

### 2. Feasibility Guardrail Math
- Calculate the total required effort: $T_{total} = \sum(\text{task estimates})$.
- Calculate weeks remaining until the deadline: $W = \frac{\text{deadline date} - \text{current date}}{7}$.
- Compute the required weekly velocity: $V_{req} = \frac{T_{total}}{W}$.
- Evaluate the parameters against user boundaries:
  - If $V_{req} > \text{max\_hours\_per\_week}$: Trigger a **Feasibility Warning Event**[cite: 4]. Flag that the budget contradicts the deadline and risks user burnout[cite: 4].
  - Intercept the workflow to prompt the user for a compromise adjustment: extend the timeline, expand the weekly cap, or narrow down the goal scope[cite: 4].

## Examples
- **Input:** "Learn C++ systems programming in 2 weeks while working 5 hours a week."
  **Output:**
  ```json
  {
    "status": "unreasonable_detected",
    "total_estimated_hours": 40,
    "required_weekly_hours": 20,
    "user_max_weekly_hours": 5,
    "warning_message": "Warning: Your current weekly limit of 5 hours makes your 2-week deadline mathematically impossible for this scope. Would you like to extend the deadline, shift your weekly hours, or scale back the target?"
  }