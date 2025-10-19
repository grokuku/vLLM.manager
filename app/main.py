#### app/main.py
import subprocess
import os
import sys
from typing import Dict, List, Any

import threading
from collections import deque

from fastapi import FastAPI, HTTPException, status, Body, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

import psutil
try:
    import pynvml
    NVML_AVAILABLE = True
except ImportError:
    NVML_AVAILABLE = False
    print("Warning: pynvml library not found. GPU monitoring will be disabled.")

# AJOUT: Importer les librairies pour la récupération des versions
import torch
import vllm

import httpx
import asyncio

# AJOUT: Importer le nouveau gestionnaire de modèles et les schémas correspondants
import config_manager
import model_manager
from schemas import (
    ServerConfig, ServerStatus, SystemStats, GPUStats,
    LocalModelInfo, ModelDownloadRequest, ModelDeleteRequest,
    ChatRequest, ChatResponse
)

# --- Application Setup ---

app = FastAPI(
    title="vLLM.manager",
    description="A simple web UI and API to manage vLLM server instances.",
    version="0.2.0", # Version bump for new features
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# --- Global State ---

# MODIFICATION: The dictionary key is now the server's stable ID (str), not its port (int).
MANAGED_SERVERS: Dict[str, Dict[str, Any]] = {}
NVML_INITIALIZED = False
# AJOUT: Un ensemble pour suivre les modèles en cours de téléchargement.
DOWNLOADING_MODELS: set[str] = set()


# --- Log Capture Helper ---

def _log_reader(pipe, log_deque: deque):
    try:
        with pipe:
            for line in iter(pipe.readline, b''):
                log_deque.append(line.decode('utf-8').strip())
    except Exception as e:
        print(f"Log reading thread failed: {e}")

# --- Process Management Helpers ---

def _start_server_process(server_config: ServerConfig):
    """
    Starts a vLLM server as a subprocess. Returns True on success, False on failure.
    """
    server_id = server_config.id
    port = server_config.port

    # Check if a process for this ID is already managed and running
    if server_id in MANAGED_SERVERS and MANAGED_SERVERS[server_id]["process"].poll() is None:
        print(f"Server with ID {server_id} is already running.")
        return True
    
    # AJOUT: Port conflict check against other managed servers
    for sid, sinfo in MANAGED_SERVERS.items():
        if sinfo["config"].port == port and sinfo["process"].poll() is None:
            print(f"Error: Port {port} is already in use by server {sid}.")
            # This should be raised as an exception to be caught by the API endpoint
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail=f"Port {port} is already in use.")

    print(f"Attempting to start server '{server_id}' on port {port} for model {server_config.model}...")

    env = os.environ.copy()
    # MODIFICATION: Set CUDA_VISIBLE_DEVICES from the comma-separated string.
    env["CUDA_VISIBLE_DEVICES"] = str(server_config.gpu_ids)
    env["PYTHONUNBUFFERED"] = "1"

    command = [
        sys.executable,
        "-m", "vllm.entrypoints.openai.api_server",
        "--model", server_config.model,
        "--port", str(port),
        "--host", "0.0.0.0",
        "--gpu-memory-utilization", str(server_config.gpu_memory_utilization),
        "--dtype", server_config.dtype
    ]

    # AJOUT: Add tensor parallelism if multiple GPUs are specified.
    gpu_ids_list = [gpu_id.strip() for gpu_id in server_config.gpu_ids.split(',') if gpu_id.strip()]
    if len(gpu_ids_list) > 1:
        tensor_parallel_size = len(gpu_ids_list)
        command.extend(["--tensor-parallel-size", str(tensor_parallel_size)])
        print(f"Applying tensor parallelism with size {tensor_parallel_size} for GPUs {server_config.gpu_ids}")

    # AJOUT: Ajouter conditionnellement le mode tokenizer pour les modèles Mistral.
    if "mistral" in server_config.model.lower():
        command.extend(["--tokenizer-mode", "mistral"])
        print("Detected Mistral model, applying --tokenizer-mode mistral")

    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    log_deque = deque(maxlen=200)

    stdout_thread = threading.Thread(target=_log_reader, args=(process.stdout, log_deque), daemon=True)
    stderr_thread = threading.Thread(target=_log_reader, args=(process.stderr, log_deque), daemon=True)
    stdout_thread.start()
    stderr_thread.start()

    MANAGED_SERVERS[server_id] = {
        "process": process,
        "config": server_config,
        "logs": log_deque,
        "threads": (stdout_thread, stderr_thread)
    }
    print(f"Successfully launched server '{server_id}' on port {port} with PID {process.pid}.")
    return True

