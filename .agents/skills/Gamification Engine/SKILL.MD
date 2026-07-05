---
name: gamification-engine
description: |
  Processes user quest updates and reports. Use this skill when a user turns in a quest, 
  claims XP, requests streak validation, or requires an adaptive level calibration.
  Do NOT use for high-level goal decomposition or initial feasibility triage.
version: 1.0.0
license: MIT
allowed-tools: [Read, Write]
metadata:
  author: william-chen
---

# Skill: Gamification Engine

## Purpose
Convert daily user goal progress and habit tracking into structured RPG-inspired mechanics to maintain daily momentum and combat user friction.

## When to use
- Use when a user completes or updates their assigned daily Micro-Step (Quest).
- Use when evaluating a user's daily streak status or calculating structural level-ups[cite: 3].
- Use during the End of Day Reflection loop to map user metrics (scores, time spent) into the XP rewards engine[cite: 4].

## When NOT to use
- Do not use when a user is introducing a brand new, highly vague objective from scratch[cite: 3].
- Do not use to evaluate timeline calculations or deadline risks[cite: 4].

## Core Game Mechanics

### 1. XP and Level Progression
- Allocate **10 XP** flat for every verified 5-minute Micro-Step completed successfully[cite: 3].
- Trigger a `Level Up` event every time the user crosses a cumulative threshold of **100 XP**[cite: 3].
- Dynamically alter the reward payout based on performance: multiply base XP if the user beats their estimated time, or reduce difficulty settings if user score report indicates systemic blockages[cite: 3, 4].

### 2. Time-Budget & Streak Safety Loops
- Track a target **0-3 hour** daily timeline limit for active quests[cite: 3].
- If daily total time == 0 hours: Classify the current state as a 'Rest Day'[cite: 3]. Award a flat **+5 XP Recovery Bonus** and protect the user's running streak from breaking[cite: 3].
- If daily total time > 3 hours: Automatically halt further quest allocation and log an 'Overload Intervention'[cite: 4].

### 3. Handoff Semantics (The Resurrection Quest)
- If the user fails to complete an active quest or breaks a streak, do not impose negative punishments[cite: 3].
- Instantly drop all complex milestones from active view and generate a single 'Resurrection Quest' (an ultra-low-friction, 2-minute task) to lower activation energy and rebuild momentum[cite: 3].

## Examples
- **Input:** "I finished my 10-minute code reading quest for today!"
  **Output:** 
  ```json
  {
    "message": "Quest Complete! You cleared the obstacle.",
    "xp_gained": 10,
    "streak_status": "maintained",
    "trigger_level_check": true
  }