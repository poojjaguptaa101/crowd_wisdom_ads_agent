import os
import time
import json
import logging
from datetime import datetime
from src import config

# Set up standard logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
std_logger = logging.getLogger("HermesTelemetry")

TELEMETRY_FILE = config.DATA_DIR / "telemetry.jsonl"

class AgentSpan:
    def __init__(self, agent_name, task_desc):
        self.agent_name = agent_name
        self.task_desc = task_desc
        self.start_time = time.time()
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.retries = 0
        self.errors = []
        self.status = "In Progress"

    def log_token_usage(self, prompt, completion):
        self.prompt_tokens += prompt
        self.completion_tokens += completion

    def log_retry(self, attempt, error):
        self.retries += 1
        self.errors.append(f"Attempt {attempt}: {str(error)}")

    def complete(self, status="Success"):
        self.status = status
        duration = time.time() - self.start_time
        
        # Calculate cost estimates (e.g., GPT-4o-mini rates: $0.15/1M input, $0.60/1M output)
        input_cost = (self.prompt_tokens / 1_000_000) * 0.15
        output_cost = (self.completion_tokens / 1_000_000) * 0.60
        total_cost = input_cost + output_cost
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "agent_name": self.agent_name,
            "task": self.task_desc,
            "duration_secs": round(duration, 3),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "estimated_cost_usd": round(total_cost, 6),
            "retries": self.retries,
            "errors": self.errors,
            "status": self.status
        }
        
        # Append to JSONL file
        try:
            with open(TELEMETRY_FILE, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
        except Exception as e:
            std_logger.error(f"Failed to write telemetry data: {e}")
            
        std_logger.info(f"Agent {self.agent_name} finished task '{self.task_desc}' in {log_entry['duration_secs']}s. Status: {status}. Cost: ${log_entry['estimated_cost_usd']}")
        return log_entry

def get_telemetry_history():
    """
    Reads the telemetry logs and returns them as a list of dictionaries.
    """
    if not TELEMETRY_FILE.exists():
        return []
    history = []
    try:
        with open(TELEMETRY_FILE, "r") as f:
            for line in f:
                if line.strip():
                    history.append(json.loads(line))
    except Exception as e:
        std_logger.error(f"Error reading telemetry file: {e}")
    return history
