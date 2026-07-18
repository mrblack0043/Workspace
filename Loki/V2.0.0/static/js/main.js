// Main JavaScript for Loki Bot Dashboard

// Global variables
let socket = null;
let isConnected = false;
let reconnectAttempts = 0;
const maxReconnectAttempts = 5;

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    initializeSocket();
    initializeToastContainer();
    loadInitialStatus();
    
    // Add fade-in animation to main content
    document.body.classList.add('fade-in');
});

// Socket.IO initialization and event handlers
function initializeSocket() {
    try {
        socket = io();
        window.socket = socket; // Make socket available globally
        
        socket.on('connect', function() {
            console.log('Connected to server');
            isConnected = true;
            reconnectAttempts = 0;
            updateConnectionStatus(true);
            showToast('Connected to server', 'success');
        });
        
        socket.on('disconnect', function() {
            console.log('Disconnected from server');
            isConnected = false;
            updateConnectionStatus(false);
            showToast('Disconnected from server', 'warning');
            
            // Attempt to reconnect
            attemptReconnect();
        });
        
        socket.on('connect_error', function(error) {
            console.error('Connection error:', error);
            updateConnectionStatus(false);
            
            if (reconnectAttempts < maxReconnectAttempts) {
                attemptReconnect();
            } else {
                showToast('Unable to connect to server', 'error');
            }
        });
        
        socket.on('stats_update', function(data) {
            if (typeof updateDashboard === 'function') {
                updateDashboard(data);
            }
            updateStatusIndicator(data);
        });
        
        socket.on('status_update', function(data) {
            if (typeof updateDashboard === 'function') {
                updateDashboard(data);
            }
            updateStatusIndicator(data);
        });
        
        socket.on('log_update', function(data) {
            console.log('Log update:', data);
            // Handle log updates if on logs page
        });
        
    } catch (error) {
        console.error('Error initializing socket:', error);
        updateConnectionStatus(false);
    }
}

function attemptReconnect() {
    if (reconnectAttempts < maxReconnectAttempts) {
        reconnectAttempts++;
        console.log(`Attempting to reconnect... (${reconnectAttempts}/${maxReconnectAttempts})`);
        
        setTimeout(() => {
            if (socket) {
                socket.connect();
            }
        }, 2000 * reconnectAttempts); // Exponential backoff
    }
}

function updateConnectionStatus(connected) {
    const statusIndicator = document.getElementById('status-indicator');
    const statusText = document.getElementById('status-text');
    
    if (statusIndicator && statusText) {
        if (connected) {
            statusIndicator.className = 'fas fa-circle text-success me-1';
            statusText.textContent = 'Connected';
        } else {
            statusIndicator.className = 'fas fa-circle text-danger me-1';
            statusText.textContent = 'Disconnected';
        }
    }
}

function updateStatusIndicator(data) {
    const statusIndicator = document.getElementById('status-indicator');
    const statusText = document.getElementById('status-text');
    
    if (statusIndicator && statusText) {
        if (data.running) {
            statusIndicator.className = 'fas fa-circle text-success me-1';
            statusText.textContent = 'Bot Running';
        } else {
            statusIndicator.className = 'fas fa-circle text-warning me-1';
            statusText.textContent = 'Bot Stopped';
        }
    }
}

function loadInitialStatus() {
    fetch('/api/status')
        .then(response => response.json())
        .then(data => {
            if (typeof updateDashboard === 'function') {
                updateDashboard(data);
            }
            updateStatusIndicator(data);
        })
        .catch(error => {
            console.error('Error loading initial status:', error);
            showToast('Error loading status', 'error');
        });
}

// Toast notification system
function initializeToastContainer() {
    if (!document.getElementById('toast-container')) {
        const toastContainer = document.createElement('div');
        toastContainer.id = 'toast-container';
        toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        document.body.appendChild(toastContainer);
    }
}

