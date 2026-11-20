"""Task-planning prompts are owned by evoagentx.agents.task_planner.TaskPlanner.

TaskPlanner.plan assembles the prompt with the actual worker roles, capabilities,
and task limit. Keeping that prompt beside its validated output schema avoids a
second template drifting away from the executable planning contract.

The prompt also carries delivery discipline (single canonical artifact, explicit
fix + re-verification tasks before any final sign-off, shared_read instructions
for review tasks) added after the Mid_Test review exposed unclosed fix loops.
"""

