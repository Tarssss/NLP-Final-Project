"""Offline DAG example. From root: python -m examples.sequential_workflow."""
from pathlib import Path
from uuid import uuid4
from evoagentx.demo import run_demo

def main():
    result = run_demo(Path("runs") / ("example-" + uuid4().hex[:8]))
    print({"status": result["status"], "accepted": result["score"]["completed"]})

if __name__ == "__main__":
    main()
