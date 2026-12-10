import argparse, subprocess, json
from edge_streamer import extract_and_chunk
from cloud_agent import load_streamed_chunks, generate_brief

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ssh-host", default="local", help="e.g. edgeuser@192.168.1.50 or 'local'")
    parser.add_argument("--gender", default="all")
    parser.add_argument("--min-age", type=int, default=18)
    parser.add_argument("--max-age", type=int, default=90)
    parser.add_argument("--out", default="treatment_planning_brief.md")
    args = parser.parse_args()

    if args.ssh_host == "local":
        print("[Master] Reading chunks from local edge_data/...")
        chunks = list(extract_and_chunk("edge_data", chunk_size=25))
    else:
        print(f"[Master] Connecting to edge node {args.ssh_host} via SSH...")
        remote_py = (
            "cd ~/Downloads/clinical-cohort-agent && "
            "python3 -c 'import json, edge_streamer; print(json.dumps(list(edge_streamer.extract_and_chunk(\"edge_data\"))))'"
        )
        cmd = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", args.ssh_host, remote_py]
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

    with open(args.out, "w", encoding="utf-8") as f:
        f.write(markdown_report)
    print(f"[Master] Saved Markdown brief to {args.out}")

if __name__ == "__main__":
    main()