function showToast(message, type = 'info', duration = 5000) {
    const toastContainer = document.getElementById('toast-container');
    if (!toastContainer) return;
    
    const toastId = 'toast-' + Date.now();
    const iconMap = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };
    
    const bgColorMap = {
        success: 'bg-success',
        error: 'bg-danger',
        warning: 'bg-warning',
        info: 'bg-info'
    };
    
    const icon = iconMap[type] || iconMap.info;
    const bgColor = bgColorMap[type] || bgColorMap.info;
    
    const toastHtml = `
        <div id="${toastId}" class="toast align-items-center text-white ${bgColor} border-0" role="alert" aria-live="assertive" aria-atomic="true">
            <div class="d-flex">
                <div class="toast-body">
                    <i class="fas ${icon} me-2"></i>
                    ${escapeHtml(message)}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
        </div>
    `;
    
    toastContainer.insertAdjacentHTML('beforeend', toastHtml);
    
    const toastElement = document.getElementById(toastId);
    const toast = new bootstrap.Toast(toastElement, {
        delay: duration
    });
    
    toast.show();
    
    // Remove the toast element after it's hidden
    toastElement.addEventListener('hidden.bs.toast', function() {
        toastElement.remove();
    });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Utility functions
function formatUptime(seconds) {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    
    if (hours > 0) {
        return `${hours}h ${minutes}m`;
    } else if (minutes > 0) {
        return `${minutes}m ${secs}s`;
    } else {
        return `${secs}s`;
    }
}

function formatDateTime(dateString) {
    if (!dateString || dateString === 'None') return 'Never';
    
    try {
        const date = new Date(dateString);
        return date.toLocaleString();
    } catch (error) {
        return 'Invalid date';
    }
}

function calculateSuccessRate(successful, failed) {
    const total = successful + failed;
    if (total === 0) return 0;
    return Math.round((successful / total) * 100);
}

// API helper functions
async function apiRequest(url, options = {}) {
    try {
        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('API request failed:', error);
        throw error;
    }
}

// Confirmation dialog
function confirmAction(message, callback) {
    if (confirm(message)) {
        callback();
    }
}

// Loading indicator
function showLoading(element) {
    if (element) {
        const originalContent = element.innerHTML;
        element.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Loading...';
        element.disabled = true;
        
        return function hideLoading() {
            element.innerHTML = originalContent;
            element.disabled = false;
        };
    }
}

// Error handling
function handleError(error, context = 'Operation') {
    console.error(`${context} failed:`, error);
    showToast(`${context} failed: ${error.message}`, 'error');
}

// Animation utilities
function animateValue(element, start, end, duration = 1000) {
    const startTime = performance.now();
    
    function updateValue(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        const easeOutQuart = 1 - Math.pow(1 - progress, 4);
        const current = Math.floor(start + (end - start) * easeOutQuart);
        
        element.textContent = current;
        
        if (progress < 1) {
            requestAnimationFrame(updateValue);
        }
    }
    
    requestAnimationFrame(updateValue);
}

function addPulseEffect(element) {
    element.style.animation = 'pulse 0.5s ease-in-out';
    setTimeout(() => {
        element.style.animation = '';
    }, 500);
}

// Keyboard shortcuts
document.addEventListener('keydown', function(event) {
    // Ctrl + R: Refresh page
    if (event.ctrlKey && event.key === 'r') {
        event.preventDefault();
        location.reload();
    }
    
    // Escape: Close any open modals or dropdowns
    if (event.key === 'Escape') {
        const modals = document.querySelectorAll('.modal.show');
        modals.forEach(modal => {
            const modalInstance = bootstrap.Modal.getInstance(modal);
            if (modalInstance) {
                modalInstance.hide();
            }
        });
    }
});

// Page visibility handling
document.addEventListener('visibilitychange', function() {
    if (document.hidden) {
        console.log('Page hidden');
    } else {
        console.log('Page visible');
        // Refresh data when page becomes visible
        loadInitialStatus();
    }
});

// Export functions for global use
window.showToast = showToast;
window.apiRequest = apiRequest;
window.formatUptime = formatUptime;
window.formatDateTime = formatDateTime;
window.calculateSuccessRate = calculateSuccessRate;
window.confirmAction = confirmAction;
window.showLoading = showLoading;
window.handleError = handleError;
window.animateValue = animateValue;
window.addPulseEffect = addPulseEffect;