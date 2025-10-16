document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('launch-form');
    const tableBody = document.getElementById('servers-table-body');
    const errorMessage = document.getElementById('error-message');

    const cpuProgress = document.getElementById('cpu-progress');
    const ramProgress = document.getElementById('ram-progress');
    const ramDetails = document.getElementById('ram-details');
    const gpuStatsContainer = document.getElementById('gpu-stats-container');
    const refreshIntervalDisplay = document.getElementById('refresh-interval-display');
    const decreaseIntervalBtn = document.getElementById('decrease-interval');
    const increaseIntervalBtn = document.getElementById('increase-interval');

    const logModalOverlay = document.getElementById('log-modal-overlay');
    const logModalTitle = document.getElementById('log-modal-title');
    const logContentArea = document.getElementById('log-content-area').querySelector('code');
    const closeModalBtn = document.getElementById('close-modal-btn');

    const API_BASE_URL = '/api';

    let refreshInterval = 2000;
    const MIN_INTERVAL = 600;
    const MAX_INTERVAL = 3000;
    const INTERVAL_STEP = 200;
    let monitoringIntervalId = null;

    const fetchAndRenderServers = async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/servers`);
            if (!response.ok) {
                throw new Error('Failed to fetch server list.');
            }
            const servers = await response.json();

            tableBody.innerHTML = '';

            if (servers.length === 0) {
                tableBody.innerHTML = '<tr><td colspan="7" style="text-align:center;">No servers are currently managed.</td></tr>';
            } else {
                servers.forEach(server => {
                    const row = document.createElement('tr');
                    // FIX: The logs button should always be enabled to allow post-mortem analysis.
                    row.innerHTML = `
                        <td>${server.model}</td>
                        <td>${server.port}</td>
                        <td>${server.gpu_id}</td>
                        <td>${(server.gpu_memory_utilization * 100).toFixed(0)}%</td>
                        <td>${server.pid || 'N/A'}</td>
                        <td><span class="status-${server.status}">${server.status}</span></td>
                        <td>
                            <button class="action-button logs-btn" data-port="${server.port}">Logs</button>
                            <button class="action-button delete-btn" data-port="${server.port}">Delete</button>
                        </td>
                    `;
                    tableBody.appendChild(row);
                });
            }
        } catch (error) {
            errorMessage.textContent = error.message;
        }
    };

    const fetchAndRenderSystemStats = async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/system/stats`);
            if (!response.ok) {
                console.error("Failed to fetch system stats.");
                return;
            }
            const stats = await response.json();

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
                        <div class="progress-bar-container" title="GPU Load">
                            <div class="progress-bar" style="width: ${gpu.load}%; background-color: #28a745;">${gpu.load.toFixed(1)}%</div>
                        </div>
                        <div class="progress-bar-container" title="VRAM Usage">
                            <div class="progress-bar" style="width: ${gpu.vram_used_percent}%;">${gpu.vram_used_percent.toFixed(1)}%</div>
                        </div>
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

    const updateAllData = () => {
        fetchAndRenderSystemStats();
        fetchAndRenderServers();
    };

    const startMonitoring = () => {
        if (monitoringIntervalId) {
            clearInterval(monitoringIntervalId);
        }
        updateAllData();
        monitoringIntervalId = setInterval(updateAllData, refreshInterval);
        refreshIntervalDisplay.textContent = `${(refreshInterval / 1000).toFixed(1)}s`;
    };

    decreaseIntervalBtn.addEventListener('click', () => {
        if (refreshInterval > MIN_INTERVAL) {
            refreshInterval -= INTERVAL_STEP;
            startMonitoring();
        }
    });

    increaseIntervalBtn.addEventListener('click', () => {
        if (refreshInterval < MAX_INTERVAL) {
            refreshInterval += INTERVAL_STEP;
            startMonitoring();
        }
    });

    const handleShowLogs = async (port) => {
        logModalTitle.textContent = `Server Logs (Port: ${port})`;
        logContentArea.textContent = 'Loading logs...';
        logModalOverlay.style.display = 'flex';

        try {
            const response = await fetch(`${API_BASE_URL}/servers/${port}/logs`);
            if (!response.ok) {
                throw new Error('Failed to fetch logs from the server.');
            }
            const logs = await response.json();

            if (logs.length > 0) {
                logContentArea.textContent = logs.join('\n');
            } else {
                logContentArea.textContent = 'No logs have been captured for this server yet. It might still be initializing.';
            }

            const modalBody = logModalOverlay.querySelector('.modal-body');
            modalBody.scrollTop = modalBody.scrollHeight;

        } catch (error) {
            logContentArea.textContent = `Error: ${error.message}`;
        }
    };

    const handleDeleteServer = async (port) => {
        if (!confirm(`Are you sure you want to stop the server on port ${port}?`)) {
            return;
        }
        try {
            const response = await fetch(`${API_BASE_URL}/servers/${port}`, {
                method: 'DELETE',
            });
            if (!response.ok && response.status !== 204) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Failed to delete server.');
            }
            fetchAndRenderServers();
        } catch (error) {
            errorMessage.textContent = error.message;
        }
    };

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        errorMessage.textContent = '';

        const formData = new FormData(form);
        const serverConfig = {
            model: formData.get('model'),
            port: parseInt(formData.get('port')),
            gpu_id: parseInt(formData.get('gpu_id')),
            gpu_memory_utilization: parseFloat(formData.get('gpu_memory_utilization')),
        };

        try {
            const response = await fetch(`${API_BASE_URL}/servers`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(serverConfig),
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Failed to launch server.');
            }

            form.reset();
            fetchAndRenderServers();
        } catch (error) {
            errorMessage.textContent = error.message;
        }
    });

    tableBody.addEventListener('click', (e) => {
        const targetButton = e.target.closest('button');
        if (targetButton) {
            const port = targetButton.getAttribute('data-port');
            if (targetButton.classList.contains('delete-btn')) {
                handleDeleteServer(port);
            }
            if (targetButton.classList.contains('logs-btn')) {
                handleShowLogs(port);
            }
        }
    });

    closeModalBtn.addEventListener('click', () => {
        logModalOverlay.style.display = 'none';
    });

    window.addEventListener('click', (e) => {
        if (e.target === logModalOverlay) {
            logModalOverlay.style.display = 'none';
        }
    });

    startMonitoring();
});