# Skill: Ongoing vs Finishable Classifier

## Purpose
Determine whether a user's goal is an open-ended/continuous capability (**Ongoing**) or a bounded project with a clear endpoint (**Finishable**). This classification determines whether the coaching engine estimates effort as a weekly cadence or a fixed total hour amount.

## Classification Categories

### 1. Ongoing
Goals representing continuous mastery, habits, or routines without a defined completion endpoint.
* **Examples**: 
  - `"learn how to cook"`
  - `"practice smash 2 hours every day"`
  - `"improve running endurance"`
  - `"learn C++ programming"`
* **Cues**: Broad skill subjects, continuous active verbs (e.g. *cooking*, *running*, *gaming*), or explicit daily/weekly practicing frequency.

### 2. Finishable
Goals representing distinct milestone achievements, projects, or tasks with a clear terminal target.
* **Examples**:
  - `"build a heap allocator in C++"`
  - `"finish a starter cooking tutorial"`
  - `"complete 100 pushups a day for 30 days"`
  - `"solve 10 algebra equations"`
* **Cues**: Concrete verbs (e.g. *build*, *implement*, *complete*, *solve*, *write*, *finish*), specific volumes/limits (e.g. *15 pages*, *30 days*), or distinct product outputs.

## Instructions
1. Check the goal statement for concrete project milestones or target outputs:
   - If the goal statement contains milestone action verbs (e.g. `"build"`, `"implement"`, `"write"`, `"finish"`, `"complete"`, `"solve"`) or specific project limits $\rightarrow$ Classify as **Finishable**.
2. Check for broad open-ended capabilities:
   - If the goal contains broad subjects (e.g. `"cook"`, `"programming"`, `"c++"`, `"machine learning"`, `"run"`, `"fitness"`, `"guitar"`, `"piano"`, `"drawing"`, `"gaming"`) without a bounded terminal milestone $\rightarrow$ Classify as **Ongoing**.
3. Output the result into the intake metadata to calibrate the time-estimation output format.
