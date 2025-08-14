import os, json
from typing import List, Dict
from e2b_code_interpreter import Sandbox

# Paths inside sandbox
IN_PATH = "/home/user/work/chunks.jsonl"
OUT_PATH = "/home/user/work/embeddings.jsonl"
SCRIPT_PATH = "/home/user/work/embed_script.py"


def run_embedding_in_sandbox(records: List[Dict]) -> List[Dict]:
    """Start a sandbox, write inputs + script, run, download outputs, then close sandbox.
    Returns list of records with `embedding` field.
    """
    model_name = os.getenv("EMBED_MODEL", "dangvantuan/vietnamese-document-embedding")
    model_max_len = int(os.getenv("MODEL_MAX_LEN", 2048))

    template_id = os.getenv("E2B_TEMPLATE_ID")
    timeout_ms = int(os.getenv("E2B_TIMEOUT_MS", "240000"))  # 4 phút
    with (
        Sandbox(template=template_id, timeout=timeout_ms)
        if template_id
        else Sandbox(timeout=timeout_ms)
    ) as sb:
        try:
            sb.set_timeout(timeout_ms)
        except Exception:
            pass
        # Upload files
        payload = "\n".join(json.dumps(r, ensure_ascii=False) for r in records)
        sb.files.write(
            [
                {"path": IN_PATH, "data": payload},
                {
                    "path": SCRIPT_PATH,
                    "data": open(
                        os.path.join(os.path.dirname(__file__), "embed_script.py"),
                        "r",
                        encoding="utf-8",
                    ).read(),
                },
            ]
        )

        # If not using template, install deps quickly (CPU-only)
        if not template_id:
            sb.commands.run("python -V")
            sb.commands.run(
                "pip install --quiet --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch"
            )
            sb.commands.run(
                "pip install --quiet --no-cache-dir transformers tqdm numpy sentencepiece"
            )

        envs = {}
        if os.getenv("HF_TOKEN"):
            envs["HF_TOKEN"] = os.getenv("HF_TOKEN")
        if os.getenv("OMP_NUM_THREADS"):
            envs["OMP_NUM_THREADS"] = os.getenv("OMP_NUM_THREADS")
        envs["TOKENIZERS_PARALLELISM"] = "false"

        sb.run_code(
            f"!python {SCRIPT_PATH} --model '{model_name}' --inp {IN_PATH} --out {OUT_PATH} --max_len {model_max_len}",
            envs=envs,
        )

        out_str = sb.files.read(OUT_PATH)

    result = [json.loads(line) for line in out_str.splitlines() if line.strip()]
    return result
