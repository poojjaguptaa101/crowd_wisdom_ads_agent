import logging
from src import kanban
from src import logger as telemetry
from skills import quality_checker_skill

logger = logging.getLogger("CreativeDirectorAgent")

class CreativeDirectorAgent:
    def __init__(self, task_id=None):
        self.task_id = task_id
        self.agent_name = "Creative Director Agent"

    def run(self, scripts):
        span = telemetry.AgentSpan(self.agent_name, f"Review and score {len(scripts)} scripts")
        logger.info("Creative Director Agent starting execution...")
        
        if self.task_id:
            kanban.update_task_status(self.task_id, "In Progress")
            kanban.add_task_comment(self.task_id, "Evaluating script flow, hooks, headlines, CTAs...")
            
        reviewed_scripts = []
        approved_count = 0
        
        try:
            for s in scripts:
                script_id = s.get("id")
                # Evaluate and score
                score, approved, feedback = quality_checker_skill.review_and_score_script(script_id, s, span=span)
                
                s["evaluation_score"] = score
                s["approved"] = approved
                s["feedback"] = feedback
                reviewed_scripts.append(s)
                
                if approved:
                    approved_count += 1
                    
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Review complete. Approved {approved_count}/{len(scripts)} scripts scoring >= 8/10.")
                kanban.update_task_status(self.task_id, "Done")
                
            span.complete("Success")
            return reviewed_scripts
        except Exception as e:
            logger.error(f"Creative Director Agent failed: {e}")
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Failed: {str(e)}")
                kanban.update_task_status(self.task_id, "Failed")
            span.complete("Failed")
            return scripts
        
pocket_director = CreativeDirectorAgent
