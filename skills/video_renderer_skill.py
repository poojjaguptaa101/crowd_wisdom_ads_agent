import os
import subprocess
import logging
from pathlib import Path
from src import config

logger = logging.getLogger("VideoRendererSkill")

def render_ad_video(script_id, script_data, output_name=None):
    """
    Triggers the Node/Puppeteer renderer to compile the ad video.
    Returns the path to the completed MP4.
    """
    if not output_name:
        output_name = f"crowd_wisdom_ad_{script_id}.mp4"
        
    render_script = config.PROJECT_ROOT / "src" / "render_video.js"
    
    # We will pass script index from script_id (or map script_id to index 0, 1, 2)
    # The script index in JSON list is typically (script_id % 3) or similar
    script_index = (script_id - 1) % 3 if isinstance(script_id, int) else 0
    
    cmd = ["node", str(render_script), str(script_index), output_name]
    logger.info(f"Executing Puppeteer render command: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        logger.info(result.stdout)
        
        final_video_path = config.OUTPUT_DIR / output_name
        if final_video_path.exists():
            logger.info(f"Ad video rendered successfully at: {final_video_path}")
            return str(final_video_path)
        else:
            raise FileNotFoundError(f"Video file not found at expected path: {final_video_path}")
            
    except subprocess.CalledProcessError as e:
        logger.error(f"Puppeteer rendering subprocess failed: {e.stderr or e.stdout}")
        return None
    except Exception as e:
        logger.error(f"Video renderer skill failed: {e}")
        return None
