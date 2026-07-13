import os
import json
import urllib.parse
import threading
import logging
from http.server import SimpleHTTPRequestHandler, HTTPServer
from pathlib import Path
from src import config
from src import kanban
from src import ads_manager
from src import script_agent
from src import video_agent

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("WebServer")

class HermesDashboardHandler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # Override to serve files from correct directories
        parsed_url = urllib.parse.urlparse(path)
        clean_path = parsed_url.path
        
        if clean_path == "/" or clean_path == "/index.html":
            return str(config.TEMPLATES_DIR / "dashboard.html")
        elif clean_path == "/main.css":
            return str(config.TEMPLATES_DIR / "main.css")
        elif clean_path.startswith("/templates/"):
            rel_path = clean_path.replace("/templates/", "", 1)
            return str(config.TEMPLATES_DIR / rel_path)
        elif clean_path.startswith("/output/"):
            rel_path = clean_path.replace("/output/", "", 1)
            return str(config.OUTPUT_DIR / rel_path)
        elif clean_path.startswith("/data/"):
            rel_path = clean_path.replace("/data/", "", 1)
            return str(config.DATA_DIR / rel_path)
            
        return super().translate_path(path)

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        
        # API Routes
        if path == "/api/kanban":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            
            tasks = kanban.get_tasks()
            self.wfile.write(json.dumps(tasks).encode('utf-8'))
            return
            
        elif path == "/api/scripts":
            scripts_file = config.DATA_DIR / "ad_scripts.json"
            if not scripts_file.exists():
                self.send_error(404, "Scripts not generated yet")
                return
                
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            
            with open(scripts_file, "r") as f:
                self.wfile.write(f.read().encode('utf-8'))
            return
            
        # Fallback to serving static files
        super().do_GET()

    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query_params = urllib.parse.parse_qs(parsed_url.query)
        
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        
        if path == "/api/scrape":
            query = query_params.get("query", ["trading signals"])[0]
            
            # Start scraping in a separate thread
            def scrape_worker():
                logger.info(f"Triggering background scrape for: {query}")
                task_id = kanban.create_task(
                    title=f"Scrape Competitor Ads: {query}",
                    description=f"Scrape active competitor ads for '{query}' using Apify and extract pains.",
                    assigned_to="Ads Manager Agent"
                )
                ads_manager.run_ads_manager_pipeline(task_id=task_id)
                
            threading.Thread(target=scrape_worker, daemon=True).start()
            self.wfile.write(json.dumps({"status": "processing", "message": "Scrape task spawned"}).encode('utf-8'))
            
        elif path == "/api/scripts":
            # Start script generation in a separate thread
            def script_worker():
                logger.info("Triggering background script generation")
                task_id = kanban.create_task(
                    title="Generate Script Variations",
                    description="Generate 3 high-converting script variations based on analyzed pain points.",
                    assigned_to="Script Agent"
                )
                script_agent.run_script_agent_pipeline(task_id=task_id)
                
            threading.Thread(target=script_worker, daemon=True).start()
            self.wfile.write(json.dumps({"status": "processing", "message": "Script generation task spawned"}).encode('utf-8'))
            
        elif path == "/api/render":
            idx = int(query_params.get("index", [0])[0])
            
            # Start rendering in a separate thread
            def render_worker():
                logger.info(f"Triggering background rendering for script index: {idx}")
                task_id = kanban.create_task(
                    title=f"Render Video Ad: Script #{idx}",
                    description=f"Compile script #{idx} into HTML timeline and render to MP4 video using Puppeteer/FFmpeg.",
                    assigned_to="Video Agent"
                )
                output_name = f"crowd_wisdom_ad_{idx}.mp4"
                video_agent.render_ad_video(script_index=idx, output_name=output_name, task_id=task_id)
                
            threading.Thread(target=render_worker, daemon=True).start()
            self.wfile.write(json.dumps({"status": "processing", "message": "Video render task spawned"}).encode('utf-8'))
            
        elif path == "/api/reset":
            kanban.reset_board()
            self.wfile.write(json.dumps({"status": "success", "message": "Kanban board reset"}).encode('utf-8'))
            
        else:
            self.wfile.write(json.dumps({"status": "error", "message": "Invalid endpoint"}).encode('utf-8'))

def start_server(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, HermesDashboardHandler)
    logger.info(f"Stunning Dashboard Server running at: http://localhost:{port}/")
    httpd.serve_forever()

if __name__ == "__main__":
    start_server()
