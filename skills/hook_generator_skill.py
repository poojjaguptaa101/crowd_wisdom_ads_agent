import logging
from src.fallback_client import FallbackLLMClient
import json

logger = logging.getLogger("HookGeneratorSkill")

def generate_and_score_hooks(pains_list, span=None):
    """
    Generates 3 hook variations and scores them based on emotional trigger, estimated CTR, virality, etc.
    """
    logger.info("Generating hooks based on competitor pain points...")
    
    pains = ", ".join(pains_list)
    prompt = f"""
    You are a viral copywriting strategist. Generate three highly engaging scroll-stopping hooks for a trading ad based on these competitor pain points: {pains}
    
    For each hook, assign marketing metrics:
    - hook_text (string)
    - hook_score (1-100)
    - emotional_score (1-100)
    - virality_score (1-100)
    - estimated_ctr (percentage, e.g. "3.5%")
    - watch_time_est_secs (integer, e.g. 5)
    
    You MUST output your response in JSON format matching this structure:
    [
        {{
            "hook_text": "First Hook Here",
            "hook_score": 92,
            "emotional_score": 85,
            "virality_score": 89,
            "estimated_ctr": "4.8%",
            "watch_time_est_secs": 4
        }},
        ...
    ]
    
    Ensure you return ONLY clean JSON. Do not wrap in markdown blocks or include pre-text.
    """
    
    try:
        client = FallbackLLMClient()
        response = client.execute_chat_completion(
            messages=[
                {"role": "system", "content": "You are a hook copywriter that outputs only valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.4,
            response_format={"type": "json_object"},
            span=span
        )
        hooks = json.loads(response.strip())
        return hooks
    except Exception as e:
        logger.error(f"Failed to generate hooks via LLM: {e}. Using fallback hooks.")
        return [
            {
                "hook_text": "Stop trading blindly. 90% of retail traders blow their accounts following single indicators.",
                "hook_score": 88,
                "emotional_score": 80,
                "virality_score": 85,
                "estimated_ctr": "4.2%",
                "watch_time_est_secs": 4
            },
            {
                "hook_text": "We tracked 100,000 community trades. Here is what the data actually says.",
                "hook_score": 92,
                "emotional_score": 82,
                "virality_score": 90,
                "estimated_ctr": "5.1%",
                "watch_time_est_secs": 5
            },
            {
                "hook_text": "How 10,000 top traders' consensus can predict the next market move in real-time.",
                "hook_score": 85,
                "emotional_score": 75,
                "virality_score": 80,
                "estimated_ctr": "3.8%",
                "watch_time_est_secs": 5
            }
        ]
pocket_hooks = generate_and_score_hooks