def _stop_server_process(server_id: str):
    """
    Stops a managed server process by its ID.
    """
    if server_id not in MANAGED_SERVERS:
        print(f"Warning: No running server found with ID {server_id} to stop.")
        return

    process_info = MANAGED_SERVERS.pop(server_id)
    process = process_info["process"]

    if process.poll() is None:
        port = process_info["config"].port
        print(f"Stopping server on port {port} (PID: {process.pid}, ID: {server_id})...")
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            print(f"Server on port {port} did not terminate gracefully. Forcing kill.")
            process.kill()
    print(f"Server process for ID {server_id} stopped.")


# --- Application Lifecycle Events ---

@app.on_event("startup")
def on_startup():
    print("--- vLLM.manager starting up ---")
    global NVML_INITIALIZED
    if NVML_AVAILABLE:
        try:
            pynvml.nvmlInit()
            NVML_INITIALIZED = True
            print("NVIDIA Management Library (NVML) initialized successfully.")
        except pynvml.NVMLError as e:
            print(f"Warning: Could not initialize NVML. GPU monitoring disabled. Error: {e}")

    print("Loading server configurations...")
    all_configs = config_manager.load_servers_from_config()
    if not all_configs:
        print("No saved server configurations found.")
    else:
        # MODIFICATION: Only start servers with autostart=True
        for config in all_configs:
            if config.autostart:
                try:
                    _start_server_process(config)
                except HTTPException as e:
                    print(f"Failed to autostart server {config.id}: {e.detail}")
    print("--- Startup complete ---")


@app.on_event("shutdown")
def on_shutdown():
    print("--- vLLM.manager shutting down ---")
    if NVML_INITIALIZED:
        pynvml.nvmlShutdown()
        print("NVIDIA Management Library (NVML) shut down.")

    # MODIFICATION: Iterate over IDs to shut down all running servers
    server_ids_to_terminate = list(MANAGED_SERVERS.keys())
    for server_id in server_ids_to_terminate:
        _stop_server_process(server_id)
    print("--- Shutdown complete ---")


# --- Frontend UI Endpoint ---

@app.get("/", response_class=FileResponse, include_in_schema=False)
def read_root():
    return "index.html"

# --- API Endpoints ---

@app.get("/api/system/version")
def get_version_info():
    """
    Returns version information for key components of the environment.
    """
    versions = {
        "vllm": vllm.__version__,
        "python": sys.version.split()[0],
        "torch": torch.__version__,
        "cuda_driver": "N/A",
        "cuda_torch": torch.version.cuda or "N/A"
    }
    if NVML_INITIALIZED:
        try:
            versions["cuda_driver"] = pynvml.nvmlSystemGetDriverVersion()
        except pynvml.NVMLError:
            versions["cuda_driver"] = "Error"
    return versions

@app.get("/api/system/stats", response_model=SystemStats)
def get_system_stats():
    # This endpoint remains unchanged
    cpu_percent = psutil.cpu_percent()
    ram = psutil.virtual_memory()
    gpu_stats_list = []
    if NVML_INITIALIZED:
        try:
            device_count = pynvml.nvmlDeviceGetCount()
            for i in range(device_count):
                handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                name = pynvml.nvmlDeviceGetName(handle)
                utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
                memory = pynvml.nvmlDeviceGetMemoryInfo(handle)
                gpu_stats_list.append(GPUStats(
                    id=i, name=name, load=utilization.gpu,
                    vram_used_percent=round((memory.used / memory.total) * 100, 2),
                    vram_total_mb=memory.total // (1024**2),
                    vram_used_mb=memory.used // (1024**2),
                ))
        except pynvml.NVMLError as e:
            print(f"Error fetching GPU stats: {e}")
    return SystemStats(
        cpu_percent=cpu_percent, ram_percent=ram.percent,
        ram_total_gb=round(ram.total / (1024**3), 2),
        ram_used_gb=round(ram.used / (1024**3), 2),
        gpus=gpu_stats_list,
    )

async def _get_live_status(server_id: str, client: httpx.AsyncClient) -> ServerStatus:
    server_info = MANAGED_SERVERS[server_id]
    process = server_info["process"]
    config = server_info["config"]
    status_str = "initializing"
    if process.poll() is not None:
        status_str = "stopped"
    else:
        try:
            resp = await client.get(f"http://127.0.0.1:{config.port}/v1/models", timeout=1.0)
            if resp.status_code == 200:
                status_str = "healthy"
        except httpx.RequestError:
            status_str = "initializing"
    return ServerStatus(**config.dict(), status=status_str, pid=process.pid)

