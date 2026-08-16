import json
from pathlib import Path

def extract_steps():
    transcript_path = Path("/home/jaswanth/.gemini/antigravity-cli/brain/9c40c0d1-840b-4c10-896f-a37ec8a261b0/.system_generated/logs/transcript_full.jsonl")
    target_steps = {71, 73, 147, 151, 156, 157, 160, 161, 164}
    
    with open(transcript_path, "r", encoding="utf-8") as f:
        for line_idx, line in enumerate(f):
            try:
                step = json.loads(line)
            except Exception:
                continue
                
            step_idx = step.get("step_index")
            if step_idx not in target_steps:
                continue
                
            print(f"\n--- STEP {step_idx} (Line {line_idx + 1}, Created At: {step.get('created_at')}) ---")
            tool_calls = step.get("tool_calls", [])
            for tc in tool_calls:
                name = tc.get("name")
                args = tc.get("args", {})
                print(f"Tool: {name}")
                if name == "write_to_file":
                    print(f"  TargetFile: {args.get('TargetFile')}")
                    print(f"  CodeContent length: {len(args.get('CodeContent', ''))}")
                elif name == "replace_file_content":
                    print(f"  TargetFile: {args.get('TargetFile')}")
                    print(f"  StartLine: {args.get('StartLine')}, EndLine: {args.get('EndLine')}")
                    print(f"  TargetContent:\n{args.get('TargetContent')}")
                    print(f"  ReplacementContent:\n{args.get('ReplacementContent')}")

if __name__ == "__main__":
    extract_steps()
