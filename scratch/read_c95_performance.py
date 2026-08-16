import json
from pathlib import Path

def print_c95_info():
    notebook_path = Path("/home/jaswanth/Kaggriculture/kaggriculture-findings-from-zero-to-top-meta.ipynb")
    with open(notebook_path, "r", encoding="utf-8") as f:
        nb = json.load(f)
        
    for idx, cell in enumerate(nb.get("cells", [])):
        source = "".join(cell.get("source", []))
        if "C95" in source or "c95" in source or "C94" in source or "c94" in source:
            cell_type = cell.get("cell_type")
            if cell_type == "markdown":
                print(f"\n--- Cell {idx} (Markdown) ---")
                print(source)
            elif cell_type == "code":
                # Print code lines that contain comments about performance
                print(f"\n--- Cell {idx} (Code) ---")
                for line in source.split("\n"):
                    if "#" in line and ("vs" in line or "win" in line or "score" in line or "margin" in line or "C9" in line or "c9" in line):
                        print(line)

if __name__ == "__main__":
    print_c95_info()
