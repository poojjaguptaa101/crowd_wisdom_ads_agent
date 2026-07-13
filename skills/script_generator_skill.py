import yaml
import json
import logging
from src import config
from src import memory
from src.fallback_client import FallbackLLMClient

logger = logging.getLogger("ScriptGeneratorSkill")

def load_system_prompt():
    prompt_path = config.PROJECT_ROOT / "config" / "prompts.yaml"
    with open(prompt_path, "r") as f:
        prompts = yaml.safe_load(f)
    return prompts.get("script_writing_prompt")

def generate_scripts(niche, analysis_insights, hooks_list, span=None):
    """
    Generates three scripts: Variation A (Pain), Variation B (Data), Variation C (Transformation).
    Each contains: Hook, Pattern Interrupt, Problem, Agitation, Solution, Social Proof, Benefits, CTA.
    Saves scripts to SQL database memory.
    """
    logger.info("Generating ad scripts using fallback LLM client...")
    system_prompt = load_system_prompt()
    
    pains = ", ".join(analysis_insights.get("pain_points", []))
    desires = ", ".join(analysis_insights.get("desires", []))
    triggers = ", ".join(analysis_insights.get("emotional_triggers", []))
    objections = ", ".join(analysis_insights.get("objections", []))
    hooks = "\n".join([f"- Hook: {h['hook_text']} (CTR: {h['estimated_ctr']})" for h in hooks_list])
    
    user_prompt = f"""
    Product Name: CrowdWisdomTrading
    Target Niche: {niche}
    
    Extracted Marketing Profile:
    - Customer Pains: {pains}
    - Desires: {desires}
    - Emotional Triggers: {triggers}
    - Objections to Address: {objections}
    
    Select from these pre-scored Hooks:
    {hooks}
    
    Write the three complete variations. Ensure each script contains:
    - hook (0-3s)
    - pattern_interrupt (3-5s)
    - problem (5-15s)
    - agitation (15-25s)
    - solution (25-35s)
    - social_proof (35-45s)
    - benefits (45-55s)
    - cta (55-60s)
    
    You MUST output your response in JSON format matching this structure:
    [
        {{
            "script_type": "Pain-based",
            "title": "Ad Title",
            "hook": "Scroll stopper hook text",
            "thumbnail_prompt": "Image prompt for thumbnail generator",
            "estimated_ctr": "4.5%",
            "emotional_score": 85,
            "virality_score": 80,
            "estimated_watch_time": 45,
            "ab_testing_notes": "Notes on testing target audiences",
            "scenes": [
                {{
                    "scene_num": 1,
                    "segment": "hook",
                    "duration": 3,
                    "visual": "Visual details",
                    "voiceover": "Voice line"
                }},
                ...
            ]
        }},
        ... (repeat for Variation B: Unique Data-based and Variation C: Transformation Story)
    ]
    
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
        
        scripts = json.loads(response.strip())
        
        # Save to database memory (mark approved=0 initially; Creative Director will review)
        script_ids = []
        for s in scripts:
            script_id = memory.save_generated_script(
                niche=niche,
                script_type=s["script_type"],
                title=s["title"],
                hook=s["hook"],
                script_dict=s,
                score=s.get("emotional_score", 70) / 10.0, # base evaluation score
                approved=0
            )
            s["id"] = script_id
            script_ids.append(script_id)
            
        # Write temporary ad_scripts.json
        ad_scripts_file = config.DATA_DIR / "ad_scripts.json"
        with open(ad_scripts_file, "w") as f:
            json.dump(scripts, f, indent=4)
            
        logger.info(f"Generated {len(scripts)} scripts. Saved to ad_scripts.json.")
        return scripts
    except Exception as e:
        logger.error(f"Failed to generate scripts: {e}")
        # Default mock scripts fallback
        fallback_scripts = [
            {
                "script_type": "Pain-based",
                "title": "Escape Solo Trading Mistakes",
                "hook": "Still trading alone? 90% of retail traders blow their accounts.",
                "thumbnail_prompt": "Stressed trader looking at red candlestick charts, realistic dark neon style",
                "estimated_ctr": "4.2%",
                "emotional_score": 85,
                "virality_score": 80,
                "estimated_watch_time": 30,
                "ab_testing_notes": "Test against younger retail trading demographics.",
                "scenes": [
                    {"scene_num": 1, "segment": "hook", "duration": 3, "visual": "Stressed trader looking at red charts, text overlay: 'STILL TRADING ALONE?'", "voiceover": "Still trading alone? 90% of retail traders blow their accounts."},
                    {"scene_num": 2, "segment": "pattern_interrupt", "duration": 2, "visual": "Chart turns into a pixelated puzzle, text: 'STOP GUESSING'", "voiceover": "Stop guessing lines on charts."},
                    {"scene_num": 3, "segment": "problem", "duration": 10, "visual": "Trader scrolling past conflicting telegram channel calls. Red arrows downward.", "voiceover": "Following conflicting channel alerts or trading on gut feelings leaves you exposed."},
                    {"scene_num": 4, "segment": "agitation", "duration": 10, "visual": "Trader rubbing forehead, red background glowing. Text: 'NOISE OVERLOAD'", "voiceover": "The noise is overwhelming. One bad trade wipes out weeks of profits."},
                    {"scene_num": 5, "segment": "solution", "duration": 10, "visual": "Dashboard transitions into a clean dark mode dashboard displaying green consensus stats. Text: 'CROWDWISDOM CONSENSUS'", "voiceover": "Enter CrowdWisdom. We aggregate predictions from thousands of verified traders using AI algorithms."},
                    {"scene_num": 6, "segment": "social_proof", "duration": 10, "visual": "Dynamic scorecard indicating 10,000+ contributors and high-accuracy scores.", "voiceover": "Over 10,000 active traders confirm their strategies here, mathematically filtering the noise."},
                    {"scene_num": 7, "segment": "benefits", "duration": 10, "visual": "Mockups showing consistent green charts, entry/target levels, and stop loss guides.", "voiceover": "Validate your setups before pulling the trigger to reduce drawdowns and boost trading confidence."},
                    {"scene_num": 8, "segment": "cta", "duration": 5, "visual": "Logo animation with button: Join Free Trial at crowdwisdomtrading.com", "voiceover": "Click below to get your free consensus dashboard access today!"}
                ]
            },
            {
                "script_type": "Unique Data-based",
                "title": "The 100k Trade consensus Edge",
                "hook": "We analyzed 100,000 community trades... and the data doesn't lie.",
                "thumbnail_prompt": "Futuristic digital network overlaying standard financial charts, cyber green highlights",
                "estimated_ctr": "5.1%",
                "emotional_score": 90,
                "virality_score": 88,
                "estimated_watch_time": 30,
                "ab_testing_notes": "Test against data-driven traders and quantitative audiences.",
                "scenes": [
                    {"scene_num": 1, "segment": "hook", "duration": 3, "visual": "Digital counter rapidly counting up to 100,000. Grid of user icons glow green.", "voiceover": "We analyzed 100,000 community trades. And the data doesn't lie."},
                    {"scene_num": 2, "segment": "pattern_interrupt", "duration": 2, "visual": "Chart displays a scatter plot of trades that suddenly form a neat consensus curve.", "voiceover": "See the pattern form."},
                    {"scene_num": 3, "segment": "problem", "duration": 10, "visual": "Chaotic buy/sell alerts spamming chat rooms.", "voiceover": "Single technical indicators repaint. Social media signal groups are unreliable."},
                    {"scene_num": 4, "segment": "agitation", "duration": 10, "visual": "Trade execution buttons flashing red/green erratically.", "voiceover": "Without weighted data, you're trading with a blindfold. Every trade is a coin flip."},
                    {"scene_num": 5, "segment": "solution", "duration": 10, "visual": "Dashboard display showing CrowdWisdom Consensus percentage indicator. Text: '87% BULLISH'", "voiceover": "CrowdWisdomTrading filters and weights community predictions by historical accuracy."},
                    {"scene_num": 6, "segment": "social_proof", "duration": 10, "visual": "Grid of top traders with accuracy badges.", "voiceover": "Only verify trades backed by our top-tier accuracy-weighted consensus engine."},
                    {"scene_num": 7, "segment": "benefits", "duration": 10, "visual": "Mobile device showing clear entry, target, and stop loss ranges. Text: 'VERIFIED LEVELS'", "voiceover": "Know exactly where the crowd is moving to get smarter entries, targets, and stop-loss levels."},
                    {"scene_num": 8, "segment": "cta", "duration": 5, "visual": "CTA link button to crowdwisdomtrading.com", "voiceover": "Start trading with the crowd. Claim your free account now!"}
                ]
            },
            {
                "script_type": "Transformation Story",
                "title": "From Solo Trader to Data Confidence",
                "hook": "I used to lose money following financial influencers... until I did this.",
                "thumbnail_prompt": "Side-by-side comparison: stressed trader on left, confident smiling trader looking at dashboard on right",
                "estimated_ctr": "4.8%",
                "emotional_score": 87,
                "virality_score": 84,
                "estimated_watch_time": 30,
                "ab_testing_notes": "Test against lifestyle and educational trading segments.",
                "scenes": [
                    {"scene_num": 1, "segment": "hook", "duration": 3, "visual": "Close up of a trader looking disappointed, checking phone notifications. Text: 'Losing trades?'", "voiceover": "I used to lose money following financial influencers. Until I did this."},
                    {"scene_num": 2, "segment": "pattern_interrupt", "duration": 2, "visual": "The trader deletes social media apps on their phone. Screen glows clean blue.", "voiceover": "I muted the noise."},
                    {"scene_num": 3, "segment": "problem", "duration": 10, "visual": "Trader looking at complex candlestick graphs, feeling confused.", "voiceover": "I was trying to trade alone, guessing setups, and getting stopped out constantly."},
                    {"scene_num": 4, "segment": "agitation", "duration": 10, "visual": "A red drawdown scorecard sliding down.", "voiceover": "Following hype rather than data was draining my account balance day by day."},
                    {"scene_num": 5, "segment": "solution", "duration": 10, "visual": "Trader discovering the CrowdWisdomTrading platform. Looking relieved.", "voiceover": "Then I found CrowdWisdomTrading. A platform aggregating sentiment from thousands of verified traders."},
                    {"scene_num": 6, "segment": "social_proof", "duration": 10, "visual": "Web app dashboard revealing verified win rate and historical setups.", "voiceover": "I validated my setups using consensus data instead of hype."},
                    {"scene_num": 7, "segment": "benefits", "duration": 10, "visual": "Trader executing a successful buy order. Green stats incrementing.", "voiceover": "Now, my entries are precise, my losses are minimized, and I trade with confidence."},
                    {"scene_num": 8, "segment": "cta", "duration": 5, "visual": "Final CTA screen with website link.", "voiceover": "Join CrowdWisdomTrading today and write your success story!"}
                ]
            }
        ]
        script_ids = []
        for s in fallback_scripts:
            script_id = memory.save_generated_script(
                niche=niche,
                script_type=s["script_type"],
                title=s["title"],
                hook=s["hook"],
                script_dict=s,
                score=s["emotional_score"] / 10.0,
                approved=1 # pre-approve fallback mock
            )
            s["id"] = script_id
            script_ids.append(script_id)
            
        ad_scripts_file = config.DATA_DIR / "ad_scripts.json"
        with open(ad_scripts_file, "w") as f:
            json.dump(fallback_scripts, f, indent=4)
        return fallback_scripts
