"""Task-planning prompts are owned by evoagentx.agents.task_planner.TaskPlanner.

TaskPlanner.plan assembles the prompt with the actual worker roles, capabilities,
and task limit. Keeping that prompt beside its validated output schema avoids a
second template drifting away from the executable planning contract.
"""

