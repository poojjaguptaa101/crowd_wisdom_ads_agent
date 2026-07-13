import os
import json
import logging
from openai import OpenAI
from src import config
from src import kanban

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ScriptAgent")

# Default fallback scripts if LLM fails
DEFAULT_SCRIPTS = [
    {
        "type": "Pain-based",
        "title": "Escape the Solo Trading Trap",
        "hook": "Still trading in isolation? 90% of retail traders blow their accounts doing this.",
        "scenes": [
            {
                "scene_num": 1,
                "duration": 5,
                "visual": "A frustrated trader staring at red charts, rubbing their eyes in stress. Big red text overlays: 'LOST AGAIN?'",
                "voiceover": "Still trading in isolation? 90% of retail traders blow their accounts within their first year."
            },
            {
                "scene_num": 2,
                "duration": 7,
                "visual": "A split screen showing a messy news feed on one side and a group of fake 'gurus' posting chat rooms on the other. Text: 'NOISE OVERLOAD'",
                "voiceover": "Following fake gurus or trading on emotion will only drain your capital. The market noise is simply too loud."
            },
            {
                "scene_num": 3,
                "duration": 10,
                "visual": "A clean, modern dashboard showing aggregate trader consensus curves with green bullish overlays. Text: '10,000+ TRADERS CONSENSUS'",
                "voiceover": "But what if you could trade with the wisdom of the crowd? CrowdWisdom aggregates predictions from thousands of verified traders."
            },
            {
                "scene_num": 4,
                "duration": 8,
                "visual": "A bright CTA screen with the CrowdWisdomTrading logo and a laptop mockup showing positive trading metrics. Text: 'TRADE WITH THE CROWD'",
                "voiceover": "Stop guessing. Start confirming. Click below to join CrowdWisdomTrading.com and get your edge today!"
            }
        ]
    },
    {
        "type": "Unique Data-based",
        "title": "The Sentiment Edge",
        "hook": "We tracked 100,000 trading predictions... and the data doesn't lie.",
        "scenes": [
            {
                "scene_num": 1,
                "duration": 5,
                "visual": "Fast-paced digital counters counting up to 100,000. Grid of user profiles lighting up. Text: '100,000+ PREDICTIONS TRACKED'",
                "voiceover": "We tracked over one hundred thousand community predictions. And the data doesn't lie."
            },
            {
                "scene_num": 2,
                "duration": 8,
                "visual": "Animated chart comparing individual predictions (chaotic dots) against the weighted consensus line (smooth curve). Text: 'WEIGHTED ACCURACY'",
                "voiceover": "CrowdWisdomTrading filters and weights predictions based on historical accuracy. You get a direct window into community consensus."
            },
            {
                "scene_num": 3,
                "duration": 10,
                "visual": "Close-up of a mobile screen showing a trading setup alert with entry, target, and stop levels. Text: 'DATA-DRIVEN SETUPS'",
                "voiceover": "When the crowd agrees, markets move. This collective intelligence gives you verified entries, targets, and stops."
            },
            {
                "scene_num": 4,
                "duration": 7,
                "visual": "Logo animation of CrowdWisdomTrading with a 'Get Free Insights' button. Text: 'CROWDWISDOMTRADING.COM'",
                "voiceover": "Get access to our proprietary consensus dashboards. Claim your free account now!"
            }
        ]
    },
    {
        "type": "Crowd Wisdom Value-based",
        "title": "How We Help Your Results",
        "hook": "Your trading results are about to improve. Here is why.",
        "scenes": [
            {
                "scene_num": 1,
                "duration": 5,
                "visual": "A trader smiling, looking at a green chart on a phone. Clean, futuristic vibe. Text: 'TRADING IMPROVED'",
                "voiceover": "Your trading results are about to improve. Here is the statistical truth."
            },
            {
                "scene_num": 2,
                "duration": 8,
                "visual": "Interactive dashboard showing a list of top-performing community analysts. Text: 'LEARN FROM THE BEST'",
                "voiceover": "With CrowdWisdom, you aren't just guessing. You are validating your trades against the best minds in our community."
            },
            {
                "scene_num": 3,
                "duration": 9,
                "visual": "Showcasing a trading scorecard highlighting positive win-rates and reduced drawdowns. Text: 'REDUCE DRAWDOWNS'",
                "voiceover": "Eliminate FOMO and emotional mistakes by confirming your setups before executing. Trade with pure data-backed confidence."
            },
            {
                "scene_num": 4,
                "duration": 8,
                "visual": "Dynamic CTA screen with website URL: crowdwisdomtrading.com. Text: 'START TRADING SMARTER'",
                "voiceover": "Transform your trading results today. Visit CrowdWisdomTrading.com and level up."
            }
        ]
    }
]

