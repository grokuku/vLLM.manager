import os
import shutil
from pathlib import Path
from datetime import datetime
import asyncio

from huggingface_hub import snapshot_download, HfApi, HfFolder
from huggingface_hub.utils import HfHubHTTPError

from schemas import LocalModelInfo

# The cache directory is mounted into the container at this path.
HF_CACHE_DIR = Path("/root/.cache/huggingface")
# FIX: We should look for models in the cache root, not in the 'hub' subdirectory.
MODELS_DIR = HF_CACHE_DIR

def get_model_path(model_id: str) -> Path:
    """Converts a model ID to its corresponding cache directory path."""
    # Example: "meta-llama/Llama-3-8B-Instruct" -> "models--meta-llama--Llama-3-8B-Instruct"
    return MODELS_DIR / f"models--{model_id.replace('/', '--')}"

def get_model_id_from_path(path: Path) -> str:
    """Converts a cache directory path back to its model ID."""
    # Example: "models--meta-llama--Llama-3-8B-Instruct" -> "meta-llama/Llama-3-8B-Instruct"
    return path.name.replace("models--", "").replace("--", "/")

def get_directory_size(directory: Path) -> int:
    """Calculates the total size of a directory in bytes."""
    total_size = 0
    for dirpath, _, filenames in os.walk(directory):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            # Skip if it is symbolic link
            if not os.path.islink(fp):
                total_size += os.path.getsize(fp)
    return total_size

def list_local_models() -> list[LocalModelInfo]:
    """
    Scans the Hugging Face cache directory to find locally downloaded models.
    """
    if not MODELS_DIR.is_dir():
        print("Models directory not found. Returning empty list.")
        return []

    local_models = []
    for model_dir in MODELS_DIR.iterdir():
        # Ensure it's a directory and follows the 'models--' naming convention
        if model_dir.is_dir() and model_dir.name.startswith("models--"):
            # Check for the presence of snapshots, indicating a complete download
            if any(d.is_dir() and d.name == 'snapshots' for d in model_dir.iterdir()):
                try:
                    model_id = get_model_id_from_path(model_dir)
                    dir_size_bytes = get_directory_size(model_dir)
                    last_modified_ts = model_dir.stat().st_mtime

                    local_models.append(LocalModelInfo(
                        id=model_id,
                        size_gb=round(dir_size_bytes / (1024 ** 3), 2),
                        last_modified=datetime.fromtimestamp(last_modified_ts).isoformat()
                    ))
                except Exception as e:
                    print(f"Could not inspect directory {model_dir.name}: {e}")

    return sorted(local_models, key=lambda m: m.id)


async def download_model_from_hub(model_id: str, hf_token: str | None = None) -> None:
    """
    Downloads a model from the Hugging Face Hub.
    This is a long-running task that should be run in the background.
    """
    print(f"Starting download for model: {model_id}...")
    try:
        # The token is automatically picked up from env vars or HfFolder if not provided,
        # but passing it explicitly ensures correctness.
        await asyncio.to_thread(
            snapshot_download,
            repo_id=model_id,
            cache_dir=HF_CACHE_DIR,
            token=hf_token
        )
        print(f"Successfully downloaded model: {model_id}")
    except HfHubHTTPError as e:
        print(f"HTTP Error downloading {model_id}: {e}. Is the model ID correct and public, or is your token valid?")
    except Exception as e:
        print(f"An unexpected error occurred while downloading {model_id}: {e}")


def delete_local_model(model_id: str) -> bool:
    """
    Deletes a model from the local cache.
    """
    model_path = get_model_path(model_id)
    if not model_path.is_dir():
        print(f"Cannot delete {model_id}: directory not found at {model_path}")
        return False
    
    try:
        print(f"Attempting to delete directory: {model_path}")
        shutil.rmtree(model_path)
        print(f"Successfully deleted model: {model_id}")
        return True
    except OSError as e:
        print(f"Error deleting directory {model_path}: {e}")
        return False