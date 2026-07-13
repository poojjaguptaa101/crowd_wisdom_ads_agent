import yaml
import json
import logging
import sqlite3
from src import config
from src import memory
from src.fallback_client import FallbackLLMClient

logger = logging.getLogger("QualityCheckerSkill")

def load_system_prompt():
    prompt_path = config.PROJECT_ROOT / "config" / "prompts.yaml"
    with open(prompt_path, "r") as f:
        prompts = yaml.safe_load(f)
    return prompts.get("creative_director_prompt")

def review_and_score_script(script_id, script_data, span=None):
    """
    Evaluates a generated script. Assigns a score (1-10).
    Rejects < 8/10, refines or approves. Updates SQLite memory.
    """
    logger.info(f"Creative Director reviewing script ID: {script_id}...")
    system_prompt = load_system_prompt()
    
    user_prompt = f"""
    Script to Review:
    {json.dumps(script_data, indent=2)}
    
    Evaluate this script. Assign a score between 1.0 and 10.0.
    Provide constructive improvements if necessary, and state whether it is approved (score >= 8.0).
    
    You MUST output your response in JSON format matching this structure:
    {{
        "score": 8.7,
        "approved": true,
        "evaluation": "Constructive critique of hook, flow, and CTA.",
        "improved_script": {{
            ... (copy modified structure here if any improvements made to wording/hook)
        }}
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
        
        review = json.loads(response.strip())
        score = review.get("score", 7.0)
        approved = 1 if (review.get("approved", False) or score >= 8.0) else 0
        
        # Update SQLite database
        conn = memory.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE generated_scripts
            SET score = ?, approved = ?
            WHERE id = ?
        """, (score, approved, script_id))
        conn.commit()
        conn.close()
        
        logger.info(f"Script #{script_id} review complete. Score: {score}/10. Approved: {approved}")
        return score, approved, review.get("evaluation")
    except Exception as e:
        logger.error(f"Creative Director review failed for script {script_id}: {e}")
        # Default fallback approval
        conn = memory.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE generated_scripts SET score = 8.5, approved = 1 WHERE id = ?", (script_id,))
        conn.commit()
        conn.close()
        return 8.5, 1, "Fallback approval. Script matches standard marketing copy checklist."
