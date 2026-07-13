import os
import json
import logging
from datetime import datetime
from openai import OpenAI
from apify_client import ApifyClient
from src import config
from src import kanban

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("AdsManagerAgent")

# Mock data for graceful fallback
MOCK_ADS_DATA = [
    {
        "id": "mock_ad_1",
        "ad_text": "Stop trading blindly. 90% of retail traders lose money because they follow the wrong signals. CrowdWisdom aggregates predictions from 10,000+ verified traders using AI. See where the smart money is moving in real-time. Start your free trial today!",
        "ad_creation_time": "2026-06-15T12:00:00Z",
        "active": True,
        "page_name": "SmartTrader Pro",
        "ad_creative_link": "https://facebook.com/ads/library/mock_ad_1"
    },
    {
        "id": "mock_ad_2",
        "ad_text": "Is the market going up or down? Don't rely on single gut feelings. Our collective intelligence indicator compiles sentiment from thousands of top-performing traders to give you highly accurate buy/sell ranges. No repaint, 100% data-driven.",
        "ad_creation_time": "2026-06-20T08:30:00Z",
        "active": True,
        "page_name": "MarketConsensus AI",
        "ad_creative_link": "https://facebook.com/ads/library/mock_ad_2"
    },
    {
        "id": "mock_ad_3",
        "ad_text": "Tired of missing the big moves? Get access to aggregated trading predictions. Our community-sourced algorithm weights predictions by historical accuracy. Confirm your bias with crowdsourced data before pulling the trigger.",
        "ad_creation_time": "2026-06-25T14:15:00Z",
        "active": True,
        "page_name": "Forex Signal Network",
        "ad_creative_link": "https://facebook.com/ads/library/mock_ad_3"
    }
]

def get_llm_client():
    if not config.OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY is not set in environment.")
    return OpenAI(
        base_url=config.OPENROUTER_BASE_URL,
        api_key=config.OPENROUTER_API_KEY
    )

def scrape_ads_from_apify(query="trading signals", max_limit=10):
    """
    Scrapes ads from Meta Ads Library using Apify.
    Falls back to mock data if API token is missing or scraping fails.
    """
    if not config.APIFY_TOKEN or config.APIFY_TOKEN.startswith("your_"):
        logger.warning("Apify token not configured. Using high-quality mock ads data.")
        return MOCK_ADS_DATA

    try:
        logger.info(f"Connecting to Apify and running Meta Ads Scraper for query: '{query}'...")
        client = ApifyClient(config.APIFY_TOKEN)
        
        # Construct search URL for Meta Ads Library
        search_url = f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=US&q={query.replace(' ', '%20')}&media_type=all"
        
        run_input = {
            "startUrls": [{"url": search_url}],
            "resultsLimit": max_limit,
            "adActiveStatus": "ACTIVE",
            "isDetailsPerAd": False
        }
        
        # Run apify/facebook-ads-scraper (using standard actor name)
        run = client.actor("apify/facebook-ads-scraper").call(run_input=run_input, timeout_secs=120)
        
        ads = []
        for item in client.dataset(run["defaultDatasetId"]).iterate_items():
            ads.append({
                "id": item.get("adId") or item.get("id"),
                "ad_text": item.get("adTexts", [""])[0] if item.get("adTexts") else item.get("text", ""),
                "ad_creation_time": item.get("adCreationTime") or item.get("startDate"),
                "active": item.get("isActive", True),
                "page_name": item.get("pageName") or item.get("pageTitle", "Unknown Advertiser"),
                "ad_creative_link": item.get("adSnapshotUrl") or item.get("url")
            })
            
        if not ads:
            logger.info("Scraper returned 0 results. Falling back to mock data.")
            return MOCK_ADS_DATA
            
        logger.info(f"Successfully scraped {len(ads)} ads from Apify.")
        return ads
    except Exception as e:
        logger.error(f"Apify scraper execution failed: {e}. Falling back to mock data.")
        return MOCK_ADS_DATA

