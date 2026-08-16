import json
from pathlib import Path

def print_nb(path: Path):
    print(f"\n========================================\nFILE: {path.name}\n========================================")
    with open(path, "r", encoding="utf-8") as f:
        nb = json.load(f)
        
    for idx, cell in enumerate(nb.get("cells", [])):
        cell_type = cell.get("cell_type")
        source = "".join(cell.get("source", []))
        if cell_type == "markdown":
            # Print first 2 lines of markdown
            lines = source.split("\n")
            print(f"Cell {idx} (Markdown): {lines[0] if lines else ''} ...")
        elif cell_type == "code":
            # Print if it contains python code, show a snippet or length
            print(f"Cell {idx} (Code, len={len(source)}):")
            if "def " in source or "import " in source or "class " in source or "agent" in source:
                print(source[:500])
                print("...")

if __name__ == "__main__":
    print_nb(Path("/home/jaswanth/Kaggriculture/kaggriculture-findings-from-zero-to-top-meta.ipynb"))
    print_nb(Path("/home/jaswanth/Kaggriculture/what-actually-wins-on-the-kaggriculture-ladder.ipynb"))
