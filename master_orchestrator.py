import argparse
import json
import os
import shlex
import subprocess
from pathlib import Path

from dotenv import load_dotenv

from edge_streamer import extract_and_chunk
from cloud_agent import generate_brief, load_streamed_chunks

load_dotenv()


def _remote_path_for_shell(path: str) -> str:
    """Quote a remote path while allowing a leading ~/ to expand remotely."""
    expanded = path
    if expanded == "~":
        return '"$HOME"'
    if expanded.startswith("~/"):
        return '"$HOME"/' + shlex.quote(expanded[2:])
    return shlex.quote(expanded)


def main():
    local_data_dir = Path(os.getenv("FHIR_DATA_DIR", "./sim_fhir_bundles")).expanduser().resolve()
    output_default = Path(os.getenv("BRIEF_OUTPUT_PATH", "./outputs/treatment_planning_brief.md")).expanduser().resolve()
    parser = argparse.ArgumentParser()
    parser.add_argument("--ssh-host", default=os.getenv("EDGE_SSH_HOST", "local"), help="SSH host override, or 'local' to use this machine")
    parser.add_argument("--gender", default="all")
    parser.add_argument("--min-age", type=int, default=18)
    parser.add_argument("--max-age", type=int, default=90)
    parser.add_argument("--out", default=str(output_default))
    args = parser.parse_args()

    if args.ssh_host == "local":
        print(f"[Master] Reading chunks from local {local_data_dir}...")
        chunks = list(extract_and_chunk(local_data_dir, chunk_size=25))
    else:
        ssh_user = os.getenv("EDGE_SSH_USER")
        if not ssh_user:
            raise RuntimeError("EDGE_SSH_USER is required for remote SSH mode; set it in your .env.")
        # An explicit CLI host retains the existing override workflow; otherwise
        # argparse uses EDGE_SSH_HOST (or local when it is unset).
        ssh_host = args.ssh_host
        remote_project = os.getenv("REMOTE_PROJECT_DIR")
        if not remote_project:
            raise RuntimeError("REMOTE_PROJECT_DIR is required for remote SSH mode; set it in your .env.")
        remote_data = os.getenv("FHIR_DATA_DIR", "./sim_fhir_bundles")
        remote_data_path = remote_data if remote_data.startswith("/") or remote_data.startswith("~") else f"{remote_project.rstrip('/')}/{remote_data}"
        remote_py = (
            f"cd -- {_remote_path_for_shell(remote_project)} && "
            ".venv/bin/python -c "
            + shlex.quote(
                "import json, os, edge_streamer; "
                f"print(json.dumps(list(edge_streamer.extract_and_chunk({remote_data_path!r}))))"
            )
        )
        ssh_target = f"{ssh_user}@{ssh_host}"
        cmd = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]
        key_path = os.getenv("EDGE_SSH_KEY_PATH")
        if key_path:
            cmd.extend(["-i", str(Path(key_path).expanduser().resolve())])
        cmd.extend([ssh_target, remote_py])
        print(f"[Master] Connecting to edge node {ssh_target} via SSH...")
        raw = subprocess.check_output(cmd, text=True)
        chunks = json.loads(raw)

    total_records = load_streamed_chunks(chunks)
    print(f"[Master] Ingested {total_records} de-identified records across {len(chunks)} chunks.")
    print("[Master] Starting Cloud AI Agent (watching [AGENT TRACE] below)...")

    prompt = (
        f"Analyze the hospital cohort for gender='{args.gender}', age between {args.min_age} and {args.max_age}. "
        "Include full descriptive stratification, chi-square/odds-ratio/logistic-regression results on surgical history "
        "and ivermectin exposure, and 3 treatment-pathway clusters to guide hospital treatment planning."
    )
    markdown_report = generate_brief(prompt)

    output_path = Path(args.out).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        f.write(markdown_report)
    print(f"[Master] Saved Markdown brief to {output_path}")


if __name__ == "__main__":
    main()
