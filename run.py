import sys
import argparse
import logging
import subprocess
from src import config
from src import kanban
from src import memory
from src import ads_manager
from src import script_agent
from src import video_agent
from src import telegram_bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("HermesRunner")

def run_production_pipeline(niche="trading psychology"):
    """
    Runs the full multi-agent marketing pipeline end-to-end.
    - Scrapes & dedups ads (Ads Manager Agent)
    - Extracts marketing copy metrics (Marketing Intelligence Agent)
    - Researches competitor positioning (Competitor Research Agent)
    - Generates 3 A/B script variations (Script Agent)
    - Review and score scripts (Creative Director Agent)
    """
    logger.info("==================================================")
    logger.info(f"Starting Production-Grade AI Marketing Pipeline for: {niche}")
    logger.info("==================================================")
    
    # Initialize DBs
    kanban.initialize_db()
    kanban.reset_board()
    memory.initialize_memory_db()
    
    # Initialize tasks on Kanban board
    t1 = kanban.create_task("Scrape Competitor Ads", f"Scrape Meta Ads library for niche: {niche}", "Ads Manager Agent")
    t2 = kanban.create_task("Analyze Competitor Messaging", "Run marketing analysis and score hooks", "Marketing Intelligence Agent")
    t3 = kanban.create_task("Competitor Landscape Research", "Research competitor pricing, messaging & positioning", "Competitor Research Agent")
    t4 = kanban.create_task("Draft Script Variations", "Draft Pain, Data, and Transformation scripts", "Script Agent")
    t5 = kanban.create_task("Review Scripts", "Grade scripts and refine hook/CTA flow", "Creative Director Agent")
    
    # 1. Ads Manager
    logger.info("\n--- [Agent 1] Running Ads Manager Agent ---")
    from src.agents.ads_manager_agent import AdsManagerAgent
    ads = AdsManagerAgent(t1).run(niche)
    if not ads:
        logger.error("Ads Manager failed. Aborting pipeline.")
        return False
        
    # 2. Marketing Intelligence
    logger.info("\n--- [Agent 2] Running Marketing Intelligence Agent ---")
    from src.agents.marketing_intelligence_agent import MarketingIntelligenceAgent
    insights = MarketingIntelligenceAgent(t2).run(ads)
    
    # 3. Competitor Research
    logger.info("\n--- [Agent 3] Running Competitor Research Agent ---")
    from src.agents.competitor_research_agent import CompetitorResearchAgent
    CompetitorResearchAgent(t3).run(niche)
    
    # 4. Script Agent
    logger.info("\n--- [Agent 4] Running Script Agent ---")
    from src.agents.script_agent import ScriptAgent
    scripts = ScriptAgent(t4).run(niche, insights)
    
    # 5. Creative Director Review
    logger.info("\n--- [Agent 5] Running Creative Director Agent ---")
    from src.agents.creative_director_agent import CreativeDirectorAgent
    reviewed = CreativeDirectorAgent(t5).run(scripts)
    
    logger.info("\n==================================================")
    logger.info("Pipeline Dry Run completed! Pre-rendering script index 0...")
    logger.info("==================================================")
    
    # Pre-render first script as a sanity check
    from src.agents.video_production_agent import VideoProductionAgent
    t6 = kanban.create_task(
        f"Render Video: Script #{reviewed[0]['id']}",
        f"Compile scenes and export MP4 ad video for script #{reviewed[0]['id']}.",
        "Video Production Agent"
    )
    video_path = VideoProductionAgent(t6).run(reviewed[0]['id'], reviewed[0], niche)
    
    logger.info(f"Sanity video rendering successful: {video_path}")
    print("\nFinal Kanban Board:")
    print(kanban.format_board_markdown())
    return True

def main():
    parser = argparse.ArgumentParser(description="Hermes AI Marketing Automation Platform Runner")
    parser.add_argument("action", choices=["setup", "pipeline", "bot", "server", "dashboard"], help="Action to run: setup DBs, run pipeline, run bot, run legacy server, or run Streamlit dashboard.")
    parser.add_argument("--niche", default="trading psychology", help="Niche keyword to search and analyze.")
    args = parser.parse_args()
    
    if args.action == "setup":
        logger.info("Initializing databases...")
        kanban.initialize_db()
        memory.initialize_memory_db()
        logger.info("Setup complete. Databases initialized.")
        
    elif args.action == "pipeline":
        run_production_pipeline(args.niche)
        
    elif args.action == "bot":
        missing = config.validate_config()
        if missing:
            logger.error(f"Missing configuration: {', '.join(missing)}")
            sys.exit(1)
        logger.info("Starting Telegram Bot listener...")
        telegram_bot.start_bot()
        
    elif args.action == "server":
        logger.info("Starting legacy HTTP control server on http://localhost:8000/...")
        from src import web_server
        web_server.start_server()
        
    elif args.action == "dashboard":
        import os
        port = os.getenv("PORT", "8501")
        logger.info(f"Starting Streamlit Dashboard on port {port}...")
        cmd = [sys.executable, "-m", "streamlit", "run", "src/streamlit_app.py", "--server.port", port, "--server.address", "0.0.0.0"]
        try:
            subprocess.run(cmd, check=True)
        except KeyboardInterrupt:
            logger.info("Streamlit server stopped.")

if __name__ == "__main__":
    main()
