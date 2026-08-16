import json
import base64
import zlib
from pathlib import Path

def extract_c95():
    notebook_path = Path("/home/jaswanth/Kaggriculture/kaggriculture-findings-from-zero-to-top-meta.ipynb")
    with open(notebook_path, "r", encoding="utf-8") as f:
        nb = json.load(f)
        
    # Cell 54 has the C95 code
    cell = nb["cells"][54]
    source = "".join(cell["source"])
    
    # We want to extract the base64 chunks list and decode them.
    # Let's locate the list _C95_AGENT_B64_PARTS
    # We can execute the python snippet in the cell to write the main.py!
    # Wait, the cell itself writes main.py and submission.tar.gz when executed!
    # Let's check: does the cell have code that decodes and writes it?
    # Yes! Let's write a script to run that cell's code in a safe way.
    # We can extract the _C95_AGENT_B64_PARTS string from the source code.
    # Let's parse the string using regex or simple search.
    import re
    match = re.search(r'_C95_AGENT_B64_PARTS\s*=\s*\[(.*?)\]', source, re.DOTALL)
    if not match:
        print("Could not find _C95_AGENT_B64_PARTS")
        return
        
    parts_text = match.group(1)
    parts = []
    for line in parts_text.split("\n"):
        line = line.strip().strip(",").strip('"').strip("'")
        if line:
            parts.append(line)
            
    payload = zlib.decompress(base64.b64decode("".join(parts)))
    output_path = Path("/home/jaswanth/Kaggriculture/c95_agent.py")
    output_path.write_bytes(payload)
    print(f"Successfully wrote {len(payload)} bytes to {output_path}")

if __name__ == "__main__":
    extract_c95()
