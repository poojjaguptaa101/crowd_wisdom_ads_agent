import logging
from apify_client import ApifyClient
from src import config
from src import memory

logger = logging.getLogger("SearchAdsSkill")

MOCK_COMPETITOR_ADS = [
    {"adId": "comp_ad_1", "text": "Struggling to make consistent profits trading? Most traders lose money following hype. Switch to data-driven community consensus. Verify trade setups with 10,000+ top traders.", "pageName": "TradingEdge AI"},
    {"adId": "comp_ad_2", "text": "Verify your trading ideas before pulling the trigger. Stop trading blindly on emotions. Get instant buy/sell ranges compiled from verified collective intelligence.", "pageName": "ConsensusAlerts"},
    {"adId": "comp_ad_3", "text": "News noise causing bad entries? Cut through the clutter. Get weighted accuracy metrics from top market analysts today.", "pageName": "SignalVerify"}
]

def search_ads(niche="trading", limit=5):
    """
    Searches active competitor ads via Apify or mock fallback.
    Caches results into persistent SQLite memory database.
    """
    ads = []
    
    if not config.APIFY_TOKEN or config.APIFY_TOKEN.startswith("your_"):
        logger.warning("APIFY_TOKEN is missing. Utilizing mock ads.")
        ads = MOCK_COMPETITOR_ADS
    else:
        try:
            logger.info(f"Scraping competitor ads for niche '{niche}' using Apify...")
            client = ApifyClient(config.APIFY_TOKEN)
            search_url = f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=US&q={niche.replace(' ', '%20')}&media_type=all"
            
            run_input = {
                "startUrls": [{"url": search_url}],
                "resultsLimit": limit,
                "adActiveStatus": "ACTIVE",
                "isDetailsPerAd": False
            }
            run = client.actor("apify/facebook-ads-scraper").call(run_input=run_input, timeout_secs=120)
            
            for item in client.dataset(run["defaultDatasetId"]).iterate_items():
                texts = item.get("adTexts")
                text = texts[0] if texts else (item.get("text") or "")
                
                ads.append({
                    "adId": item.get("adId") or item.get("id"),
                    "text": text,
                    "pageName": item.get("pageName") or item.get("pageTitle", "Unknown Advertiser")
                })
        except Exception as e:
            logger.error(f"Apify scrape failed: {e}. Falling back to mock ads.")
            ads = MOCK_COMPETITOR_ADS
            
    # Cache all scraped ads to sqlite database
    for ad in ads:
        ad_id = ad.get("adId")
        ad_text = ad.get("text")
        page_name = ad.get("pageName")
        memory.cache_scraped_ad(ad_id, niche, ad_text, page_name)
        
    return ads