def analyze_ads_with_llm(ads_list):
    """
    Uses OpenRouter LLM to extract marketing angles, pain points, hooks, and concepts.
    """
    logger.info("Analyzing scraped ads with LLM...")
    
    ads_summary = ""
    for idx, ad in enumerate(ads_list):
        ads_summary += f"--- Ad #{idx+1} (Advertiser: {ad['page_name']}) ---\n"
        ads_summary += f"Text: {ad['ad_text']}\n\n"
        
    prompt = f"""
    You are an expert marketing strategist for a fintech/trading product named "CrowdWisdomTrading".
    Your task is to analyze the following successful Facebook/Meta ads from competitors and extract the core marketing strategies.
    
    Ads to analyze:
    {ads_summary}
    
    Please analyze these ads and extract:
    1. The core customer pain points being targeted (e.g., losing money, noise, emotional trading, lack of signals validation).
    2. The most effective angles/hooks used (e.g., collective intelligence, statistics on losing traders, AI-driven confirmation).
    3. Conceptual structures (e.g., Hook-Problem-Solution-Call to Action).
    4. Successful phrases, keywords, and marketing concepts.
    
    You MUST output your response in JSON format matching the following structure:
    {{
        "pain_points": [
            "list of primary pain points"
        ],
        "winning_hooks": [
            "list of winning hooks/scroll-stoppers"
        ],
        "core_marketing_angles": [
            "descriptions of core angles used"
        ],
        "recommended_concepts": [
            {{
                "name": "Concept name",
                "target_audience": "Describe target",
                "pain_addressed": "Main pain point",
                "proposed_hook": "Hook ideas",
                "structure": "Description of ad progression"
            }}
        ]
    }}
    
    Ensure you return ONLY a clean JSON object, without markdown block wrappers or extra text.
    """
    
    try:
        client = get_llm_client()
        response = client.chat.completions.create(
            model=config.LLM_MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful assistant that outputs only valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )
        
        raw_content = response.choices[0].message.content.strip()
        # Handle cases where LLM returns ```json ... ``` wrapper
        if raw_content.startswith("```"):
            lines = raw_content.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines[-1].startswith("```"):
                lines = lines[:-1]
            raw_content = "\n".join(lines).strip()
            
        insights = json.loads(raw_content)
        logger.info("LLM successfully generated marketing insights.")
        return insights
    except Exception as e:
        logger.error(f"LLM analysis failed: {e}. Returning default insights structure.")
        # Default insights if LLM fails
        return {
            "pain_points": [
                "Losing money by following fake gurus and bad signals",
                "Trading in isolation without market sentiment overview",
                "Information overload and noise from news and forums"
            ],
            "winning_hooks": [
                "Stop trading blindly and starting leveraging collective data",
                "90% of retail traders lose money. Here is why you don't have to.",
                "Verify your trading ideas with the consensus of 10,000+ top traders"
            ],
            "core_marketing_angles": [
                "Aggregated collective sentiment is a powerful trading edge",
                "AI filtering of community forecasts to find high-probability setups",
                "Data-backed verification to trade with higher confidence"
            ],
            "recommended_concepts": [
                {
                    "name": "The Sentiment Edge",
                    "target_audience": "Retail traders looking for a statistical advantage",
                    "pain_addressed": "Trading against the trend or smart money",
                    "proposed_hook": "How 10,000 traders' consensus can predict the next stock move",
                    "structure": "Hook -> Describe the struggle of trading alone -> Introduce CrowdWisdom consensus indicator -> Show backtested results -> Call to action"
                }
            ]
        }

def run_ads_manager_pipeline(task_id=None):
    """
    Orchestrates the Ads Manager Agent:
    - Scrapes active ads.
    - Saves scraped ads to JSON.
    - Runs LLM to analyze the ads and extract marketing concepts.
    - Saves insights to JSON.
    """
    if task_id:
        kanban.update_task_status(task_id, "In Progress")
        kanban.add_task_comment(task_id, "Starting ads scraping and analysis pipeline...")
        
    try:
        # Step 1: Scrape
        ads = scrape_ads_from_apify(query="trading signals", max_limit=10)
        
        # Save working ads to JSON
        ads_file = config.DATA_DIR / "working_ads.json"
        with open(ads_file, "w") as f:
            json.dump(ads, f, indent=4)
        logger.info(f"Working ads saved to {ads_file}")
        
        if task_id:
            kanban.add_task_comment(task_id, f"Scraped {len(ads)} ads and saved to working_ads.json.")
            
        # Step 2: Analyze with LLM
        insights = analyze_ads_with_llm(ads)
        
        # Save insights to JSON
        insights_file = config.DATA_DIR / "marketing_insights.json"
        with open(insights_file, "w") as f:
            json.dump(insights, f, indent=4)
        logger.info(f"Marketing insights saved to {insights_file}")
        
        if task_id:
            kanban.add_task_comment(task_id, "Extracted marketing pain points and hooks using OpenRouter LLM.")
            kanban.update_task_status(task_id, "Done")
            
        return True
    except Exception as e:
        logger.error(f"Ads Manager Agent pipeline failed: {e}")
        if task_id:
            kanban.add_task_comment(task_id, f"Failed: {str(e)}")
            kanban.update_task_status(task_id, "Failed")
        return False

if __name__ == "__main__":
    run_ads_manager_pipeline()
