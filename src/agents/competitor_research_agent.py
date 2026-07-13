import logging
from src import kanban
from src import logger as telemetry
from skills import competitor_analysis_skill

logger = logging.getLogger("CompetitorResearchAgent")

class CompetitorResearchAgent:
    def __init__(self, task_id=None):
        self.task_id = task_id
        self.agent_name = "Competitor Research Agent"

    def run(self, niche="trading sentiment"):
        span = telemetry.AgentSpan(self.agent_name, f"Research competitors for niche: {niche}")
        logger.info("Competitor Research Agent starting execution...")
        
        if self.task_id:
            kanban.update_task_status(self.task_id, "In Progress")
            kanban.add_task_comment(self.task_id, f"Running competitive research on competitor frameworks in: {niche}")
            
        try:
            report = competitor_analysis_skill.perform_competitor_research(niche, span=span)
            
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Research complete. Saved report to competitor_report.json.")
                kanban.update_task_status(self.task_id, "Done")
                
            span.complete("Success")
            return report
        except Exception as e:
            logger.error(f"Competitor Research Agent failed: {e}")
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Failed: {str(e)}")
                kanban.update_task_status(self.task_id, "Failed")
            span.complete("Failed")
            return None
