import logging
from pathlib import Path
from src import config

logger = logging.getLogger("VoiceoverSkill")

def generate_voiceover(scene_id, voiceover_text):
    """
    Generates text-to-speech voice file for the scene.
    Falls back to logging details if TTS credentials are not configured.
    """
    logger.info(f"Generating voiceover track for scene {scene_id}: '{voiceover_text}'")
    
    # Check if gTTS or another local TTS is available
    try:
        from gtts import gTTS
        audio_path = config.DATA_DIR / f"voice_{scene_id}.mp3"
        tts = gTTS(text=voiceover_text, lang='en')
        tts.save(str(audio_path))
        logger.info(f"TTS audio track successfully saved to {audio_path}")
        return str(audio_path)
    except ImportError:
        logger.warning("gTTS not installed. Skipping actual audio file generation. Utilizing silent track placeholder.")
        return None
    except Exception as e:
        logger.error(f"Voiceover generation failed: {e}")
        return None
