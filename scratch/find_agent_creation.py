import os
import json
from pathlib import Path

def find_creation():
    brain_dir = Path("/home/jaswanth/.gemini/antigravity-cli/brain")
    matches = []
    
    # Traverse all directories in brain
    for subdir in brain_dir.iterdir():
        if not subdir.is_dir():
            continue
        transcript_path = subdir / ".system_generated" / "logs" / "transcript.jsonl"
        if not transcript_path.exists():
            continue
            
        with open(transcript_path, "r", encoding="utf-8") as f:
            for line_idx, line in enumerate(f):
                try:
                    step = json.loads(line)
                except Exception:
                    continue
                
                # Check if it's a write_to_file or replace_file_content call to combined_agent.py
                tool_calls = step.get("tool_calls", [])
                if not tool_calls:
                    # Sometimes step has a list of tool_calls in another format or it's inside the text content
                    pass
                
                text_content = str(step)
                if "combined_agent.py" in text_content and ("write_to_file" in text_content or "replace_file_content" in text_content):
                    matches.append({
                        "conv_id": subdir.name,
                        "line": line_idx + 1,
                        "step_index": step.get("step_index"),
                        "created_at": step.get("created_at"),
                        "type": step.get("type"),
                        "source": step.get("source")
                    })
                    
    # Sort matches by creation time
    matches.sort(key=lambda m: m.get("created_at") or "")
    for m in matches:
        print(f"Conv ID: {m['conv_id']}, Step: {m['step_index']}, Line: {m['line']}, Created At: {m['created_at']}, Source: {m['source']}")

if __name__ == "__main__":
    find_creation()
