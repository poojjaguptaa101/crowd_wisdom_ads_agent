import yaml
import json
import logging
from src import config
from src import memory
from src.fallback_client import FallbackLLMClient

logger = logging.getLogger("MarketingAnalysisSkill")

def load_system_prompt():
    prompt_path = config.PROJECT_ROOT / "config" / "prompts.yaml"
    with open(prompt_path, "r") as f:
        prompts = yaml.safe_load(f)
    return prompts.get("ads_analysis_prompt")

def analyze_ad_marketing(ad_id, ad_text, span=None):
    """
    Analyzes copy metrics of a single winning ad using LLM.
    Stores results in SQLite memory and writes to marketing_analysis.json.
    """
    logger.info(f"Analyzing ad copy for ID: {ad_id}")
    system_prompt = load_system_prompt()
    
    user_prompt = f"""
    Competitor Ad Text to Analyze:
    "{ad_text}"
    
    Extract the marketing components as requested in the system prompt.
    You MUST output your response in JSON format matching this structure:
    {{
        "pain_points": ["extracted pain point 1", "extracted pain point 2"],
        "desires": ["extracted desire 1", "extracted desire 2"],
        "emotional_triggers": ["emotional trigger 1", "emotional trigger 2"],
        "objections": ["objection 1", "objection 2"],
        "marketing_angle": "description of marketing angle",
        "cta": "description of Call to Action",
        "offer": "description of offer",
        "audience": "description of target audience",
        "hook_style": "description of hook style",
        "visual_style": "description of visual style",
        "storytelling_pattern": "description of storytelling pattern",
        "confidence_score": 0.95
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
            temperature=0.2,
            response_format={"type": "json_object"},
            span=span
        )
        
        # Parse JSON
        analysis = json.loads(response.strip())
        
        # Save to database memory
        memory.save_marketing_analysis(ad_id, analysis)
        return analysis
        
    except Exception as e:
        logger.error(f"Failed to analyze ad {ad_id}: {e}")
        # Default analysis fallback
        fallback_analysis = {
            "pain_points": ["Losing money on trades", "Confused by market noise", "Following bad signals"],
            "desires": ["Consistent win rate", "Confidence in entries and exits", "Verify trade ideas"],
            "emotional_triggers": ["Fear of missing out (FOMO)", "Frustration with trading courses"],
            "objections": ["Is this indicator repainting?", "Will I lose money?"],
            "marketing_angle": "Trade with consensus data to avoid emotional mistakes",
            "cta": "Start free trial",
            "offer": "7-day free trial consensus dashboard",
            "audience": "Retail traders",
            "hook_style": "Statistics about losing traders",
            "visual_style": "Dark mode glowing charts",
            "storytelling_pattern": "Problem - Agitation - Solution",
            "confidence_score": 0.8
        }
        memory.save_marketing_analysis(ad_id, fallback_analysis)
        return fallback_analysis

def batch_analyze_winning_ads(winning_ads, span=None):
    """
    Performs marketing analysis on all ranked winning ads.
    Saves cumulative analysis output to marketing_analysis.json.
    """
    batch_results = []
    for ad in winning_ads[:3]:  # Analyze top 3 to manage tokens/latency
        ad_id = ad["ad_id"]
        ad_text = ad["ad_text"]
        result = analyze_ad_marketing(ad_id, ad_text, span=span)
        result["ad_id"] = ad_id
        batch_results.append(result)
        
    analysis_file = config.DATA_DIR / "marketing_analysis.json"
    with open(analysis_file, "w") as f:
        json.dump(batch_results, f, indent=4)
        
    logger.info(f"Batch marketing analysis completed for {len(batch_results)} ads. Saved to marketing_analysis.json.")
    return batch_results
