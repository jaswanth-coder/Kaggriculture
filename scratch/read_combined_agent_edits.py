import json
from pathlib import Path

def extract_combined_agent_edits():
    transcript_path = Path("/home/jaswanth/.gemini/antigravity-cli/brain/9c40c0d1-840b-4c10-896f-a37ec8a261b0/.system_generated/logs/transcript_full.jsonl")
    
    with open(transcript_path, "r", encoding="utf-8") as f:
        for line_idx, line in enumerate(f):
            if "combined_agent.py" not in line:
                continue
            
            try:
                step = json.loads(line)
            except Exception:
                continue
                
            step_idx = step.get("step_index")
            step_type = step.get("type")
            
            # Print if it's a tool call in PLANNER_RESPONSE
            if step_type == "PLANNER_RESPONSE":
                tool_calls = step.get("tool_calls", [])
                for tc in tool_calls:
                    name = tc.get("name")
                    args = tc.get("args", {})
                    # If combined_agent.py is in the arguments
                    args_str = str(args)
                    if "combined_agent.py" in args_str:
                        print(f"\n=================== STEP {step_idx} (PLANNER_RESPONSE) ===================")
                        print(f"Tool: {name}")
                        for k, v in args.items():
                            if k == "CodeContent":
                                print(f"  CodeContent length: {len(v)}")
                                print(f"  Start of Code:\n{v[:400]}")
                            elif k == "ReplacementContent":
                                print(f"  ReplacementContent length: {len(v)}")
                                print(f"  Replacement:\n{v[:400]}")
                            else:
                                print(f"  {k}: {v}")

if __name__ == "__main__":
    extract_combined_agent_edits()
