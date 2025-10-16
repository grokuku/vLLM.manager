import subprocess
import os
import sys
from typing import Dict, List

import threading
from collections import deque

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

import psutil
try:
    import pynvml
    NVML_AVAILABLE = True
except ImportError:
    NVML_AVAILABLE = False
    print("Warning: pynvml library not found. GPU monitoring will be disabled.")

import httpx
import asyncio

from schemas import ServerConfig, ServerStatus, SystemStats, GPUStats
import config_manager

# --- Application Setup ---

app = FastAPI(
    title="vLLM.manager",
    description="A simple web UI and API to manage vLLM server instances.",
    version="0.1.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")


# --- Global State ---

MANAGED_SERVERS: Dict[int, Dict] = {}
NVML_INITIALIZED = False


# --- Log Capture Helper ---

def _log_reader(pipe, log_deque: deque):
    """
    Reads lines from a subprocess pipe and appends them to a deque.
    This function is meant to be run in a separate thread.
    """
    try:
        with pipe:
            for line in iter(pipe.readline, b''):
                log_deque.append(line.decode('utf-8').strip())
    except Exception as e:
        print(f"Log reading thread failed: {e}")


# --- Process Management Helper ---

def _start_server_process(server_config: ServerConfig):
    """
    Starts a vLLM server as a subprocess based on the provided configuration.
    """
    port = server_config.port
    if port in MANAGED_SERVERS and MANAGED_SERVERS[port]["process"].poll() is None:
        print(f"Server on port {port} is already running.")
        return

    print(f"Attempting to start server on port {port} for model {server_config.model}...")

    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = str(server_config.gpu_id)
    # FIX: Force unbuffered output for the subprocess to get real-time logs.
    env["PYTHONUNBUFFERED"] = "1"

    command = [
        sys.executable,
        "-m", "vllm.entrypoints.openai.api_server",
        "--model", server_config.model,
        "--port", str(port),
        "--host", "0.0.0.0",
        "--gpu-memory-utilization", str(server_config.gpu_memory_utilization)
    ]

    process = subprocess.Popen(
        command,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    log_deque = deque(maxlen=200)

    stdout_thread = threading.Thread(target=_log_reader, args=(process.stdout, log_deque), daemon=True)
    stderr_thread = threading.Thread(target=_log_reader, args=(process.stderr, log_deque), daemon=True)
    stdout_thread.start()
    stderr_thread.start()

    MANAGED_SERVERS[port] = {
        "process": process,
        "config": server_config,
        "logs": log_deque,
        "threads": (stdout_thread, stderr_thread)
    }
    print(f"Successfully launched server on port {port} with PID {process.pid}.")


# --- Application Lifecycle Events ---

@app.on_event("startup")
def on_startup():
    """
    This function runs when the FastAPI application starts.
    It loads server configurations and initializes monitoring libraries.
    """
    print("--- vLLM.manager starting up ---")

    global NVML_INITIALIZED
    if NVML_AVAILABLE:
        try:
            pynvml.nvmlInit()
            NVML_INITIALIZED = True
            print("NVIDIA Management Library (NVML) initialized successfully.")
        except pynvml.NVMLError as e:
            print(f"Warning: Could not initialize NVML. GPU monitoring will be disabled. Error: {e}")

    print("Loading server configurations from servers.conf...")
    initial_configs = config_manager.load_servers_from_config()
    if not initial_configs:
        print("No saved server configurations found.")
    else:
        for config in initial_configs:
            _start_server_process(config)
    print("--- Startup complete ---")


@app.on_event("shutdown")
def on_shutdown():
    """
    This function runs when the FastAPI application is shutting down.
    It terminates all managed server processes and cleans up monitoring libraries.
    """
    print("--- vLLM.manager shutting down ---")

    if NVML_INITIALIZED:
        pynvml.nvmlShutdown()
        print("NVIDIA Management Library (NVML) shut down.")

    ports_to_terminate = list(MANAGED_SERVERS.keys())
    for port in ports_to_terminate:
        process_info = MANAGED_SERVERS[port]
        process = process_info["process"]
        if process.poll() is None:
            print(f"Terminating server on port {port} (PID: {process.pid})...")
            process.terminate()
            process.wait(timeout=5)
    print("--- Shutdown complete ---")


# --- Frontend UI Endpoint ---

@app.get("/", response_class=FileResponse, include_in_schema=False)
def read_root():
    """
    Serves the main HTML user interface.
    """
    return "index.html"


# --- API Endpoints ---

@app.get("/api/system/stats", response_model=SystemStats)
def get_system_stats():
    """
    Provides real-time system and GPU monitoring statistics.
    """
    cpu_percent = psutil.cpu_percent()
    ram = psutil.virtual_memory()
    ram_percent = ram.percent
    ram_total_gb = round(ram.total / (1024**3), 2)
    ram_used_gb = round(ram.used / (1024**3), 2)

    gpu_stats_list = []
    if NVML_INITIALIZED:
        try:
            device_count = pynvml.nvmlDeviceGetCount()
            for i in range(device_count):
                handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                name = pynvml.nvmlDeviceGetName(handle)
                utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)
                memory = pynvml.nvmlDeviceGetMemoryInfo(handle)
                
                vram_total_mb = memory.total // (1024**2)
                vram_used_mb = memory.used // (1024**2)
                vram_used_percent = round((memory.used / memory.total) * 100, 2)

                gpu_stats_list.append(
                    GPUStats(
                        id=i,
                        name=name,
                        load=utilization.gpu,
                        vram_used_percent=vram_used_percent,
                        vram_total_mb=vram_total_mb,
                        vram_used_mb=vram_used_mb,
                    )
                )
        except pynvml.NVMLError as e:
            print(f"Error fetching GPU stats: {e}")
            gpu_stats_list = []

    return SystemStats(
        cpu_percent=cpu_percent,
        ram_percent=ram_percent,
        ram_total_gb=ram_total_gb,
        ram_used_gb=ram_used_gb,
        gpus=gpu_stats_list,
    )

