#### app/schemas.py
from pydantic import BaseModel, Field
from typing import Optional, List
# AJOUT: Importer uuid pour générer des identifiants uniques
import uuid

class ServerConfig(BaseModel):
    """
    Schema for the configuration needed to start a new vLLM server.
    This is used as the input for the POST request.
    """
    # AJOUT: id unique pour chaque configuration de serveur.
    # default_factory=uuid.uuid4 génère un nouvel UUID à chaque création d'objet.
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier for the server configuration.")
    model: str = Field(..., description="The name of the model to be served (e.g., 'meta-llama/Llama-3-8B-Instruct').")
    port: int = Field(..., gt=8000, lt=65535, description="The port on which the vLLM server will listen.")
    # MODIFICATION: Changed from a single int to a comma-separated string to support multiple GPUs.
    gpu_ids: str = Field("0", description="Comma-separated list of GPU IDs to use for this server (e.g., '0,1').")
    gpu_memory_utilization: float = Field(0.90, gt=0, le=1, description="The maximum percentage of VRAM to be used by the server.")
    # AJOUT: Ajouter le champ dtype pour la compatibilité matérielle.
    dtype: str = Field("auto", description="The data type for the model weights (e.g., 'auto', 'float16', 'bfloat16').")
    # AJOUT: Champ pour la fonctionnalité d'autostart.
    autostart: bool = Field(False, description="Whether the server should be started automatically on application startup.")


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

# --- ADD: New schemas for model management ---

class LocalModelInfo(BaseModel):
    """
    Schema for representing a model found in the local Hugging Face cache.
    """
    id: str = Field(..., description="The model's repository ID on the Hugging Face Hub.")
    size_gb: float = Field(..., description="The total size of the model on disk in gigabytes.")
    last_modified: str = Field(..., description="The ISO timestamp of when the model was last modified.")

class ModelDownloadRequest(BaseModel):
    """
    Schema for the request body to download a new model.
    """
    model_id: str = Field(..., description="The Hugging Face Hub ID of the model to download.")

class ModelDeleteRequest(BaseModel):
    """
    Schema for the request body to delete one or more local models.
    """
    model_ids: List[str] = Field(..., description="A list of model IDs to be deleted from the local cache.")

# --- ADD: New schemas for the chat functionality ---

class ChatMessage(BaseModel):
    """
    Represents a single message in the chat history, compliant with OpenAI's format.
    """
    role: str = Field(..., description="The role of the message sender (e.g., 'user', 'assistant').")
    content: str = Field(..., description="The content of the message.")

class ChatRequest(BaseModel):
    """
    Schema for the request body sent from the frontend for a chat completion.
    """
    messages: List[ChatMessage] = Field(..., description="The entire conversation history.")

class ChatResponse(BaseModel):
    """
    Schema for the response body sent back to the frontend with the model's reply.
    """
    content: str = Field(..., description="The content of the assistant's response.")