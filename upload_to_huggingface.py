import os
import re
import sys
from huggingface_hub import HfApi, create_repo, get_token

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
MODEL_DIR = os.path.join(ROOT_DIR, "indian_pii_muril_model")
SPACE_DIR = os.path.join(ROOT_DIR, "hf_space")


def _load_token_from_env_files() -> str | None:
    for env_path in (os.path.join(os.path.expanduser("~"), ".env"), os.path.join(ROOT_DIR, ".env")):
        if os.path.exists(env_path):
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("HF_TOKEN="):
                        return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def _sync_default_hf_repo(model_repo_id: str):
    targets = [
        (os.path.join(SPACE_DIR, "app.py"), r'DEFAULT_HF_MODEL\s*=\s*"[^"]+"', f'DEFAULT_HF_MODEL = "{model_repo_id}"'),
        (os.path.join(ROOT_DIR, "sovereign_pii", "shield.py"), r'DEFAULT_HF_REPO\s*=\s*"[^"]+"', f'DEFAULT_HF_REPO = "{model_repo_id}"'),
        (os.path.join(ROOT_DIR, "sovereign_shield.py"), r'DEFAULT_HF_REPO\s*=\s*"[^"]+"', f'DEFAULT_HF_REPO = "{model_repo_id}"'),
        (os.path.join(SPACE_DIR, "sovereign_shield.py"), r'DEFAULT_HF_REPO\s*=\s*"[^"]+"', f'DEFAULT_HF_REPO = "{model_repo_id}"'),
    ]
    for path, pat, repl in targets:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            updated = re.sub(pat, repl, content)
            if updated != content:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(updated)


def deploy_all(username: str = None, hf_token: str = None):
    if not hf_token:
        hf_token = os.environ.get("HF_TOKEN") or _load_token_from_env_files() or get_token()

    if not hf_token:
        print("\n[ERROR] Hugging Face Access Token is required.")
        print("1. Get a Write token at: https://huggingface.co/settings/tokens")
        print("2. Run `hf auth login` (or set HF_TOKEN in ~/.env), then re-run this script.")
        return

    api = HfApi(token=hf_token)
    if not username:
        username = api.whoami()["name"]

    model_repo_id = f"{username}/sovereign-pii-indic-v1"
    space_repo_id = f"{username}/sovereign-pii-indic-demo"

    # Step 1: Upload final fine-tuned model weights (skip training checkpoints)
    print("=" * 65)
    print("STEP 1: Uploading Model Weights to Hugging Face Model Hub")
    print(f"Repository: https://huggingface.co/{model_repo_id}")
    print("=" * 65)

    try:
        create_repo(repo_id=model_repo_id, repo_type="model", token=hf_token, exist_ok=True)
    except Exception as e:
        print(f"Note creating model repo: {e}")

    model_readme_path = os.path.join(MODEL_DIR, "README.md")
    src_card = os.path.join(ROOT_DIR, "MODEL_CARD.md")
    if os.path.exists(src_card):
        with open(src_card, "r", encoding="utf-8") as f:
            card_content = f.read()
        with open(model_readme_path, "w", encoding="utf-8") as f:
            f.write(card_content)

    print(f"Uploading final weights from {MODEL_DIR} (excluding checkpoint-* and training_args.bin)...")
    api.upload_folder(
        folder_path=MODEL_DIR,
        repo_id=model_repo_id,
        repo_type="model",
        ignore_patterns=["checkpoint-*", "training_args.bin", "__pycache__/*"],
        commit_message="Upload SovereignPII-v2 hardened MuRIL model weights"
    )
    print("Model weights uploaded cleanly!")

    # Step 2: Sync target HF Hub repo ID across package & Space and deploy Space
    print("\n" + "=" * 65)
    print("STEP 2: Deploying Gradio v6 Web Playground to Hugging Face Spaces")
    print(f"Space URL: https://huggingface.co/spaces/{space_repo_id}")
    print("=" * 65)

    _sync_default_hf_repo(model_repo_id)

    try:
        create_repo(repo_id=space_repo_id, repo_type="space", space_sdk="gradio", token=hf_token, exist_ok=True)
    except Exception as e:
        print(f"Note creating space repo: {e}")

    api.upload_folder(
        folder_path=SPACE_DIR,
        repo_id=space_repo_id,
        repo_type="space",
        ignore_patterns=["__pycache__/*", "*.pyc"],
        commit_message="Deploy SovereignPII-v2 Gradio 6 Space"
    )

    print("\n" + "=" * 65)
    print("DEPLOYMENT COMPLETE!")
    print(f"1. Model Hub:  https://huggingface.co/{model_repo_id}")
    print(f"2. Live Space: https://huggingface.co/spaces/{space_repo_id}")
    print("=" * 65)


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        deploy_all(sys.argv[1], sys.argv[2])
    elif len(sys.argv) == 2:
        deploy_all(sys.argv[1])
    else:
        deploy_all()
