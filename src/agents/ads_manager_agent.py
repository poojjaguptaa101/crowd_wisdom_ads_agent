import logging
from src import kanban
from src import logger as telemetry
from skills import search_ads_skill
from skills import rank_ads_skill

logger = logging.getLogger("AdsManagerAgent")

class AdsManagerAgent:
    def __init__(self, task_id=None):
        self.task_id = task_id
        self.agent_name = "Ads Manager Agent"

    def run(self, niche="trading signals", limit=5):
        span = telemetry.AgentSpan(self.agent_name, f"Scrape and rank ads for: {niche}")
        logger.info("Ads Manager Agent starting execution...")
        
        if self.task_id:
            kanban.update_task_status(self.task_id, "In Progress")
            kanban.add_task_comment(self.task_id, f"Scraping Meta Ads library for niche: {niche}")
            
        try:
            # 1. Scrape ads via Apify skill
            scraped = search_ads_skill.search_ads(niche, limit)
            logger.info(f"Scraped {len(scraped)} ads.")
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Scraped {len(scraped)} raw ads using Apify.")
                
            # 2. Rank and deduplicate ads skill
            ranked = rank_ads_skill.rank_and_deduplicate_ads()
            logger.info(f"Deduplicated to {len(ranked)} winning ads.")
            
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Completed ranking. Saved {len(ranked)} ads to winning_ads.json.")
                kanban.update_task_status(self.task_id, "Done")
                
            span.complete("Success")
            return ranked
        except Exception as e:
            logger.error(f"Ads Manager Agent failed: {e}")
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Failed: {str(e)}")
                kanban.update_task_status(self.task_id, "Failed")
            span.complete("Failed")
            return []
