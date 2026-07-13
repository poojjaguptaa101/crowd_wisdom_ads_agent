import json
import logging
from src import config
from src import memory

logger = logging.getLogger("RankAdsSkill")

def rank_and_deduplicate_ads():
    """
    Retrieves scraped ads from memory, filters duplicates,
    ranks them by heuristic engagement scores, and saves to winning_ads.json.
    """
    logger.info("Ranking and deduplicating scraped ads...")
    raw_ads = memory.get_all_scraped_ads()
    
    seen_texts = set()
    unique_ads = []
    
    for ad in raw_ads:
        text = ad.get("ad_text", "").strip()
        if not text:
            continue
        # Normalize text to remove minor differences (whitespace, casing)
        norm_text = " ".join(text.lower().split())
        if norm_text not in seen_texts:
            seen_texts.add(norm_text)
            unique_ads.append(ad)
            
    # Rank ads using a heuristic scoring method
    # Heuristic factors: Length of copy, presence of action CTA keywords (trial, verify, join, edge)
    ranked_ads = []
    for ad in unique_ads:
        score = 50.0 # base score
        text = ad.get("ad_text", "").lower()
        
        # Length penalty/bonus (aim for optimal ad length 100-300 chars)
        text_len = len(text)
        if 150 <= text_len <= 350:
            score += 15
        elif text_len > 350:
            score += 5
            
        # Trigger words bonus
        trigger_words = ["lose", "guru", "verify", "consensus", "edge", "verify", "collective", "smart money", "trial"]
        for word in trigger_words:
            if word in text:
                score += 5
                
        ranked_ads.append({
            "ad_id": ad.get("ad_id"),
            "ad_text": ad.get("ad_text"),
            "advertiser": ad.get("advertiser"),
            "scraped_at": ad.get("scraped_at"),
            "engagement_score": round(score, 2)
        })
        
    # Sort by engagement score descending
    ranked_ads.sort(key=lambda x: x["engagement_score"], reverse=True)
    
    # Save top ads to winning_ads.json
    winning_ads_file = config.DATA_DIR / "winning_ads.json"
    with open(winning_ads_file, "w") as f:
        json.dump(ranked_ads, f, indent=4)
        
    logger.info(f"Deduplicated to {len(ranked_ads)} ads. Saved to winning_ads.json.")
    return ranked_ads