def get_llm_client():
    if not config.OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY is not set.")
    return OpenAI(
        base_url=config.OPENROUTER_BASE_URL,
        api_key=config.OPENROUTER_API_KEY
    )

def load_marketing_insights():
    insights_file = config.DATA_DIR / "marketing_insights.json"
    if not insights_file.exists():
        logger.warning("Marketing insights file not found. Using empty insights.")
        return {}
    with open(insights_file, "r") as f:
        return json.load(f)

def generate_ad_scripts(insights):
    """
    Generates three types of ad scripts using OpenRouter LLM based on extracted insights.
    """
    logger.info("Generating ad scripts using LLM...")
    
    pains = ", ".join(insights.get("pain_points", []))
    hooks = ", ".join(insights.get("winning_hooks", []))
    angles = ", ".join(insights.get("core_marketing_angles", []))
    
    prompt = f"""
    You are an expert copywriter and ad creator for CrowdWisdomTrading.com.
    We need to write 3 video ad scripts (30-60 seconds each) based on the following insights:
    - Extracted Competitor Pain Points: {pains}
    - Competitor Hooks: {hooks}
    - Marketing Angles: {angles}
    
    Create three distinct script types:
    1. "Pain-based": Direct focus on key trading pains (e.g., losing money, emotional trades) and presenting CrowdWisdom as the cure.
    2. "Unique Data-based": Showcases our unique community consensus forecasting data and accuracy weights.
    3. "How CrowdWisdom Helps": Direct value proposition (smarter entries/stops, trade confidence).
    
    For each script, provide:
    - A scroll-stopping Hook (first 3-5 seconds).
    - A sequence of scenes (at least 3-4 scenes). Each scene must have:
      - `scene_num` (int)
      - `duration` (in seconds, total script duration should be 30-60 seconds)
      - `visual` (detailed description of what's on screen, suitable for video editors/generators)
      - `voiceover` (spoken voiceover script or large captions)
    
    You MUST output your response in JSON format matching this structure:
    [
        {{
            "type": "Pain-based",
            "title": "Ad Title",
            "hook": "Scroll stopper hook",
            "scenes": [
                {{
                    "scene_num": 1,
                    "duration": 5,
                    "visual": "visual scene description",
                    "voiceover": "voiceover script"
                }}
            ]
        }},
        {{
            "type": "Unique Data-based",
            "title": "Ad Title",
            "hook": "Scroll stopper hook",
            "scenes": [...]
        }},
        {{
            "type": "Crowd Wisdom Value-based",
            "title": "Ad Title",
            "hook": "Scroll stopper hook",
            "scenes": [...]
        }}
    ]
    
    Ensure you return ONLY a clean JSON array of 3 objects, without markdown wrappers or extra text.
    """
    
    try:
        client = get_llm_client()
        response = client.chat.completions.create(
            model=config.LLM_MODEL,
            messages=[
                {"role": "system", "content": "You are a copywriter that outputs only valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3
        )
        
        raw_content = response.choices[0].message.content.strip()
        if raw_content.startswith("```"):
            lines = raw_content.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines[-1].startswith("```"):
                lines = lines[:-1]
            raw_content = "\n".join(lines).strip()
            
        scripts = json.loads(raw_content)
        logger.info("LLM successfully generated 3 ad scripts.")
        return scripts
    except Exception as e:
        logger.error(f"LLM script generation failed: {e}. Using default fallback scripts.")
        return DEFAULT_SCRIPTS

def run_script_agent_pipeline(task_id=None):
    """
    Orchestrates the Script Agent pipeline:
    - Loads marketing insights.
    - Generates 3 scripts.
    - Saves scripts to JSON.
    """
    if task_id:
        kanban.update_task_status(task_id, "In Progress")
        kanban.add_task_comment(task_id, "Loading marketing insights and drafting scripts...")
        
    try:
        insights = load_marketing_insights()
        scripts = generate_ad_scripts(insights)
        
        # Save scripts to JSON
        scripts_file = config.DATA_DIR / "ad_scripts.json"
        with open(scripts_file, "w") as f:
            json.dump(scripts, f, indent=4)
        logger.info(f"Ad scripts saved to {scripts_file}")
        
        if task_id:
            kanban.add_task_comment(task_id, "Generated 3 script variations: Pain-based, Unique Data-based, Value-based.")
            kanban.update_task_status(task_id, "Done")
            
        return True
    except Exception as e:
        logger.error(f"Script Agent pipeline failed: {e}")
        if task_id:
            kanban.add_task_comment(task_id, f"Failed: {str(e)}")
            kanban.update_task_status(task_id, "Failed")
        return False

if __name__ == "__main__":
    run_script_agent_pipeline()
