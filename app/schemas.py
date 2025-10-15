from pydantic import BaseModel, Field
from typing import Optional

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
    status: str = Field(..., description="The current status of the server (e.g., 'running', 'stopped', 'error').")
    pid: Optional[int] = Field(None, description="The process ID of the running vLLM server.")