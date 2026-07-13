import sqlite3
import json
from datetime import datetime
from src.config import DATA_DIR

MEMORY_DB_PATH = DATA_DIR / "memory.db"

def get_connection():
    conn = sqlite3.connect(MEMORY_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_memory_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Scraped Ads Cache
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scraped_ads (
            ad_id TEXT PRIMARY KEY,
            niche TEXT,
            ad_text TEXT,
            advertiser TEXT,
            scraped_at TEXT
        )
    """)
    
    # 2. Marketing Analysis
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS marketing_analysis (
            ad_id TEXT PRIMARY KEY,
            pains TEXT,
            desires TEXT,
            triggers TEXT,
            objections TEXT,
            angle TEXT,
            hook_style TEXT,
            storytelling_pattern TEXT,
            confidence_score REAL,
            analyzed_at TEXT,
            FOREIGN KEY (ad_id) REFERENCES scraped_ads (ad_id)
        )
    """)
    
    # 3. Competitor Reports
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS competitor_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            niche TEXT,
            report_json TEXT,
            created_at TEXT
        )
    """)
    
    # 4. Generated Scripts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS generated_scripts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            niche TEXT,
            script_type TEXT,
            title TEXT,
            hook TEXT,
            script_json TEXT,
            score REAL,
            approved INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)
    
    # 5. Video History
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS video_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            script_id INTEGER,
            niche TEXT,
            file_path TEXT,
            created_at TEXT,
            FOREIGN KEY (script_id) REFERENCES generated_scripts (id)
        )
    """)
    
    conn.commit()
    conn.close()

# Helper CRUD operations
def is_ad_cached(ad_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM scraped_ads WHERE ad_id = ?", (ad_id,))
    row = cursor.fetchone()
    conn.close()
    return row is not None

def cache_scraped_ad(ad_id, niche, ad_text, advertiser):
    initialize_memory_db()
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    cursor.execute("""
        INSERT OR IGNORE INTO scraped_ads (ad_id, niche, ad_text, advertiser, scraped_at)
        VALUES (?, ?, ?, ?, ?)
    """, (ad_id, niche, ad_text, advertiser, now_str))
    conn.commit()
    conn.close()

def save_marketing_analysis(ad_id, analysis_dict):
    initialize_memory_db()
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    cursor.execute("""
        INSERT OR REPLACE INTO marketing_analysis (
            ad_id, pains, desires, triggers, objections, angle, hook_style, storytelling_pattern, confidence_score, analyzed_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        ad_id,
        json.dumps(analysis_dict.get("pain_points", [])),
        json.dumps(analysis_dict.get("desires", [])),
        json.dumps(analysis_dict.get("emotional_triggers", [])),
        json.dumps(analysis_dict.get("objections", [])),
        analysis_dict.get("marketing_angle", ""),
        analysis_dict.get("hook_style", ""),
        analysis_dict.get("storytelling_pattern", ""),
        analysis_dict.get("confidence_score", 1.0),
        now_str
    ))
    conn.commit()
    conn.close()

def save_competitor_report(niche, report_dict):
    initialize_memory_db()
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    cursor.execute("""
        INSERT INTO competitor_reports (niche, report_json, created_at)
        VALUES (?, ?, ?)
    """, (niche, json.dumps(report_dict), now_str))
    conn.commit()
    conn.close()

def save_generated_script(niche, script_type, title, hook, script_dict, score, approved=0):
    initialize_memory_db()
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    cursor.execute("""
        INSERT INTO generated_scripts (niche, script_type, title, hook, script_json, score, approved, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (niche, script_type, title, hook, json.dumps(script_dict), score, approved, now_str))
    conn.commit()
    script_id = cursor.lastrowid
    conn.close()
    return script_id

def save_video_to_history(script_id, niche, file_path):
    initialize_memory_db()
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().isoformat()
    cursor.execute("""
        INSERT INTO video_history (script_id, niche, file_path, created_at)
        VALUES (?, ?, ?, ?)
    """, (script_id, niche, file_path, now_str))
    conn.commit()
    conn.close()

# Recovery / Fetching helpers
def get_all_scraped_ads():
    initialize_memory_db()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM scraped_ads ORDER BY scraped_at DESC")
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

def get_all_marketing_analyses():
    initialize_memory_db()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT m.*, s.ad_text, s.advertiser 
        FROM marketing_analysis m
        JOIN scraped_ads s ON m.ad_id = s.ad_id
        ORDER BY m.analyzed_at DESC
    """)
    rows = []
    for r in cursor.fetchall():
        d = dict(r)
        d['pains'] = json.loads(d['pains'] or '[]')
        d['desires'] = json.loads(d['desires'] or '[]')
        d['triggers'] = json.loads(d['triggers'] or '[]')
        d['objections'] = json.loads(d['objections'] or '[]')
        rows.append(d)
    conn.close()
    return rows

def get_latest_competitor_report(niche):
    initialize_memory_db()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM competitor_reports WHERE niche = ? ORDER BY created_at DESC LIMIT 1", (niche,))
    row = cursor.fetchone()
    conn.close()
    return json.loads(row['report_json']) if row else None

def get_all_generated_scripts():
    initialize_memory_db()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM generated_scripts ORDER BY created_at DESC")
    rows = []
    for r in cursor.fetchall():
        d = dict(r)
        d['script_json'] = json.loads(d['script_json'] or '{}')
        rows.append(d)
    conn.close()
    return rows

def get_video_history():
    initialize_memory_db()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT v.*, s.title, s.script_type 
        FROM video_history v
        JOIN generated_scripts s ON v.script_id = s.id
        ORDER BY v.created_at DESC
    """)
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows
