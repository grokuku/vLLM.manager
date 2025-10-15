import subprocess
import os
import sys
from typing import Dict, List

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse, FileResponse

from .schemas import ServerConfig, ServerStatus
from . import config_manager

# --- Application Setup ---

app = FastAPI(
    title="vLLM.manager",
    description="A simple web UI and API to manage vLLM server instances.",
    version="0.1.0",
)

# --- Global State ---

# This dictionary will hold the state of all running server processes.
# The key is the port number, and the value is a dictionary containing
# the Popen object and the server's configuration.
# Example: {8001: {"process": Popen_object, "config": ServerConfig_object}}
MANAGED_SERVERS: Dict[int, Dict] = {}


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

    # Create a specific environment for the subprocess to isolate GPU visibility
    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = str(server_config.gpu_id)

    command = [
        sys.executable,  # Use the same python interpreter that runs the manager
        "-m", "vllm.entrypoints.openai.api_server",
        "--model", server_config.model,
        "--port", str(port),
        "--host", "0.0.0.0",
        "--gpu-memory-utilization", str(server_config.gpu_memory_utilization)
    ]

    # Launch the subprocess
    # stdout and stderr are redirected to be potentially used later (e.g., for logging)
    process = subprocess.Popen(
        command,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )

    # Store the process and its configuration in our state manager
    MANAGED_SERVERS[port] = {
        "process": process,
        "config": server_config
    }
    print(f"Successfully launched server on port {port} with PID {process.pid}.")


# --- Application Lifecycle Events ---

@app.on_event("startup")
def on_startup():
    """
    This function runs when the FastAPI application starts.
    It loads server configurations from the config file and starts them.
    """
    print("--- vLLM.manager starting up ---")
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
    It terminates all managed server processes.
    """
    print("--- vLLM.manager shutting down ---")
    ports_to_terminate = list(MANAGED_SERVERS.keys())
    for port in ports_to_terminate:
        process_info = MANAGED_SERVERS[port]
        process = process_info["process"]
        if process.poll() is None:  # Check if the process is still running
            print(f"Terminating server on port {port} (PID: {process.pid})...")
            process.terminate()
            process.wait(timeout=5) # Wait for a few seconds for graceful shutdown
    print("--- Shutdown complete ---")


# --- Frontend UI Endpoint ---

@app.get("/", response_class=FileResponse, include_in_schema=False)
def read_root():
    """
    Serves the main HTML user interface.
    """
    # Assumes index.html is in the same directory as main.py
    return "index.html"


# --- API Endpoints ---

@app.get("/api/servers", response_model=List[ServerStatus])
def get_all_servers():
    """
    Lists all managed servers and their current status.
    """
    statuses = []
    for port, server_info in MANAGED_SERVERS.items():
        process = server_info["process"]
        config = server_info["config"]
        
        status_str = "running"
        if process.poll() is not None:
            status_str = "stopped"

        statuses.append(
            ServerStatus(
                **config.dict(),
                status=status_str,
                pid=process.pid
            )
        )
    return statuses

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

    # Update and save the configuration file
    current_configs = [info["config"] for info in MANAGED_SERVERS.values()]
    config_manager.save_servers_to_config(current_configs)

    process_info = MANAGED_SERVERS[port]
    return ServerStatus(
        **server_config.dict(),
        status="running",
        pid=process_info["process"].pid
    )

@app.delete("/api/servers/{port}", status_code=status.HTTP_204_NO_CONTENT)
def delete_server(port: int):
    """
    Stops and removes a vLLM server.
    """
    if port not in MANAGED_SERVERS or MANAGED_SERVERS[port]["process"].poll() is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No running server found on port {port}."
        )

    # Terminate the process
    process_info = MANAGED_SERVERS[port]
    process = process_info["process"]
    print(f"Stopping server on port {port} (PID: {process.pid})...")
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        print(f"Server on port {port} did not terminate gracefully. Forcing kill.")
        process.kill()

    # Remove from state
    del MANAGED_SERVERS[port]

    # Update and save the configuration file
    current_configs = [info["config"] for info in MANAGED_SERVERS.values()]
    config_manager.save_servers_to_config(current_configs)

    return JSONResponse(content={"message": f"Server on port {port} has been stopped."}, status_code=status.HTTP_200_OK)