async def _get_server_status(port: int, server_info: dict, client: httpx.AsyncClient) -> ServerStatus:
    """Helper to determine the status of a single server."""
    process = server_info["process"]
    config = server_info["config"]
    
    status_str = "initializing"
    pid = process.pid

    if process.poll() is not None:
        status_str = "stopped"
    else:
        try:
            response = await client.get(f"http://127.0.0.1:{port}/v1/models", timeout=1.0)
            if response.status_code == 200:
                status_str = "healthy"
        except httpx.ConnectError:
            status_str = "initializing"
        except Exception as e:
            print(f"Health check for port {port} failed: {e}")
            status_str = "initializing"
            
    return ServerStatus(
        **config.dict(),
        status=status_str,
        pid=pid
    )

@app.get("/api/servers", response_model=List[ServerStatus])
async def get_all_servers():
    """
    Lists all managed servers and their current status, including a health check.
    """
    if not MANAGED_SERVERS:
        return []

    async with httpx.AsyncClient() as client:
        tasks = [
            _get_server_status(port, server_info, client)
            for port, server_info in MANAGED_SERVERS.items()
        ]
        statuses = await asyncio.gather(*tasks)
    
    return sorted(statuses, key=lambda s: s.port)


@app.get("/api/servers/{port}/logs", response_model=List[str])
def get_server_logs(port: int):
    """
    Retrieves the captured logs for a specific server.
    """
    if port not in MANAGED_SERVERS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No server found on port {port}."
        )
    return list(MANAGED_SERVERS[port]["logs"])


@app.post("/api/servers", response_model=ServerStatus, status_code=status.HTTP_201_CREATED)
def create_server(server_config: ServerConfig):
    """
    Creates and starts a new vLLM server.
    """
    port = server_config.port
    if port in MANAGED_SERVERS and MANAGED_SERVERS[port]["process"].poll() is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A server is already running on port {port}."
        )

    _start_server_process(server_config)

    all_configs = [info["config"] for info in MANAGED_SERVERS.values()]
    config_manager.save_servers_to_config(all_configs)

    process_info = MANAGED_SERVERS[port]
    return ServerStatus(
        **server_config.dict(),
        status="initializing",
        pid=process_info["process"].pid
    )

@app.delete("/api/servers/{port}", status_code=status.HTTP_204_NO_CONTENT)
def delete_server(port: int):
    """
    Stops and removes a vLLM server.
    """
    if port not in MANAGED_SERVERS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No server found on port {port}."
        )

    process_info = MANAGED_SERVERS.pop(port)
    process = process_info["process"]

    if process.poll() is None:
        print(f"Stopping server on port {port} (PID: {process.pid})...")
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            print(f"Server on port {port} did not terminate gracefully. Forcing kill.")
            process.kill()

    current_configs = [info["config"] for info in MANAGED_SERVERS.values()]
    config_manager.save_servers_to_config(current_configs)

    return