/* #### app/static/main.js */
document.addEventListener('DOMContentLoaded', () => {
    // --- Server Management Elements ---
    const tableBody = document.getElementById('servers-table-body');
    const errorMessage = document.getElementById('error-message');
    const addServerBtn = document.getElementById('add-server-btn');

    // --- System Monitoring Elements ---
    const cpuProgress = document.getElementById('cpu-progress');
    const ramProgress = document.getElementById('ram-progress');
    const ramDetails = document.getElementById('ram-details');
    const gpuStatsContainer = document.getElementById('gpu-stats-container');
    const refreshIntervalDisplay = document.getElementById('refresh-interval-display');
    const decreaseIntervalBtn = document.getElementById('decrease-interval');
    const increaseIntervalBtn = document.getElementById('increase-interval');

    // --- Log Modal Elements ---
    const logModalOverlay = document.getElementById('log-modal-overlay');
    const logModalTitle = document.getElementById('log-modal-title');
    const logModalContent = logModalOverlay.querySelector('.modal-content');
    const logModalHeader = document.getElementById('log-modal-header');
    const logContentArea = document.getElementById('log-content-area').querySelector('code');
    const closeModalBtn = document.getElementById('close-modal-btn');

    // --- Model Management Elements ---
    const modelErrorMessage = document.getElementById('model-error-message');
    const downloadModelForm = document.getElementById('download-model-form');
    const modelIdInput = document.getElementById('model-id-input');
    const downloadModelBtn = document.getElementById('download-model-btn');
    const modelsTableBody = document.getElementById('models-table-body');
    const deleteSelectedModelsBtn = document.getElementById('delete-selected-models-btn');
    const selectAllModelsCheckbox = document.getElementById('select-all-models-checkbox');

    // --- AJOUT: Chat Modal Elements ---
    const chatModalOverlay = document.getElementById('chat-modal-overlay');
    const chatModalTitle = document.getElementById('chat-modal-title');
    const chatModalContent = chatModalOverlay.querySelector('.modal-content');
    const chatModalHeader = document.getElementById('chat-modal-header');
    const closeChatModalBtn = document.getElementById('close-chat-modal-btn');
    const chatHistoryArea = document.getElementById('chat-history-area');
    const chatForm = document.getElementById('chat-form');
    const chatMessageInput = document.getElementById('chat-message-input');
    const chatSendBtn = document.getElementById('chat-send-btn');

    // --- Version Info Element ---
    const versionInfo = document.getElementById('version-info');

    const API_BASE_URL = '/api';
    let refreshInterval = 2000;
    let monitoringIntervalId = null;
    let availableModels = [];
    // AJOUT: Variable pour stocker l'ID du serveur de chat actif
    let currentChatServerId = null;

    // --- API Helper Functions ---

    const api = {
        get: (endpoint) => fetch(`${API_BASE_URL}${endpoint}`),
        post: (endpoint, body) => fetch(`${API_BASE_URL}${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        }),
        put: (endpoint, body) => fetch(`${API_BASE_URL}${endpoint}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        }),
        delete: (endpoint, body) => {
            const options = { method: 'DELETE' };
            if (body) {
                options.headers = { 'Content-Type': 'application/json' };
                options.body = JSON.stringify(body);
            }
            return fetch(`${API_BASE_URL}${endpoint}`, options);
        },
    };

    const handleApiResponse = async (response) => {
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ detail: 'Unknown server error' }));
            throw new Error(errorData.detail || `HTTP error! Status: ${response.status}`);
        }
        return response.status === 204 ? null : response.json();
    };

    // --- Core Application Logic ---

    const generateModelDropdown = (selectedModel) => {
        const allOptions = new Set(availableModels.map(m => m.id));
        allOptions.add(selectedModel);

        const optionsHtml = Array.from(allOptions).sort().map(modelId =>
            `<option value="${modelId}" ${modelId === selectedModel ? 'selected' : ''}>${modelId}</option>`
        ).join('');

        return `<select name="model">${optionsHtml}</select>`;
    };

    const generateDtypeDropdown = (selectedDtype) => {
        const options = ['auto', 'float16', 'bfloat16'];
        const optionsHtml = options.map(dtype =>
            `<option value="${dtype}" ${dtype.toLowerCase() === (selectedDtype || 'auto').toLowerCase() ? 'selected' : ''}>${dtype}</option>`
        ).join('');
        return `<select name="dtype">${optionsHtml}</select>`;
    };

    const fetchAndRenderServers = async () => {
        try {
            const servers = await handleApiResponse(await api.get('/servers'));
            const serverDataById = new Map(servers.map(s => [s.id, s]));
            const rows = tableBody.querySelectorAll('tr[data-id]');
            const displayedIds = new Set();

            rows.forEach(row => {
                const serverId = row.dataset.id;
                displayedIds.add(serverId);
                const server = serverDataById.get(serverId);

                if (server) {
                    const isHealthy = server.status === 'healthy';
                    const isStopped = server.status === 'stopped';

                    const statusSpan = row.querySelector(`span[class^="status-"]`);
                    if (statusSpan.textContent !== server.status) {
                        statusSpan.className = `status-${server.status}`;
                        statusSpan.textContent = server.status;
                    }

                    const pidCell = row.cells[6];
                    const pidText = server.pid || 'N/A';
                    if (pidCell.textContent !== pidText) {
                        pidCell.textContent = pidText;
                    }

                    // Gérer le bouton Start/Stop
                    const startStopBtn = row.querySelector('[data-action="start"], [data-action="stop"]');
                    const currentAction = startStopBtn.dataset.action;
                    if ((isStopped && currentAction === 'stop') || (!isStopped && currentAction === 'start')) {
                        const isModelInvalid = server.model === '<path_to_model>';
                        startStopBtn.outerHTML = isStopped
                            ? `<button class="action-button start-btn" data-action="start" ${isModelInvalid ? 'disabled' : ''}>Start</button>`
                            : `<button class="action-button stop-btn" data-action="stop">Stop</button>`;
                    }

                    // AJOUT: Gérer le bouton Test
                    const testBtn = row.querySelector('[data-action="test"]');
                    if (testBtn) {
                        testBtn.disabled = !isHealthy;
                    }

                } else {
                    row.remove();
                }
            });

            servers.forEach(server => {
                if (!displayedIds.has(server.id)) {
                    const row = document.createElement('tr');
                    row.dataset.id = server.id;
                    const isStopped = server.status === 'stopped';
                    const isHealthy = server.status === 'healthy';
                    const isModelInvalid = server.model === '<path_to_model>';
                    const startStopBtn = isStopped
                        ? `<button class="action-button start-btn" data-action="start" ${isModelInvalid ? 'disabled' : ''}>Start</button>`
                        : `<button class="action-button stop-btn" data-action="stop">Stop</button>`;

                    row.innerHTML = `
                        <td>${generateModelDropdown(server.model)}</td>
                        <td><input type="number" value="${server.port}" name="port" min="8001" max="65535"></td>
                        <td><input type="text" value="${server.gpu_ids}" name="gpu_ids"></td>
                        <td><input type="number" value="${server.gpu_memory_utilization}" name="gpu_memory_utilization" min="0.1" max="1.0" step="0.05"></td>
                        <td>${generateDtypeDropdown(server.dtype)}</td>
                        <td><input type="checkbox" ${server.autostart ? 'checked' : ''} name="autostart"></td>
                        <td>${server.pid || 'N/A'}</td>
                        <td><span class="status-${server.status}">${server.status}</span></td>
                        <td class="actions-cell">
                            ${startStopBtn}
                            <button class="action-button update-btn" data-action="update" disabled>Update</button>
                            <!-- MODIFICATION: Ajout du bouton Test -->
                            <button class="action-button test-btn" data-action="test" ${!isHealthy ? 'disabled' : ''}>Test</button>
                            <button class="action-button logs-btn" data-action="logs">Logs</button>
                            <button class="action-button delete-btn" data-action="delete">Delete</button>
                        </td>
                    `;
                    tableBody.appendChild(row);
                }
            });

            if (tableBody.childElementCount === 0) {
                tableBody.innerHTML = '<tr><td colspan="9" style="text-align:center;">No servers configured. Click "Add New Server" to begin.</td></tr>';
            } else {
                const placeholder = tableBody.querySelector('td[colspan="9"]');
                if (placeholder) placeholder.parentElement.remove();
            }

        } catch (error) {
            errorMessage.textContent = error.message;
        }
    };

    const fetchAndRenderSystemStats = async () => {
        try {
            const stats = await handleApiResponse(await api.get('/system/stats'));

            cpuProgress.style.width = `${stats.cpu_percent}%`;
            cpuProgress.textContent = `${stats.cpu_percent.toFixed(1)}%`;
            ramProgress.style.width = `${stats.ram_percent}%`;
            ramProgress.textContent = `${stats.ram_percent.toFixed(1)}%`;
            ramDetails.textContent = `${stats.ram_used_gb.toFixed(2)} GB / ${stats.ram_total_gb.toFixed(2)} GB`;

            gpuStatsContainer.innerHTML = '';
            if (stats.gpus && stats.gpus.length > 0) {
                stats.gpus.forEach(gpu => {
                    const gpuElement = document.createElement('div');
                    gpuElement.className = 'stat-item';
                    gpuElement.innerHTML = `
                        <label>GPU ${gpu.id}: ${gpu.name}</label>
                        <div class="progress-bar-container" title="GPU Load"><div class="progress-bar" style="width: ${gpu.load}%; background-color: #28a745;">${gpu.load.toFixed(1)}%</div></div>
                        <div class="progress-bar-container" title="VRAM Usage"><div class="progress-bar" style="width: ${gpu.vram_used_percent}%;">${gpu.vram_used_percent.toFixed(1)}%</div></div>
                        <span class="stat-details">VRAM: ${gpu.vram_used_mb} MB / ${gpu.vram_total_mb} MB</span>
                    `;
                    gpuStatsContainer.appendChild(gpuElement);
                });
            } else {
                gpuStatsContainer.innerHTML = '<p>No GPU stats available.</p>';
            }
        } catch (error) {
            console.error("Error fetching system stats:", error);
        }
    };

    const fetchAndRenderModels = async () => {
        try {
            const [localModels, downloadingIds] = await Promise.all([
                handleApiResponse(await api.get('/models')),
                handleApiResponse(await api.get('/models/downloading'))
            ]);

            const downloadingSet = new Set(downloadingIds);
            availableModels = localModels.filter(m => !downloadingSet.has(m.id));

            const modelMap = new Map();
            localModels.forEach(m => modelMap.set(m.id, { ...m, isDownloading: downloadingSet.has(m.id) }));
            downloadingIds.forEach(id => {
                if (!modelMap.has(id)) {
                    modelMap.set(id, { id, size_gb: 0, last_modified: 'N/A', isDownloading: true });
                }
            });

            const displayedIds = new Set();
            const rows = modelsTableBody.querySelectorAll('tr[data-id]');

            rows.forEach(row => {
                const modelId = row.dataset.id;
                displayedIds.add(modelId);
                const model = modelMap.get(modelId);

                if (model) {
                    const statusCell = row.cells[4];
                    const statusHtml = model.isDownloading ? `<span class="status-downloading">downloading...</span>` : '<span>available</span>';
                    if (statusCell.innerHTML !== statusHtml) {
                        statusCell.innerHTML = statusHtml;
                    }
                    const checkbox = row.querySelector('input[name="model_select"]');
                    if (checkbox.disabled && !model.isDownloading) {
                        checkbox.disabled = false;
                    }
                } else {
                    row.remove();
                }
            });

            modelMap.forEach(model => {
                if (!displayedIds.has(model.id)) {
                    const row = document.createElement('tr');
                    row.dataset.id = model.id;
                    const statusHtml = model.isDownloading ? `<span class="status-downloading">downloading...</span>` : '<span>available</span>';
                    const sizeDisplay = model.isDownloading ? '...' : `${model.size_gb.toFixed(2)} GB`;
                    const modifiedDisplay = model.isDownloading || model.last_modified === 'N/A' ? '...' : new Date(model.last_modified).toLocaleString();

                    row.innerHTML = `
                        <td class="checkbox-cell"><input type="checkbox" name="model_select" value="${model.id}" ${model.isDownloading ? 'disabled' : ''}></td>
                        <td>${model.id}</td>
                        <td>${sizeDisplay}</td>
                        <td>${modifiedDisplay}</td>
                        <td>${statusHtml}</td>
                    `;
                    modelsTableBody.appendChild(row);
                }
            });

            if (modelsTableBody.childElementCount === 0) {
                modelsTableBody.innerHTML = '<tr><td colspan="5" style="text-align:center;">No models found. Download one to begin.</td></tr>';
            } else {
                const placeholder = modelsTableBody.querySelector('td[colspan="5"]');
                if (placeholder) placeholder.parentElement.remove();
            }

        } catch (error) {
            modelErrorMessage.textContent = error.message;
        }
    };

    const fetchAndRenderVersionInfo = async () => {
        try {
            const versions = await handleApiResponse(await api.get('/system/version'));
            versionInfo.textContent = `vLLM: ${versions.vllm} | Torch: ${versions.torch} | CUDA (Driver: ${versions.cuda_driver}, Torch: ${versions.cuda_torch}) | Python: ${versions.python}`;
        } catch (error) {
            versionInfo.textContent = 'Could not load version info.';
            console.error('Error fetching version info:', error);
        }
    };

    // --- Event Handlers ---

    tableBody.addEventListener('click', async (e) => {
        const button = e.target.closest('button[data-action]');
        if (!button) return;

        const action = button.dataset.action;
        const row = button.closest('tr');
        const serverId = row.dataset.id;
        errorMessage.textContent = '';

        try {
            let forceRefresh = false;
            switch (action) {
                case 'start':
                case 'stop':
                    await handleApiResponse(await api.post(`/servers/${serverId}/${action}`));
                    forceRefresh = true;
                    break;
                case 'update':
                    const inputs = row.querySelectorAll('input, select');
                    const updatedConfig = { id: serverId };
                    inputs.forEach(input => {
                        const name = input.name;
                        if (!name) return;

                        if (input.type === 'checkbox') {
                            updatedConfig[name] = input.checked;
                        } else if (input.type === 'number') {
                            updatedConfig[name] = parseFloat(input.value);
                        } else {
                            updatedConfig[name] = input.value;
                        }
                    });
                    await handleApiResponse(await api.put(`/servers/${serverId}`, updatedConfig));
                    row.classList.remove('edited');
                    button.disabled = true;
                    forceRefresh = true;
                    break;
                case 'logs':
                    handleShowLogs(serverId, row.querySelector('[name="port"]').value);
                    break;
                case 'test':
                    const modelName = row.querySelector('[name="model"]').value;
                    handleShowChat(serverId, modelName);
                    break;
                case 'delete':
                    if (confirm('Are you sure you want to permanently delete this server configuration?')) {
                        await handleApiResponse(await api.delete(`/servers/${serverId}`));
                        forceRefresh = true;
                    }
                    break;
            }
            if (forceRefresh) fetchAndRenderServers();
        } catch (error) {
            errorMessage.textContent = error.message;
        }
    });

    tableBody.addEventListener('input', (e) => {
        const row = e.target.closest('tr');
        if (row) {
            row.classList.add('edited');
            const updateBtn = row.querySelector('button[data-action="update"]');
            if (updateBtn) updateBtn.disabled = false;

            if (e.target.name === 'model' && e.target.value !== '<path_to_model>') {
                const startBtn = row.querySelector('button[data-action="start"]');
                if (startBtn) startBtn.disabled = false;
            }
        }
    });

    addServerBtn.addEventListener('click', async () => {
        try {
            await handleApiResponse(await api.post('/servers'));
            fetchAndRenderServers();
        } catch (error) {
            errorMessage.textContent = error.message;
        }
    });

    const handleShowLogs = async (serverId, port) => {
        logModalTitle.textContent = `Server Logs (Port: ${port}, ID: ${serverId.substring(0, 8)})`;
        logContentArea.textContent = 'Loading logs...';
        logModalOverlay.style.display = 'block';
        try {
            const logs = await handleApiResponse(await api.get(`/servers/${serverId}/logs`));
            logContentArea.textContent = logs.length > 0 ? logs.join('\n') : 'No logs captured for this server.';
            const modalBody = logModalOverlay.querySelector('.modal-body');
            modalBody.scrollTop = modalBody.scrollHeight;
        } catch (error) {
            logContentArea.textContent = `Error: ${error.message}`;
        }
    };

    // --- AJOUT: Event handlers for Chat Modal ---

    const handleShowChat = (serverId, modelName) => {
        currentChatServerId = serverId;
        chatModalTitle.textContent = `Chat with ${modelName.split('/').pop()}`;
        chatHistoryArea.innerHTML = ''; // Clear previous history

        // Add a welcome message
        appendChatMessage("Hello! I'm the assistant running on this server. How can I help you today?", 'assistant');

        chatModalOverlay.style.display = 'block';
        chatMessageInput.focus();
    };

    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const message = chatMessageInput.value.trim();
        if (!message || !currentChatServerId) return;

        appendChatMessage(message, 'user');
        chatMessageInput.value = '';
        chatSendBtn.disabled = true;
        chatMessageInput.disabled = true;

        const typingIndicator = appendChatMessage('Assistant is typing...', 'assistant', true);

        // Build conversation history from the DOM
        const messages = Array.from(chatHistoryArea.querySelectorAll('.chat-message'))
            .filter(el => !el.classList.contains('typing-indicator')) // Exclude typing indicator
            .map(el => ({
                role: el.dataset.role,
                content: el.querySelector('.message-content').textContent
            }));

        try {
            const response = await handleApiResponse(await api.post(`/servers/${currentChatServerId}/chat`, { messages }));
            appendChatMessage(response.content, 'assistant');
        } catch (error) {
            appendChatMessage(`Error: ${error.message}`, 'assistant');
        } finally {
            typingIndicator.remove();
            chatSendBtn.disabled = false;
            chatMessageInput.disabled = false;
            chatMessageInput.focus();
        }
    });

    const appendChatMessage = (content, role, isTyping = false) => {
        const messageDiv = document.createElement('div');
        messageDiv.classList.add('chat-message', role);
        messageDiv.dataset.role = role;
        if (isTyping) {
            messageDiv.classList.add('typing-indicator');
        }

        // Using a specific inner element for content makes it easier to select later
        messageDiv.innerHTML = `<div class="message-content">${content}</div>`;

        chatHistoryArea.appendChild(messageDiv);
        chatHistoryArea.scrollTop = chatHistoryArea.scrollHeight; // Auto-scroll
        return messageDiv;
    };

    closeChatModalBtn.addEventListener('click', () => {
        chatModalOverlay.style.display = 'none';
        currentChatServerId = null; // Clear the context
    });

    // --- Event handlers for Model Management ---

    downloadModelForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const modelId = modelIdInput.value.trim();
        if (!modelId) return;

        downloadModelBtn.disabled = true;
        downloadModelBtn.textContent = 'Requesting...';
        modelErrorMessage.textContent = '';

        try {
            await handleApiResponse(await api.post('/models', { model_id: modelId }));
            modelIdInput.value = '';
            await fetchAndRenderModels();
        } catch (error) {
            modelErrorMessage.textContent = error.message;
        } finally {
            downloadModelBtn.disabled = false;
            downloadModelBtn.textContent = 'Download';
        }
    });

    deleteSelectedModelsBtn.addEventListener('click', async () => {
        const selectedCheckboxes = modelsTableBody.querySelectorAll('input[name="model_select"]:checked');
        const modelIdsToDelete = Array.from(selectedCheckboxes).map(cb => cb.value);

        if (modelIdsToDelete.length === 0) {
            alert('Please select at least one model to delete.');
            return;
        }

        if (confirm(`Are you sure you want to permanently delete ${modelIdsToDelete.length} model(s)? This cannot be undone.`)) {
            try {
                modelErrorMessage.textContent = '';
                await handleApiResponse(await api.delete('/models', { model_ids: modelIdsToDelete }));
                await fetchAndRenderModels();
                selectAllModelsCheckbox.checked = false;
            } catch (error) {
                modelErrorMessage.textContent = error.message;
            }
        }
    });

    selectAllModelsCheckbox.addEventListener('click', (e) => {
        const checkboxes = modelsTableBody.querySelectorAll('input[name="model_select"]:not(:disabled)');
        checkboxes.forEach(checkbox => {
            checkbox.checked = e.target.checked;
        });
    });

    // --- Monitoring & Initialization ---

    const updateDynamicData = async () => {
        const statsPromise = fetchAndRenderSystemStats();
        await fetchAndRenderModels();
        await fetchAndRenderServers();
        await statsPromise;
    };

    const startMonitoring = () => {
        if (monitoringIntervalId) clearInterval(monitoringIntervalId);
        updateDynamicData();
        monitoringIntervalId = setInterval(updateDynamicData, refreshInterval);
        refreshIntervalDisplay.textContent = `${(refreshInterval / 1000).toFixed(1)}s`;
    };

    decreaseIntervalBtn.addEventListener('click', () => {
        if (refreshInterval > 600) {
            refreshInterval -= 200;
            startMonitoring();
        }
    });

    increaseIntervalBtn.addEventListener('click', () => {
        if (refreshInterval < 3000) {
            refreshInterval += 200;
            startMonitoring();
        }
    });

    closeModalBtn.addEventListener('click', () => {
        logModalOverlay.style.display = 'none';
    });

    function makeDraggable(elmnt, header) {
        let pos1 = 0, pos2 = 0, pos3 = 0, pos4 = 0;
        if (header) {
            header.onmousedown = dragMouseDown;
        } else {
            elmnt.onmousedown = dragMouseDown;
        }

        function dragMouseDown(e) {
            e = e || window.event;
            e.preventDefault();
            pos3 = e.clientX;
            pos4 = e.clientY;
            document.onmouseup = closeDragElement;
            document.onmousemove = elementDrag;
        }

        function elementDrag(e) {
            e = e || window.event;
            e.preventDefault();
            pos1 = pos3 - e.clientX;
            pos2 = pos4 - e.clientY;
            pos3 = e.clientX;
            pos4 = e.clientY;
            elmnt.style.top = (elmnt.offsetTop - pos2) + "px";
            elmnt.style.left = (elmnt.offsetLeft - pos1) + "px";
        }

        function closeDragElement() {
            document.onmouseup = null;
            document.onmousemove = null;
        }
    }

    // Activer la logique de déplacement sur nos modales
    makeDraggable(logModalContent, logModalHeader);
    makeDraggable(chatModalContent, chatModalHeader);

    // Initialisation de l'application
    fetchAndRenderVersionInfo();
    startMonitoring();
});