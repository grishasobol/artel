---
name: {{AGENT}}-{{SKILL}}
description: Skill “{{SKILL}}” of worker {{AGENT}} in project {{PROJECT}}. {{PURPOSE}} Invoke as /{{AGENT}}-{{SKILL}} [details], or name it as the task of a run of {{AGENT}}.
argument-hint: [details for this run]
---
# {{AGENT}} · {{SKILL}}

<!-- A worker skill is not a harness feature: it is work this worker does again and again, described once, so that
     a run prompt, its super or the user only names it. Written by the worker or by its super. If you are not
     worker {{AGENT}} yet in this session, read agents/workers/{{AGENT}}/SKILL.md first: the skill is done as that
     worker, within its permissions. -->

- What to do: {{TASK_WHAT}}
- Done when: {{TASK_DONE}} <!-- a check another agent can run: a command, a file, a commit -->
- Artifacts and commit: {{TASK_ARTIFACTS}}
- If there is no work: {{TASK_EMPTY}} <!-- e.g. write `done "no work"` to SUMMARY and exit -->
