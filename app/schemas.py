from pydantic import BaseModel, Field
from typing import Optional, List

class ServerConfig(BaseModel):
    """
    Schema for the configuration needed to start a new vLLM server.
    This is used as the input for the POST request.
    """
    model: str = Field(..., description="The name of the model to be served (e.g., 'meta-llama/Llama-3-8B-Instruct').")
    port: int = Field(..., gt=8000, lt=65535, description="The port on which the vLLM server will listen.")
    gpu_id: int = Field(..., ge=0, description="The ID of the GPU to use for this server.")
    gpu_memory_utilization: float = Field(0.90, gt=0, le=1, description="The maximum percentage of VRAM to be used by the server.")

class ServerStatus(ServerConfig):
    """
    Schema for representing the status of a running vLLM server.
    This is used as the output for GET requests.
    """
    status: str = Field(..., description="The current status of the server (e.g., 'healthy', 'initializing', 'stopped').")
    pid: Optional[int] = Field(None, description="The process ID of the running vLLM server.")

# --- AJOUT: Nouveaux schémas pour le monitoring système ---

class GPUStats(BaseModel):
    """
    Schema for representing the statistics of a single GPU.
    """
    id: int = Field(..., description="The GPU device ID.")
    name: str = Field(..., description="The name of the GPU model.")
    load: float = Field(..., description="GPU utilization percentage (0.0 to 100.0).")
    vram_used_percent: float = Field(..., description="VRAM usage percentage (0.0 to 100.0).")
    vram_total_mb: int = Field(..., description="Total VRAM in megabytes.")
    vram_used_mb: int = Field(..., description="Used VRAM in megabytes.")

class SystemStats(BaseModel):
    """
    Schema for the overall system and GPU monitoring statistics.
    This is the response model for the system stats endpoint.
    """
    cpu_percent: float = Field(..., description="System-wide CPU utilization percentage.")
    ram_percent: float = Field(..., description="System-wide RAM utilization percentage.")
    ram_total_gb: float = Field(..., description="Total system RAM in gigabytes.")
    ram_used_gb: float = Field(..., description="Used system RAM in gigabytes.")
    gpus: List[GPUStats] = Field(..., description="A list containing statistics for each available GPU.")