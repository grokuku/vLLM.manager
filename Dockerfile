# Utiliser l'image officielle vLLM comme base pour avoir toutes les dépendances GPU
FROM vllm/vllm-openai:latest

# Définir le répertoire de travail
WORKDIR /app

# Installer les dépendances Python pour notre application de gestion
RUN pip install fastapi "uvicorn[standard]" python-multipart pydantic-settings

# Copier le code de l'application (qui sera créé plus tard)
COPY ./app /app

# Exposer le port de l'API de gestion
EXPOSE 8000

# Commande pour démarrer l'application FastAPI
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]