@app.get("/api/servers", response_model=List[ServerStatus])
async def get_all_servers():
    # MODIFICATION: List all saved configs and enrich with live status
    all_configs = config_manager.load_servers_from_config()
    server_statuses = {cfg.id: ServerStatus(**cfg.dict(), status="stopped") for cfg in all_configs}

    running_ids = [sid for sid, sinfo in MANAGED_SERVERS.items() if sinfo["process"].poll() is None]
    
    async with httpx.AsyncClient() as client:
        tasks = [_get_live_status(sid, client) for sid in running_ids]
        live_statuses = await asyncio.gather(*tasks)
        for status_obj in live_statuses:
            server_statuses[status_obj.id] = status_obj
    
    return sorted(server_statuses.values(), key=lambda s: s.port)

# --- REFACTOR: Endpoints are now ID-based ---

@app.post("/api/servers", response_model=ServerConfig, status_code=status.HTTP_201_CREATED)
def create_server_config():
    """
    Creates a new, blank server configuration and saves it.
    """
    all_configs = config_manager.load_servers_from_config()
    existing_ports = {c.port for c in all_configs}
    new_port = 8001
    while new_port in existing_ports:
        new_port += 1

    new_config = ServerConfig(
        model="<path_to_model>",
        port=new_port,
        # MODIFICATION: Use 'gpu_ids' with a default string value.
        gpu_ids="0",
        gpu_memory_utilization=0.9
    )
    
    all_configs.append(new_config)
    config_manager.save_servers_to_config(all_configs)
    return new_config

@app.put("/api/servers/{server_id}", response_model=ServerStatus)
def update_server_config(server_id: str, new_config: ServerConfig = Body(...)):
    """
    Updates a server's configuration. If the server is running,
    it will be stopped, updated, and restarted.
    """
    all_configs = config_manager.load_servers_from_config()
    config_to_update = next((c for c in all_configs if c.id == server_id), None)
    
    if not config_to_update:
        raise HTTPException(status_code=404, detail="Server configuration not found")

    is_running = server_id in MANAGED_SERVERS and MANAGED_SERVERS[server_id]["process"].poll() is None
    
    if is_running:
        _stop_server_process(server_id)
    
    # Update and save
    updated_configs = [new_config if c.id == server_id else c for c in all_configs]
    config_manager.save_servers_to_config(updated_configs)

    if is_running:
        _start_server_process(new_config)
        # Return an optimistic "initializing" status
        pid = MANAGED_SERVERS[server_id]["process"].pid if server_id in MANAGED_SERVERS else None
        return ServerStatus(**new_config.dict(), status="initializing", pid=pid)
    
    return ServerStatus(**new_config.dict(), status="stopped")

