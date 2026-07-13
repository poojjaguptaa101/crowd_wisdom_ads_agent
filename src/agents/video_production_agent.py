import logging
from src import config
from src import kanban
from src import memory
from src import logger as telemetry
from skills import caption_generator_skill
from skills import voiceover_skill
from skills import video_renderer_skill

logger = logging.getLogger("VideoProductionAgent")

class VideoProductionAgent:
    def __init__(self, task_id=None):
        self.task_id = task_id
        self.agent_name = "Video Production Agent"

    def run(self, script_id, script_data, niche):
        span = telemetry.AgentSpan(self.agent_name, f"Render video ad for script ID: {script_id}")
        logger.info(f"Video Production Agent starting video rendering for script {script_id}...")
        
        if self.task_id:
            kanban.update_task_status(self.task_id, "In Progress")
            kanban.add_task_comment(self.task_id, f"Processing scene overlays, generating voice tracks and rendering ad video...")
            
        try:
            # 1. Format captions and voice tracks for each scene
            for scene in script_data.get("scenes", []):
                scene_num = scene.get("scene_num")
                voiceover_text = scene.get("voiceover", "")
                
                # Format mobile layout captions
                scene["caption_formatted"] = caption_generator_skill.generate_captions_for_scene(voiceover_text)
                
                # Generate local Google text-to-speech audio track
                voiceover_skill.generate_voiceover(f"{script_id}_{scene_num}", voiceover_text)
                
            # 2. Render MP4 ad video via Puppeteer/FFmpeg skill
            output_name = f"crowd_wisdom_ad_{script_id}.mp4"
            video_path = video_renderer_skill.render_ad_video(script_id, script_data, output_name)
            
            if video_path:
                # Save to persistent history database
                memory.save_video_to_history(script_id, niche, video_path)
                
                if self.task_id:
                    kanban.add_task_comment(self.task_id, f"Video compiled successfully. Saved to: {video_path}")
                    kanban.update_task_status(self.task_id, "Done")
                    
                span.complete("Success")
                return video_path
            else:
                raise RuntimeError("Video rendering failed.")
        except Exception as e:
            logger.error(f"Video Production Agent failed: {e}")
            if self.task_id:
                kanban.add_task_comment(self.task_id, f"Failed: {str(e)}")
                kanban.update_task_status(self.task_id, "Failed")
            span.complete("Failed")
            return None
