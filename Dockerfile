# Utiliser l'image officielle vLLM comme base pour avoir toutes les dépendances GPU
FROM vllm/vllm-openai:latest

# Définir le répertoire de travail
WORKDIR /app

# Installer les dépendances Python pour notre application de gestion
# AJOUT: Ajout de psutil pour le monitoring système (CPU/RAM) et pynvml pour le monitoring GPU (NVIDIA).
RUN pip install fastapi "uvicorn[standard]" python-multipart pydantic-settings psutil pynvml httpx

# Copier le code de l'application. La destination est /app car c'est le WORKDIR.
COPY ./app .

# Exposer le port de l'API de gestion
EXPOSE 8000

# FIX: Réinitialiser l'ENTRYPOINT de l'image de base pour éviter les conflits.
ENTRYPOINT []

# Commande pour démarrer notre application FastAPI.
# FIX: Utiliser "main:app" car le WORKDIR est déjà /app.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]