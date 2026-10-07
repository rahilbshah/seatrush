# SeatRush

A flash-sale event ticketing platform, built as a long-running learning project to
practice production engineering, DevOps on AWS, and safe AI-agent integration.

## Start here
1. Read `docs/HOW_THIS_WORKS.md` (how the Claude setup works; 5 minutes).
2. Read `docs/PRODUCT.md` (what we're building), `docs/ROADMAP.md` (how it grows) and
   `docs/PROJECT_STRUCTURE.md` (where everything goes).
3. Open Claude Code in this folder. Run `/config` and confirm **Output style = Mentor**.
   Approve the project hook if Claude Code asks.
4. Run `/next`.

## Commands
| Command | Use it when |
|---|---|
| `/next` | Starting a session: picks the next task and says if it's plumbing or core |
| `/build <task>` | Plumbing you want written fast, with tests and a walkthrough |
| `/hint [problem]` | You're stuck. Each call goes one step further. |
| `/unblock [error]` | Truly stuck. Gives the full fix and the why. |
| `/review` | Before committing |
| `/explain <concept>` | You want a concept explained in this project's context |
| `/adr <topic>` | Making a design decision |
| `/postmortem <what broke>` | After a "Break it" experiment or a real bug |
| `/quiz` | End of a phase |
| `/log` | End of a session |
| `/conventions [service]` | A pattern repeated, a review settled something, or an ADR was accepted |
| `/checkup` | Every ~2 weeks, or when the session status reports drift |
| *(automatic)* `new-component` | Runs when you start a new app, tool or shared package |