@app.delete("/api/servers/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_server_config(server_id: str):
    """
    Stops a server if it's running and deletes its configuration.
    """
    _stop_server_process(server_id) # Stop first, if running
    
    all_configs = config_manager.load_servers_from_config()
    if not any(c.id == server_id for c in all_configs):
        # This allows deleting a running server that has a deleted config file
        return
        
    updated_configs = [c for c in all_configs if c.id != server_id]
    config_manager.save_servers_to_config(updated_configs)

@app.post("/api/servers/{server_id}/start", response_model=ServerStatus)
def start_server(server_id: str):
    """Starts a configured server."""
    all_configs = config_manager.load_servers_from_config()
    config_to_start = next((c for c in all_configs if c.id == server_id), None)
    
    if not config_to_start:
        raise HTTPException(status_code=404, detail="Server configuration not found")
    
    _start_server_process(config_to_start)
    
    pid = MANAGED_SERVERS[server_id]["process"].pid if server_id in MANAGED_SERVERS else None
    return ServerStatus(**config_to_start.dict(), status="initializing", pid=pid)

@app.post("/api/servers/{server_id}/stop", response_model=ServerStatus)
def stop_server(server_id: str):
    """Stops a running server."""
    all_configs = config_manager.load_servers_from_config()
    config = next((c for c in all_configs if c.id == server_id), None)
    
    if not config:
        # If config is gone but process is running, create a dummy for the response
        if server_id in MANAGED_SERVERS:
            config = MANAGED_SERVERS[server_id]["config"]
        else:
                raise HTTPException(status_code=404, detail="Server not found")

    _stop_server_process(server_id)
    return ServerStatus(**config.dict(), status="stopped")

@app.get("/api/servers/{server_id}/logs", response_model=List[str])
def get_server_logs(server_id: str):
    if server_id not in MANAGED_SERVERS:
        # Check if config exists but is just stopped
        all_configs = config_manager.load_servers_from_config()
        if any(c.id == server_id for c in all_configs):
            return ["Server is stopped. No logs available."]
        raise HTTPException(status_code=404, detail="No server found with this ID.")
    return list(MANAGED_SERVERS[server_id]["logs"])


# --- ADD: Chat Proxy Endpoint ---

@app.post("/api/servers/{server_id}/chat", response_model=ChatResponse)
async def chat_with_server(server_id: str, payload: ChatRequest):
    """
    Acts as a proxy to send a chat completion request to a specific vLLM server.
    """
    if server_id not in MANAGED_SERVERS or MANAGED_SERVERS[server_id]["process"].poll() is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Server is not running or does not exist."
        )

    server_info = MANAGED_SERVERS[server_id]
    config = server_info["config"]
    target_url = f"http://127.0.0.1:{config.port}/v1/chat/completions"

    # The model name sent to vLLM doesn't strictly matter as it serves only one,
    # but it's a required field. We use the configured model name.
    vllm_payload = {
        "model": config.model,
        "messages": [msg.dict() for msg in payload.messages],
        "max_tokens": 2048,
        "temperature": 0.7,
    }

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(target_url, json=vllm_payload)
            response.raise_for_status()  # Raises an exception for 4xx/5xx responses

            response_data = response.json()
            assistant_message = response_data["choices"][0]["message"]["content"]
            
            return ChatResponse(content=assistant_message.strip())

    except httpx.RequestError as e:
        print(f"Error proxying chat request to {target_url}: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not connect to the vLLM server on port {config.port}."
        )
    except (KeyError, IndexError) as e:
        print(f"Error parsing response from vLLM server: {e}. Response: {response.text}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Received an invalid response from the vLLM server."
        )
    except Exception as e:
        print(f"An unexpected error occurred during chat proxy: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred."
        )


# --- ADD: Model Management Endpoints ---

async def _run_model_download(model_id: str, hf_token: str | None):
    """Helper function to run model download in the background and manage the status set."""
    print(f"Adding '{model_id}' to active downloads.")
    DOWNLOADING_MODELS.add(model_id)
    try:
        await model_manager.download_model_from_hub(model_id, hf_token)
    except Exception as e:
        print(f"Background download for {model_id} failed: {e}")
    finally:
        print(f"Removing '{model_id}' from active downloads.")
        DOWNLOADING_MODELS.remove(model_id)


@app.get("/api/models", response_model=List[LocalModelInfo])
def get_local_models():
    """
    Returns a list of all models found in the local Hugging Face cache.
    """
    return model_manager.list_local_models()


@app.get("/api/models/downloading", response_model=List[str])
def get_downloading_models():
    """
    Returns a list of model IDs that are currently being downloaded.
    """
    return list(DOWNLOADING_MODELS)


@app.post("/api/models", status_code=status.HTTP_202_ACCEPTED)
def download_model(
    payload: ModelDownloadRequest,
    background_tasks: BackgroundTasks
):
    """
    Initiates the download of a new model from the Hugging Face Hub.
    This is a non-blocking endpoint that runs the download in the background.
    """
    model_id = payload.model_id
    if not model_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Model ID cannot be empty.")
    
    if model_id in DOWNLOADING_MODELS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Model '{model_id}' is already being downloaded.")

    if model_manager.get_model_path(model_id).exists():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Model '{model_id}' already exists locally.")
    
    hf_token = os.getenv("HUGging_FACE_HUB_TOKEN")
    background_tasks.add_task(_run_model_download, model_id, hf_token)
    
    return {"message": "Model download initiated in the background.", "model_id": model_id}


@app.delete("/api/models", status_code=status.HTTP_204_NO_CONTENT)
def delete_models(payload: ModelDeleteRequest):
    """
    Deletes one or more models from the local cache.
    """
    all_configs = config_manager.load_servers_from_config()

    for model_id in payload.model_ids:
        if model_id in DOWNLOADING_MODELS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot delete '{model_id}' as it is being downloaded."
            )

        used_by = [c.id for c in all_configs if c.model.lower() == model_id.lower()]
        if used_by:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot delete '{model_id}' as it is used by server(s): {', '.join(used_by)}."
            )

        if not model_manager.delete_local_model(model_id):
            # The model_manager logs the specific error. We'll raise a generic one here.
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to delete model '{model_id}'. Check server logs."
            )