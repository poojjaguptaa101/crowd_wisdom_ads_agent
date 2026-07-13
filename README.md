<<<<<<< HEAD
# CrowdWisdomTrading Video Ads Agent

An autonomous multi-agent marketing system built on **Hermes Agent Framework** principles. The team collaborates to generate video ads for **CrowdWisdomTrading.com** by scraping active competitor ads, extracting core user pains, writing high-conversion scripts, and rendering premium MP4 video ads.

---

## 🌟 Features

1. **Ads Manager Agent**: Scrapes competitor Facebook/Meta ads using Apify. Uses an LLM to extract customer pain points, winning hooks, and marketing concepts.
2. **Script Agent**: Writes three script variations (Pain-based, Unique Data-based, Value proposition-based) with scroll-stopping hooks and visuals.
3. **Video Agent**: Compiles scripts into dynamic HTML/CSS templates and renders them to MP4 video ads using Puppeteer and static FFmpeg (HyperFrames rendering pipeline).
4. **Lightweight SQLite Kanban**: Board tracking agent progress (`Backlog`, `In Progress`, `Done`, `Failed`).
5. **Interactive Telegram Bot**: Command center enabling remote trigger, inspection of scripts, viewing of the Kanban board, and receiving rendered ads directly in Telegram.

---

## 📂 Project Structure

```
crowd_wisdom_ads_agent/
│
├── data/                    # JSON data files (ads, insights, scripts, etc.)
│   ├── working_ads.json
│   ├── marketing_insights.json
│   └── ad_scripts.json
│
├── src/
│   ├── __init__.py
│   ├── config.py            # Configuration loader
│   ├── ads_manager.py       # Apify scraping & LLM analysis
│   ├── script_agent.py      # Script writing agent
│   ├── video_agent.py       # Video rendering agent (wraps node script)
│   ├── render_video.js      # Puppeteer frame capture and FFmpeg compiler
│   ├── kanban.py            # SQLite-backed Kanban Board
│   └── telegram_bot.py      # Interactive Telegram bot gateway
│
├── templates/               # HTML/CSS templates
│   ├── base.html            # Query parameter dynamic composition
│   └── main.css             # Rich dark-mode cyberpunk stylesheets
│
├── .env.example             # Template for API keys
├── requirements.txt         # Python dependencies
├── package.json             # Node dependencies
└── run.py                   # Main runner script
```

---

## 🚀 Setup Instructions

### 1. Prerequisites
- **Python 3.10+** (Python 3.13 verified)
- **Node.js v20+** (npm/npx verified)

### 2. Environment Variables Setup
Copy `.env.example` to `.env` in the root directory:
```bash
cp .env.example .env
```
Fill in the credentials:
- `APIFY_TOKEN`: Your API token from Apify.
- `OPENROUTER_API_KEY`: Your API key from OpenRouter.
- `TELEGRAM_BOT_TOKEN`: A token from Telegram's `@BotFather`.
- `LLM_MODEL`: Set your preferred OpenRouter model (default: `google/gemini-2.5-pro`).

### 3. Installation
Install the Python and Node.js dependencies:

```bash
# Install Python packages
pip install -r requirements.txt

# Install Node.js packages (Installs Puppeteer with Chromium and FFmpeg static binary)
npm install
```

---

## 🎬 How to Use

### 1. Run End-to-End Dry Run
Run the entire pipeline (scraping -> analysis -> scripts -> rendering index 0) directly from the command line:

```bash
python run.py pipeline
```
This runs the full workflow, writes tasks to SQLite, and outputs the final video file to `output/dry_run_ad.mp4`.

### 2. Start the Interactive Telegram Bot
To trigger agents remotely via chat, start the bot listener:

```bash
python run.py bot
```
Go to your Telegram app, message your bot, and use these commands:
- `/kanban` - View the live state of the SQLite Kanban task board.
- `/scrape [niche]` - Trigger the Ads Manager Agent (scrapes active Meta Ads, extracts pains).
- `/scripts` - Trigger the Script Agent (generates 3 script variations).
- `/render [index]` - Trigger the Video Agent (compiles and renders script 0, 1, or 2). The bot will send the final `.mp4` video directly to you!
- `/reset` - Clear all tasks from the Kanban board.

---

## 🐳 Docker Deployment

The application is fully containerized for production deployment. Docker automatically bundles Python, Node.js, Chromium, and system rendering libraries.

### 1. Build and Run in Containers
To launch both the Streamlit Dashboard and the Telegram Bot concurrently, configure your `.env` and run:

```bash
docker compose up --build -d
```

### 2. View Service Logs
```bash
# Dashboard logs
docker compose logs -f dashboard

# Telegram Bot logs
docker compose logs -f telegram_bot
```

### 3. Ports & Persistence
- **Streamlit Dashboard**: Served at `http://localhost:8501`.
- **Durable Storage**: Databases and rendered videos are persisted inside `./data` and `./output` directories mapped as volumes on the host system.

=======
# crowd_wisdom_ads_agent
>>>>>>> 19fa848c8fd736933a633b88ba0f4585f17a4318
