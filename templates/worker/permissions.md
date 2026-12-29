---
worker: {{AGENT}}
granted_by: {{SUPER}}
grants: []
---
# PERMISSIONS · worker {{AGENT}}

<!-- Written by the worker's super ({{SUPER}}); the worker asks for more with `artel worker send {{SUPER}} …`.
     Both sides apply this file: the worker obeys it, and its super starts it accordingly (the entry of the worker
     in agents/config.yaml: harness and model, `run_as` for another unix user, `env`, `mcp_config`, the slot).
     A super grants no more than it holds itself: `artel worker check` compares the `grants` lists up the tree.
     `grants` are short names of rights that matter for the hierarchy; the defaults understood by artel:
       create-workers   create workers under itself and write their core prompts and permissions
       edit-plan        change statuses of its steps in agents/planning/ROADMAP.md under `artel lock roadmap`
       ask-user         ask the user through `artel ask`
       launch           start other workers and one-off agents (`artel run`, separate harness processes)
       external         act outside the container in the user's name (mail, registrations, publications, money)
       own-core         change its own core.md, permissions.md and SKILL.md (off for everyone by default)
       all              everything its super holds
     A project may add names of its own. -->

- Allowed: {{ALLOWED}} <!-- edits in its directory and its src/ area, commits, web search, which harnesses it may start -->
- Forbidden: {{FORBIDDEN}} <!-- other workers' directories, destructive operations, external actions, spending -->
- Reading: {{READ_SCOPE}} <!-- what it may read: e.g. "nothing above src/<repo> and its own directory", or "everything in the project" -->
- Programs: {{PROGRAMS}} <!-- what it may run: e.g. "no sudo; no network tools except the package manager" -->
- Main plan: {{MAIN_PLANNING}} <!-- read: proposals go through its STATE.md; edit: statuses of its steps under lock -->
- Quotas: {{QUOTA_POLICY}} <!-- thresholds after which it does only cheap work or stops -->
- Questions for the user: {{ASK_POLICY}} <!-- "forbidden" or "allowed only if …"; urgent matters via artel escalate -->
