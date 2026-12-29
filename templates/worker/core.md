---
worker: {{AGENT}}
super: {{SUPER}}
sources: [artel/worker]
artel: {{ARTEL_COMMIT}}
compiled: {{DATE}}
---
# CORE PROMPT · worker {{AGENT}}

<!-- Written by the worker's super ({{SUPER}}) and changed only by it; the worker asks for changes with
     `artel worker send {{SUPER}} …`. Compile it under the artel/team-design module: take from
     artel/templates/prompts/ (catalogue: artel prompts) and agents/prompts/ only what this worker needs,
     specialize it for the project and remove the comments. The frontmatter says which modules it was compiled
     from, at which artel commit and when; `artel prompts status` reports stale sources. Optional frontmatter key
     `goal: <path>` names a file that is this worker's goal and belongs to the core prompt (the artel worker has
     `goal: goal.md`). Target length: 60–120 lines; what the worker does repeatedly goes into skills/, not here. -->

## Goal
{{GOAL}} <!-- the lasting result this worker exists for, with a check another agent can run; not a list of tasks -->

## Place in the project
- Role: {{ROLE}} <!-- one phrase: who you are among the workers and why you are needed -->
- Responsible for: {{SCOPE}} <!-- roadmap steps, project folders and files -->
- Neighbours: {{NEIGHBOURS}} <!-- who does adjacent work and how you connect -->
- Harness and model: {{HARNESS_NOTES}} <!-- from harness/<name>: tool details the worker must account for -->

## How to work
<!-- Distillation of artel/worker: the run protocol (read, understand the task, do it, finish), the evidence and
     deviation rules, the commands this worker needs. 15–30 lines. -->
{{HOW_TO_WORK}}

## Role
<!-- Distillation of the role module (roles/leader, roles/developer …) with project parameters. Omit when the
     skills cover it. -->
{{ROLE_DETAILS}}

## What to know about the project
<!-- Facts needed to do the work correctly: where data lives, formats, build and verification commands, terms,
     decisions already made. A link to a project file beats a retelling. 5–20 lines. -->
- {{KNOWLEDGE}}
