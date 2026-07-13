import os
import subprocess
import logging
from pathlib import Path
from src import config
from src import kanban

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("VideoAgent")

def render_ad_video(script_index=0, output_name=None, task_id=None):
    """
    Triggers the Node.js puppeteer renderer to compile and generate the ad video.
    """
    if task_id:
        kanban.update_task_status(task_id, "In Progress")
        kanban.add_task_comment(task_id, f"Running Puppeteer video rendering for script index {script_index}...")

    if not output_name:
        output_name = f"crowd_wisdom_ad_{script_index}.mp4"

    render_script = Path(__file__).resolve().parent / "render_video.js"
    
    # Run the node render command
    cmd = ["node", str(render_script), str(script_index), output_name]
    logger.info(f"Executing video rendering command: {' '.join(cmd)}")
    
    try:
        # Check node installation
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        logger.info(result.stdout)
        
        final_video_path = config.OUTPUT_DIR / output_name
        
        if final_video_path.exists():
            logger.info(f"Video successfully rendered at: {final_video_path}")
            if task_id:
                kanban.add_task_comment(task_id, f"Video compiled successfully at {final_video_path}.")
                kanban.update_task_status(task_id, "Done")
            return str(final_video_path)
        else:
            raise FileNotFoundError(f"Video file not found at expected path: {final_video_path}")
            
    except subprocess.CalledProcessError as e:
        logger.error(f"Puppeteer rendering subprocess failed: {e.stderr}")
        if task_id:
            kanban.add_task_comment(task_id, f"Rendering failed: {e.stderr}")
            kanban.update_task_status(task_id, "Failed")
        return None
    except Exception as e:
        logger.error(f"Video Agent pipeline encountered an error: {e}")
        if task_id:
            kanban.add_task_comment(task_id, f"Error: {str(e)}")
            kanban.update_task_status(task_id, "Failed")
        return None

if __name__ == "__main__":
    render_ad_video(0)
