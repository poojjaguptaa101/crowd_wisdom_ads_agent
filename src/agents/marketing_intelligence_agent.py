import logging
from src import kanban
from src import logger as telemetry
from skills import marketing_analysis_skill

logger = logging.getLogger("MarketingIntelligenceAgent")

class MarketingIntelligenceAgent:
    def __init__(self, task_id=None):
        self.task_id = task_id
        self.agent_name = "Marketing Intelligence Agent"

    def run(self, winning_ads):
        span = telemetry.AgentSpan(self.agent_name, f"Extract copy metrics for {len(winning_ads)} ads")
        logger.info("Marketing Intelligence Agent starting execution...")
        
        if self.task_id:
            kanban.update_task_status(self.task_id, "In Progress")
            kanban.add_task_comment(self.task_id, f"Running deep marketing copy extraction on {len(winning_ads)} ads.")
            
        try:
            # Batch analyze copies using LLM skill
            analysis_results = marketing_analysis_skill.batch_analyze_winning_ads(winning_ads, span=span)
            
            if self.task_id:
                kanban.add_task_comment(self.task_id, "Completed deep analysis. Saved results to marketing_analysis.json.")
                kanban.update_task_status(self.task_id, "Done")
                
            span.complete("Success")
            return analysis_results
        except Exception as e:
            logger.error(f"Marketing Intelligence Agent failed: {e}")
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Failed: {str(e)}")
                kanban.update_task_status(self.task_id, "Failed")
            span.complete("Failed")
            return []
