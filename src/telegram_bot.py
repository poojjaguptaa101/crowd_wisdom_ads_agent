import os
import json
import logging
import telebot
from src import config
from src import memory
from src import kanban
from src import logger as telemetry
from src.agents.ads_manager_agent import AdsManagerAgent
from src.agents.marketing_intelligence_agent import MarketingIntelligenceAgent
from src.agents.competitor_research_agent import CompetitorResearchAgent
from src.agents.script_agent import ScriptAgent
from src.agents.creative_director_agent import CreativeDirectorAgent
from src.agents.video_production_agent import VideoProductionAgent

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("TelegramBot")

def get_bot():
    if not config.TELEGRAM_BOT_TOKEN or config.TELEGRAM_BOT_TOKEN.startswith("your_"):
        logger.warning("Telegram Bot Token is not set. Telegram bot listener cannot start.")
        return None
    return telebot.TeleBot(config.TELEGRAM_BOT_TOKEN)

def setup_bot_handlers(bot):
    @bot.message_handler(commands=['start', 'help'])
    def send_welcome(message):
        welcome_text = r"""
👋 Welcome to the *Hermes AI Multi-Agent Marketing Platform* for CrowdWisdomTrading!

Available commands:
📊 `/status` \- View current Kanban task board state.
🔍 `/generate [niche]` \- Run the full marketing pipeline (scrape ads, analyze messaging, generate scripts).
📝 `/history` \- List previously generated ad scripts.
🎥 `/render [id]` \- Render video ad for the specified Script ID.
📤 `/export [id]` \- Export Script ID details as a markdown file.
🔄 `/reset` \- Clear all task board tasks.
"""
        bot.reply_to(message, welcome_text, parse_mode='MarkdownV2')

    @bot.message_handler(commands=['status'])
    def show_status(message):
        try:
            board_md = kanban.format_board_markdown()
            # Escape markdown for Telegram MarkdownV2
            escaped_md = board_md.replace("_", "\\_").replace("*", "\\*").replace("[", "\\[").replace("]", "\\]").replace("`", "\\`").replace("#", "\\#").replace("-", "\\-").replace("+", "\\+").replace(".", "\\.").replace("!", "\\!")
            bot.reply_to(message, escaped_md, parse_mode='MarkdownV2')
        except Exception as e:
            bot.reply_to(message, f"Failed to fetch task board: {str(e)}")

    @bot.message_handler(commands=['generate'])
    def run_generate_pipeline(message):
        args = message.text.split()[1:]
        niche = " ".join(args) if args else "trading psychology"
        
        bot.reply_to(message, f"🚀 Starting Hermes Multi-Agent Marketing Team for: '{niche}'...")
        
        # Create tasks on Kanban board
        t1 = kanban.create_task("Scrape Competitor Ads", f"Scrape Meta Ads library for niche: {niche}", "Ads Manager Agent")
        t2 = kanban.create_task("Analyze Competitor Messaging", "Run marketing analysis and score hooks", "Marketing Intelligence Agent")
        t3 = kanban.create_task("Competitor Landscape Research", "Research competitor pricing, messaging & positioning", "Competitor Research Agent")
        t4 = kanban.create_task("Draft Script Variations", "Draft Pain, Data, and Transformation scripts", "Script Agent")
        t5 = kanban.create_task("Review Scripts", "Grade scripts and refine hook/CTA flow", "Creative Director Agent")
        
        bot.send_message(message.chat.id, f"Initialized 5 tasks on Kanban. Running Ads Manager...")
        
        try:
            # Ads Manager
            ads = AdsManagerAgent(t1).run(niche)
            if not ads:
                bot.send_message(message.chat.id, "❌ Ads Manager failed.")
                return
                
            # Marketing Intelligence
            bot.send_message(message.chat.id, "Running Marketing Intelligence Agent copy analysis...")
            insights = MarketingIntelligenceAgent(t2).run(ads)
            
            # Competitor Research
            bot.send_message(message.chat.id, "Running Competitor Research Agent positioning comparisons...")
            CompetitorResearchAgent(t3).run(niche)
            
            # Script Writer
            bot.send_message(message.chat.id, "Writing A/B/C script variations...")
            scripts = ScriptAgent(t4).run(niche, insights)
            
            # Creative Director Review
            bot.send_message(message.chat.id, "Creative Director Agent reviewing and scoring scripts...")
            reviewed = CreativeDirectorAgent(t5).run(scripts)
            
            # Display results
            response = "📝 *Approved Script Variations:*\n\n"
            for s in reviewed:
                response += f"*ID {s['id']}: {s['script_type']}* (Score: {s['evaluation_score']}/10)\n"
                response += f"Title: {s['title']}\n"
                response += f"Hook: \"{s['hook']}\"\n\n"
                
            response += "To render a video ad, run `/render [id]` (e.g. `/render 1`)."
            bot.send_message(message.chat.id, response, parse_mode='Markdown')
            
        except Exception as e:
            bot.send_message(message.chat.id, f"❌ Pipeline execution encountered an error: {e}")

    @bot.message_handler(commands=['history'])
    def show_history(message):
        try:
            scripts = memory.get_all_generated_scripts()
            if not scripts:
                bot.reply_to(message, "No scripts found in database history.")
                return
                
            response = "📝 *Generated Script History:*\n\n"
            for s in scripts[:10]: # show top 10
                approved_status = "✅ Approved" if s['approved'] == 1 else "❌ Pending/Rejected"
                response += f"*ID {s['id']}*: {s['script_type']} - \"{s['title']}\"\n"
                response += f"Score: {s['score']}/10 | {approved_status}\n\n"
                
            bot.reply_to(message, response, parse_mode='Markdown')
        except Exception as e:
            bot.reply_to(message, f"Error: {e}")

    @bot.message_handler(commands=['render'])
    def run_render(message):
        args = message.text.split()[1:]
        if not args:
            bot.reply_to(message, "Usage: `/render [Script ID]` (e.g., `/render 1`).")
            return
            
        try:
            script_id = int(args[0])
        except ValueError:
            bot.reply_to(message, "Invalid Script ID. Must be an integer.")
            return
            
        # Fetch script details from SQLite database
        conn = memory.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM generated_scripts WHERE id = ?", (script_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            bot.reply_to(message, f"Script ID {script_id} not found in database history.")
            return
            
        script_data = json.loads(row['script_json'])
        niche = row['niche']
        
        bot.reply_to(message, f"🎬 Rendering video ad for Script ID {script_id}: \"{row['title']}\"...")
        
        # Create Kanban task
        task_id = kanban.create_task(
            f"Render Video: Script #{script_id}",
            f"Compile scenes and export MP4 ad video for script #{script_id}.",
            "Video Production Agent"
        )
        
        video_path = VideoProductionAgent(task_id).run(script_id, script_data, niche)
        
        if video_path and os.path.exists(video_path):
            bot.send_message(message.chat.id, "🎬 *Video ad rendered successfully! Sending MP4 file...*")
            with open(video_path, 'rb') as video_file:
                bot.send_video(message.chat.id, video_file)
        else:
            bot.send_message(message.chat.id, "❌ Video Agent failed to render the video ad.")

    @bot.message_handler(commands=['export'])
    def export_script(message):
        args = message.text.split()[1:]
        if not args:
            bot.reply_to(message, "Usage: `/export [Script ID]`.")
            return
            
        try:
            script_id = int(args[0])
        except ValueError:
            bot.reply_to(message, "Invalid ID.")
            return
            
        conn = memory.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM generated_scripts WHERE id = ?", (script_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            bot.reply_to(message, f"Script ID {script_id} not found.")
            return
            
        script = json.loads(row['script_json'])
        
        # Format as Markdown
        md = f"# Ad Script: {script.get('title')}\n"
        md += f"**Type**: {row['script_type']} ad\n"
        md += f"**Hook**: \"{script.get('hook')}\"\n"
        md += f"**Thumbnail Prompt**: {script.get('thumbnail_prompt')}\n"
        md += f"**Est. CTR**: {script.get('estimated_ctr')} | **Emotional Score**: {script.get('emotional_score')}/100\n\n"
        md += "## Storyboard Scenes\n"
        
        for sc in script.get("scenes", []):
            md += f"### Scene {sc['scene_num']} ({sc['duration']}s) - {sc.get('segment', 'body')}\n"
            md += f"- **Visual**: {sc['visual']}\n"
            md += f"- **Voiceover**: \"{sc['voiceover']}\"\n\n"
            
        # Send as document file
        export_path = config.DATA_DIR / f"script_export_{script_id}.md"
        with open(export_path, "w") as f:
            f.write(md)
            
        with open(export_path, "rb") as f:
            bot.send_document(message.chat.id, f, caption=f"Exported script variation #{script_id}")
            
        if export_path.exists():
            os.unlink(export_path)

    @bot.message_handler(commands=['reset'])
    def reset_board(message):
        kanban.reset_board()
        bot.reply_to(message, "🔄 Kanban task board has been reset.")

def start_bot():
    bot = get_bot()
    if not bot:
        logger.error("Could not start Telegram bot listener.")
        return
    setup_bot_handlers(bot)
    logger.info("Telegram Bot listener started. Awaiting commands...")
    bot.infinity_polling()
