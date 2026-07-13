import logging
from src import kanban
from src import logger as telemetry
from skills import hook_generator_skill
from skills import script_generator_skill

logger = logging.getLogger("ScriptAgent")

class ScriptAgent:
    def __init__(self, task_id=None):
        self.task_id = task_id
        self.agent_name = "Script Agent"

    def run(self, niche, marketing_insights):
        span = telemetry.AgentSpan(self.agent_name, f"Write ad scripts for: {niche}")
        logger.info("Script Agent starting execution...")
        
        if self.task_id:
            kanban.update_task_status(self.task_id, "In Progress")
            kanban.add_task_comment(self.task_id, "Generating engaging hooks and writing script variations...")
            
        try:
            # 1. Generate & score hooks
            pains_list = marketing_insights[0].get("pain_points", []) if isinstance(marketing_insights, list) and len(marketing_insights) > 0 else marketing_insights.get("pain_points", [])
            hooks = hook_generator_skill.generate_and_score_hooks(pains_list, span=span)
            
            # 2. Write scripts based on hooks and insights
            primary_insight = marketing_insights[0] if isinstance(marketing_insights, list) and len(marketing_insights) > 0 else marketing_insights
            scripts = script_generator_skill.generate_scripts(niche, primary_insight, hooks, span=span)
            
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Scripts generated successfully. Wrote {len(scripts)} scripts. Saved to ad_scripts.json.")
                kanban.update_task_status(self.task_id, "Done")
                
            span.complete("Success")
            return scripts
        except Exception as e:
            logger.error(f"Script Agent failed: {e}")
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Failed: {str(e)}")
                kanban.update_task_status(self.task_id, "Failed")
            span.complete("Failed")
            return []
