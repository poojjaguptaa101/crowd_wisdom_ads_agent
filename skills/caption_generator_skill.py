import logging

logger = logging.getLogger("CaptionGeneratorSkill")

def generate_captions_for_scene(voiceover_text):
    """
    Processes voiceover text to create clean caption segments.
    Ensures lines don't wrap excessively in the 9:16 layout.
    """
    words = voiceover_text.split()
    lines = []
    current_line = []
    
    for word in words:
        current_line.append(word)
        if len(" ".join(current_line)) > 30: # Max 30 chars per line for mobile ad readability
            lines.append(" ".join(current_line[:-1]))
            current_line = [word]
            
    if current_line:
        lines.append(" ".join(current_line))
        
    return "\n".join(lines)
