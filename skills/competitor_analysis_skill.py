import yaml
import json
import logging
from src import config
from src import memory
from src.fallback_client import FallbackLLMClient

logger = logging.getLogger("CompetitorAnalysisSkill")

def load_system_prompt():
    prompt_path = config.PROJECT_ROOT / "config" / "prompts.yaml"
    with open(prompt_path, "r") as f:
        prompts = yaml.safe_load(f)
    return prompts.get("competitor_research_prompt")

def perform_competitor_research(niche="trading sentiment", span=None):
    """
    Researches trading sentiment/indicator platforms (e.g. TradingView sentiment, alert services).
    Generates competitor_report.json.
    """
    logger.info(f"Researching competitor landscapes for: {niche}")
    system_prompt = load_system_prompt()
    
    user_prompt = f"""
    Please generate a comparative research analysis for CrowdWisdomTrading against standard competitors in the niche '{niche}'.
    
    You MUST output your response in JSON format matching this structure:
    {{
        "competitors": [
            {{
                "name": "Competitor Name",
                "messaging": "Primary core message",
                "pricing": "e.g., $49/mo subscription",
                "positioning": "How they position themselves in the market",
                "offers": "Their hooks / free features",
                "testimonials": "Style of social proof used"
            }}
        ],
        "positioning_recommendation": "How CrowdWisdomTrading can stand out using collective sentiment."
    }}
    
    Ensure you return ONLY clean JSON. Do not wrap in markdown blocks or include pre-text.
    """
    
    try:
        client = FallbackLLMClient()
        response = client.execute_chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
            span=span
        )
        
        report = json.loads(response.strip())
        
        # Save to database memory
        memory.save_competitor_report(niche, report)
        
        # Save to competitor_report.json
        report_file = config.DATA_DIR / "competitor_report.json"
        with open(report_file, "w") as f:
            json.dump(report, f, indent=4)
            
        logger.info(f"Competitor research report saved to {report_file}.")
        return report
    except Exception as e:
        logger.error(f"Failed to perform competitor research: {e}")
        fallback_report = {
            "competitors": [
                {
                    "name": "TradingView Sentiment",
                    "messaging": "Technical indicator-driven buy/sell sentiment",
                    "pricing": "Free basic, Pro from $15/mo to $60/mo",
                    "positioning": "Charting platform with automated indicator sentiments",
                    "offers": "Standard indicators, community scripts",
                    "testimonials": "Forum posts, script likes"
                },
                {
                    "name": "Standard Signals Channels (Telegram/Discord)",
                    "messaging": "Direct alerts with high win-rate guarantees",
                    "pricing": "$50 - $150/mo VIP groups",
                    "positioning": "Expert trader alert channels",
                    "offers": "Free channel preview, screenshot proof",
                    "testimonials": "Screenshots of winning MT4/MT5 trade alerts"
                }
            ],
            "positioning_recommendation": "CrowdWisdomTrading should focus on aggregating verified trader predictions, scoring them by historical accuracy. Unlike technical indicators or single gurus, collective wisdom weights predictions mathematically to filter noise."
        }
        memory.save_competitor_report(niche, fallback_report)
        return fallback_report
