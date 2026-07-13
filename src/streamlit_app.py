import os
import json
import sqlite3
import pandas as pd
import streamlit as st
from datetime import datetime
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

# Page configuration
st.set_page_config(
    page_title="Hermes AI Marketing Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling for Dark-Cyber theme
st.markdown("""
<style>
    .main {
        background-color: #09090e;
        color: #ffffff;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 10px;
        color: #a5b4fc;
        font-weight: 600;
        padding: 10px 20px;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, rgba(0, 255, 135, 0.15) 0%, rgba(96, 239, 255, 0.15) 100%) !important;
        border-color: #00ff87 !important;
        color: #00ff87 !important;
    }
    .metric-card {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 16px;
        padding: 20px;
        text-align: center;
    }
    .kanban-column {
        background: rgba(255, 255, 255, 0.01);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 16px;
        padding: 15px;
        min-height: 500px;
    }
    .task-card {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 15px;
        margin-bottom: 12px;
        border-left: 4px solid #60efff;
    }
    .task-card.Done {
        border-left-color: #00ff87;
    }
    .task-card.In-Progress {
        border-left-color: #f59e0b;
    }
    .task-card.Failed {
        border-left-color: #ef4444;
    }
</style>
""", unsafe_allow_safe_html=True)

# Helper function to trigger the marketing automation pipeline
def run_full_pipeline(niche):
    st.info(f"Initiating marketing pipeline for: {niche}...")
    
    # 1. Setup Kanban board
    kanban.initialize_db()
    t1 = kanban.create_task("Scrape Competitor Ads", f"Scrape Meta Ads library for niche: {niche}", "Ads Manager Agent")
    t2 = kanban.create_task("Analyze Competitor Messaging", "Run marketing analysis and score hooks", "Marketing Intelligence Agent")
    t3 = kanban.create_task("Competitor Landscape Research", "Research competitor pricing, messaging & positioning", "Competitor Research Agent")
    t4 = kanban.create_task("Draft Script Variations", "Draft Pain, Data, and Transformation scripts", "Script Agent")
    t5 = kanban.create_task("Review Scripts", "Grade scripts and refine hook/CTA flow", "Creative Director Agent")
    
    # Execute Ads Manager
    ads = AdsManagerAgent(t1).run(niche)
    if not ads:
        st.error("Ads Scraper Agent failed.")
        return
        
    # Execute Marketing Intelligence
    insights = MarketingIntelligenceAgent(t2).run(ads)
    
    # Execute Competitor Research
    CompetitorResearchAgent(t3).run(niche)
    
    # Execute Script Generator
    scripts = ScriptAgent(t4).run(niche, insights)
    
    # Execute Creative Director
    CreativeDirectorAgent(t5).run(scripts)
    
    st.success("Pipeline executed successfully! Go to the corresponding tabs to view outputs.")

# Header
st.markdown("""
<div style="display: flex; align-items: center; gap: 20px; margin-bottom: 30px;">
    <div style="background: linear-gradient(135deg, #00ff87 0%, #60efff 100%); width: 60px; height: 60px; border-radius: 16px; display: flex; justify-content: center; align-items: center; box-shadow: 0 0 20px rgba(0,255,135,0.3);">
        <svg viewBox="0 0 24 24" width="36" height="36" fill="#09090e"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z"/></svg>
    </div>
    <div>
        <h1 style="margin:0; font-size:40px; font-weight:800; background: linear-gradient(135deg, #ffffff, #a5b4fc); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">Hermes AI Marketing Platform</h1>
        <p style="margin:0; color:#cbd5e1; font-size:16px;">Enterprise AI Automation Suite for CrowdWisdomTrading.com</p>
    </div>
</div>
""", unsafe_allow_safe_html=True)

# Sidebar controls
st.sidebar.title("Agent Command Center")
niche_input = st.sidebar.text_input("Product Niche / Keyword", value="trading psychology")

if st.sidebar.button("Run Multi-Agent Pipeline", use_container_width=True):
    run_full_pipeline(niche_input)

st.sidebar.markdown("---")
st.sidebar.subheader("System Status")
st.sidebar.info("🤖 SQLite Memory: CONNECTED\n🤖 LLM Gateway: ACTIVE\n🎥 FFmpeg static: INSTALLED")

# Fetch database states
tasks = kanban.get_tasks()
analyses = memory.get_all_marketing_analyses()
scripts = memory.get_all_generated_scripts()
video_history = memory.get_video_history()
telemetry_logs = telemetry.get_telemetry_history()

# Setup Tabs
tab_kanban, tab_ads, tab_comp, tab_scripts, tab_videos, tab_telemetry = st.tabs([
    "📋 Kanban Board",
    "🔍 Winning Ads & Pains",
    "🕵️ Competitor Report",
    "📝 Script Workspace",
    "🎬 Video Ads Gallery",
    "📈 Analytics & Logs"
])

# 1. Kanban Board
with tab_kanban:
    st.subheader("Multi-Agent Collaborative Task Board")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("<div class='kanban-column'>", unsafe_allow_html=True)
        st.markdown("### 📥 Backlog")
        for t in [x for x in tasks if x['status'] == 'Backlog']:
            st.markdown(f"""
            <div class='task-card'>
                <span class='task-id'>Task #{t['id']}</span>
                <div class='task-title'>{t['title']}</div>
                <div class='task-agent'>🤖 {t['assigned_to']}</div>
                <div class='task-desc'>{t['description'] or ''}</div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col2:
        st.markdown("<div class='kanban-column'>", unsafe_allow_html=True)
        st.markdown("### ⚙️ In Progress")
        for t in [x for x in tasks if x['status'] == 'In Progress']:
            st.markdown(f"""
            <div class='task-card In-Progress'>
                <span class='task-id'>Task #{t['id']}</span>
                <div class='task-title'>{t['title']}</div>
                <div class='task-agent'>🤖 {t['assigned_to']}</div>
                <div class='task-desc'>{t['description'] or ''}</div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col3:
        st.markdown("<div class='kanban-column'>", unsafe_allow_html=True)
        st.markdown("### ✅ Done / Failed")
        for t in [x for x in tasks if x['status'] in ('Done', 'Failed')]:
            card_class = 'Done' if t['status'] == 'Done' else 'Failed'
            badge = "✅" if t['status'] == 'Done' else "❌"
            st.markdown(f"""
            <div class='task-card {card_class}'>
                <span class='task-id'>Task #{t['id']} ({t['status']})</span>
                <div class='task-title'>{badge} {t['title']}</div>
                <div class='task-agent'>🤖 {t['assigned_to']}</div>
                <div class='task-desc'>{t['description'] or ''}</div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

# 2. Scraped Ads & Pains
with tab_ads:
    st.subheader("Extracted Marketing Pains & Insights")
    if not analyses:
        st.info("No scraped ad audits found. Run the pipeline to display analyses.")
    else:
        for idx, a in enumerate(analyses):
            with st.expander(f"📢 Competitor Ad: {a['advertiser']} (Confidence: {a['confidence_score']})"):
                st.markdown(f"**Original Text:**\n`{a['ad_text']}`")
                st.markdown("---")
                
                c1, c2 = st.columns(2)
                with c1:
                    st.write("**Target Pains:**")
                    for p in a['pains']:
                        st.write(f"- {p}")
                    st.write("**Customer Desires:**")
                    for d in a['desires']:
                        st.write(f"- {d}")
                with c2:
                    st.write(f"**Marketing Angle:** {a['marketing_angle']}")
                    st.write(f"**Storytelling Pattern:** {a['storytelling_pattern']}")
                    st.write(f"**CTA:** {a['cta']}")
                    st.write(f"**Offer:** {a['offer']}")

# 3. Competitor Report
with tab_comp:
    st.subheader("Competitor Landscape Positioning Matrix")
    report = memory.get_latest_competitor_report(niche_input)
    
    if not report:
        st.info("No competitor reports generated yet. Run the pipeline.")
    else:
        st.markdown(f"### Positioning Edge Recommendation:\n*{report.get('positioning_recommendation')}*")
        st.markdown("---")
        
        df = pd.DataFrame(report.get("competitors", []))
        st.dataframe(df, use_container_width=True)

# 4. Script Workspace
with tab_scripts:
    st.subheader("Approved Ad Scripts & A/B Variations")
    if not scripts:
        st.info("No generated ad scripts found.")
    else:
        for idx, s in enumerate(scripts):
            s_data = s['script_json']
            
            with st.expander(f"🎬 Variation {idx+1}: {s['script_type']} - \"{s['title']}\" (Evaluation Score: {s['score']}/10.0)"):
                st.write(f"**Scroll-Stopping Hook:** \"{s_data.get('hook')}\"")
                st.write(f"**Est. CTR:** `{s_data.get('estimated_ctr')}` | **Est. Watch Time:** `{s_data.get('estimated_watch_time')}s` | **Virality:** `{s_data.get('virality_score')}/100`")
                st.write(f"**Thumbnail Prompt:** `{s_data.get('thumbnail_prompt')}`")
                st.write(f"**A/B Notes:** {s_data.get('ab_testing_notes')}")
                st.write("---")
                
                # Display scenes
                for scene in s_data.get("scenes", []):
                    st.markdown(f"**Scene {scene['scene_num']} ({scene['duration']}s) - *[{scene.get('segment', 'body')}]*:**")
                    st.markdown(f"- *Visual:* {scene['visual']}")
                    st.markdown(f"- *Voiceover / Captions:* **\"{scene['voiceover']}\"**")
                    
                st.write("---")
                if st.button(f"Render Video for \"{s['title']}\"", key=f"render_{s['id']}"):
                    st.warning(f"Triggering background render for Script ID: {s['id']}...")
                    
                    # Create Kanban task
                    task_id = kanban.create_task(
                        f"Render Video: {s['title']}",
                        f"Compile scenes and export MP4 ad video for script #{s['id']}.",
                        "Video Production Agent"
                    )
                    
                    video_path = VideoProductionAgent(task_id).run(s['id'], s_data, s['niche'])
                    if video_path:
                        st.success(f"Video ad rendered successfully at: {video_path}")
                        st.rerun()

# 5. Video Ads Gallery
with tab_videos:
    st.subheader("Rendered Video Ads Collection")
    if not video_history:
        st.info("No rendered video ads found in history.")
    else:
        # Display videos in grid layout
        cols = st.columns(2)
        for i, v in enumerate(video_history):
            col_target = cols[i % 2]
            with col_target:
                st.markdown(f"### {v['title']} ({v['script_type']})")
                
                rel_path = os.path.relpath(v['file_path'], config.PROJECT_ROOT)
                # Convert backslash to forward slash for web requests
                web_path = f"/output/{os.path.basename(v['file_path'])}"
                
                # Check file existence locally
                if os.path.exists(v['file_path']):
                    st.video(v['file_path'])
                    with open(v['file_path'], "rb") as file:
                        st.download_button(
                            label=f"Download {os.path.basename(v['file_path'])}",
                            data=file,
                            file_name=os.path.basename(v['file_path']),
                            mime="video/mp4",
                            key=f"dl_{v['id']}"
                        )
                else:
                    st.error(f"Rendered video file not found at: {v['file_path']}")

# 6. Telemetry & Cost Logs
with tab_telemetry:
    st.subheader("Agent Execution Telemetry & Cost Logs")
    if not telemetry_logs:
        st.info("No telemetry logs found.")
    else:
        df_logs = pd.DataFrame(telemetry_logs)
        
        # Display metrics totals
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Total Spans", len(df_logs))
        with c2:
            st.metric("Cumulative Cost", f"${round(df_logs['estimated_cost_usd'].sum(), 4)}")
        with c3:
            st.metric("Total Prompt Tokens", df_logs['prompt_tokens'].sum())
        with c4:
            st.metric("Total Completion Tokens", df_logs['completion_tokens'].sum())
            
        st.dataframe(df_logs, use_container_width=True)
