import json
from pathlib import Path

def extract_logic():
    transcript_path = Path("/home/jaswanth/.gemini/antigravity-cli/brain/9c40c0d1-840b-4c10-896f-a37ec8a261b0/.system_generated/logs/transcript_full.jsonl")
    
    with open(transcript_path, "r", encoding="utf-8") as f:
        for line in f:
            try:
                step = json.loads(line)
            except Exception:
                continue
                
            if step.get("step_index") == 73:
                tool_calls = step.get("tool_calls", [])
                for tc in tool_calls:
                    if tc.get("name") == "write_to_file":
                        content = tc["args"]["CodeContent"]
                        print(content)

if __name__ == "__main__":
    extract_logic()
