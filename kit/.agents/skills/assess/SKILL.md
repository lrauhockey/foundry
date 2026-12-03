---
name: assess
description: Assess how ready a repo (directory) is to be coded by the factory. Use when the user types /assess [directory]. Scores it out of 100 on unit tests, UI tests, characterization tests, architecture docs, coding standards, user stories, infrastructure diagrams, reproducible build and safety, then writes a report and an uplift plan for a coding agent.
---

# Assess (Antigravity)

Read `factory/assess.md` in full and follow it. It holds the steps, the scoring
tables and the output format, and may have changed since your last run, so never
work from memory.

- The directory is the command's argument, else the current directory.
- Ask the questions in step 2 in a single message and wait for the answers.
- Print the score block at the end, as the procedure says.
