// Loki Mobile Enhanced JavaScript - Futuristic Interface with Real-time Updates

// Global Loki Interface Manager
class LokiInterface {
    constructor() {
        this.isActive = false;
        this.socket = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.features = {
            messageSaver: false,
            deletionGuard: false,
            lastSeenReveal: false
        };
        
        // Initialize when DOM is ready
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => this.init());
        } else {
            this.init();
        }
    }
    
    init() {
        this.createLokiInterface();
        this.initializeWebSocket();
        this.setupEventListeners();
        this.startCircuitAnimations();
        this.loadInitialStatus();
        
        console.log('🔥 Loki Interface Initialized');
    }
    
    createLokiInterface() {
        // Add mobile detection
        this.isMobile = window.innerWidth <= 768;
        
        // Add Loki-specific elements if not already present
        this.addPowerButton();
        this.addFeatureLights();
        this.addStatusIndicators();
    }
    
    addPowerButton() {
        const controlPanel = document.querySelector('.card-body');
        if (controlPanel && !document.querySelector('.power-button')) {
            const powerButtonHtml = `
                <div class="text-center mb-4">
                    <div class="power-button" id="loki-power-button">
                        <div class="power-ring"></div>
                    </div>
                    <h5 class="mt-3 text-glow">LOKI CONTROL</h5>
                </div>
            `;
            controlPanel.insertAdjacentHTML('afterbegin', powerButtonHtml);
        }
    }
    
    addFeatureLights() {
        const controlPanel = document.querySelector('.card-body');
        if (controlPanel && !document.querySelector('.feature-lights')) {
            const lightsHtml = `
                <div class="feature-lights">
                    <div class="feature-light" data-icon="💾" data-feature="messageSaver" title="Message Saver">
                        <div class="feature-label">SAVER</div>
                    </div>
                    <div class="feature-light" data-icon="🛡️" data-feature="deletionGuard" title="Deletion Guard">
                        <div class="feature-label">GUARD</div>
                    </div>
                    <div class="feature-light" data-icon="👁️" data-feature="lastSeenReveal" title="Last Seen Reveal">
                        <div class="feature-label">REVEAL</div>
                    </div>
                </div>
            `;
            controlPanel.insertAdjacentHTML('beforeend', lightsHtml);
        }
    }
    
    addStatusIndicators() {
        // Add Loki-style status indicators to navbar
        const statusText = document.getElementById('status-text');
        if (statusText) {
            statusText.innerHTML = '<span class="status-indicator online"></span>LOKI ACTIVE';
        }
    }
    
    initializeWebSocket() {
        try {
            this.socket = io();
            
            this.socket.on('connect', () => {
                console.log('🔗 Connected to Loki Command Center');
                this.reconnectAttempts = 0;
                this.updateConnectionStatus(true);
                this.showLokiNotification('Connected to Command Center', 'success');
            });
            
            this.socket.on('disconnect', () => {
                console.log('🔌 Disconnected from Command Center');
                this.updateConnectionStatus(false);
                this.showLokiNotification('Command Center Offline', 'warning');
                this.attemptReconnect();
            });
            
            this.socket.on('stats_update', (data) => {
                this.updateInterface(data);
                this.updateFeatureLights(data);
            });
            
            this.socket.on('loki_activity', (data) => {
                this.handleLokiActivity(data);
            });
            
        } catch (error) {
            console.error('❌ WebSocket initialization failed:', error);
            this.updateConnectionStatus(false);
        }
    }
    
    setupEventListeners() {
        // Power button control
        const powerButton = document.getElementById('loki-power-button');
        if (powerButton) {
            powerButton.addEventListener('click', () => this.togglePower());
        }
        
        // Feature lights interaction
        document.querySelectorAll('.feature-light').forEach(light => {
            light.addEventListener('click', (e) => {
                const feature = e.target.dataset.feature;
                if (feature) {
                    this.toggleFeature(feature);
                }
            });
        });
        
        // Enhanced button interactions
        this.setupEnhancedButtons();
        
        // Mobile-specific interactions
        this.setupMobileInteractions();
    }
    
    setupEnhancedButtons() {
        // Override existing button handlers with Loki effects
        const startBtn = document.getElementById('start-btn');
        const stopBtn = document.getElementById('stop-btn');
        const restartBtn = document.getElementById('restart-btn');
        
        if (startBtn) {
            startBtn.addEventListener('click', () => {
                this.activateLoki();
            });
        }
        
        if (stopBtn) {
            stopBtn.addEventListener('click', () => {
                this.deactivateLoki();
            });
        }
        
        if (restartBtn) {
            restartBtn.addEventListener('click', () => {
                this.restartLoki();
            });
        }
    }
    
    setupMobileInteractions() {
        // Touch gestures for mobile
        let touchStartY = 0;
        
        document.addEventListener('touchstart', (e) => {
            touchStartY = e.touches[0].clientY;
        });
        
        document.addEventListener('touchend', (e) => {
            const touchEndY = e.changedTouches[0].clientY;
            const diff = touchStartY - touchEndY;
            
            // Pull to refresh gesture
            if (diff < -100 && window.scrollY === 0) {
                this.refreshLokiStatus();
            }
        });
        
        // Device orientation changes
        window.addEventListener('orientationchange', () => {
            setTimeout(() => this.adjustForOrientation(), 500);
        });
    }
    
    togglePower() {
        const powerButton = document.getElementById('loki-power-button');
        
        if (!this.isActive) {
            this.activateLoki();
        } else {
            this.deactivateLoki();
        }
    }
    
    activateLoki() {
        this.isActive = true;
        this.playActivationAnimation();
        
        // Send start command
        fetch('/api/start', { method: 'POST' })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    this.showLokiNotification('Loki Activated', 'success');
                    this.updatePowerButton(true);
                    this.activateAllFeatures();
                } else {
                    this.showLokiNotification(data.message, 'error');
                    this.isActive = false;
                }
            })
            .catch(error => {
                this.showLokiNotification('Activation Failed', 'error');
                this.isActive = false;
            });
    }
    
    deactivateLoki() {
        this.isActive = false;
        this.playDeactivationAnimation();
        
        // Send stop command
        fetch('/api/stop', { method: 'POST' })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    this.showLokiNotification('Loki Deactivated', 'warning');
                    this.updatePowerButton(false);
                    this.deactivateAllFeatures();
                } else {
                    this.showLokiNotification(data.message, 'error');
                }
            });
    }
    
    restartLoki() {
        this.playRestartAnimation();
        this.showLokiNotification('Restarting Loki...', 'info');
        
        // Stop then start
        fetch('/api/stop', { method: 'POST' })
            .then(() => {
                setTimeout(() => {
                    fetch('/api/start', { method: 'POST' })
                        .then(response => response.json())
                        .then(data => {
                            if (data.success) {
                                this.showLokiNotification('Loki Restarted', 'success');
                            }
                        });
                }, 2000);
            });
    }
    
    playActivationAnimation() {
        const powerButton = document.getElementById('loki-power-button');
        if (!powerButton) return;
        
        // Power button activation
        powerButton.classList.add('active');
        
        // Circuit wave animation
        this.createCircuitWave();
        
        // Feature lights sequential activation
        setTimeout(() => this.sequentialLightActivation(), 500);
    }
    
    playDeactivationAnimation() {
        const powerButton = document.getElementById('loki-power-button');
        if (!powerButton) return;
        
        powerButton.classList.remove('active');
        
        // Reverse circuit animation
        this.createReverseCircuitWave();
        
        // Feature lights sequential deactivation
        this.sequentialLightDeactivation();
    }
    
    playRestartAnimation() {
        // Dramatic restart effect
        document.body.style.animation = 'restart-flash 0.3s ease-in-out';
        setTimeout(() => {
            document.body.style.animation = '';
        }, 300);
    }
    
    createCircuitWave() {
        const wave = document.createElement('div');
        wave.className = 'circuit-wave';
        wave.style.cssText = `
            position: absolute;
            width: 2px;
            height: 2px;
            background: var(--loki-primary);
            border-radius: 50%;
            box-shadow: 0 0 20px var(--loki-primary);
            z-index: 1000;
            pointer-events: none;
        `;
        
        const powerButton = document.getElementById('loki-power-button');
        if (powerButton) {
            const rect = powerButton.getBoundingClientRect();
            const startX = rect.left + rect.width / 2;
            const startY = rect.top + rect.height / 2;
            
            wave.style.left = startX + 'px';
            wave.style.top = startY + 'px';
            
            document.body.appendChild(wave);
            
            // Animate to feature lights
            this.animateWaveToLights(wave, startX, startY);
        }
    }
    
    animateWaveToLights(wave, startX, startY) {
        const lights = document.querySelectorAll('.feature-light');
        
        lights.forEach((light, index) => {
            setTimeout(() => {
                const rect = light.getBoundingClientRect();
                const endX = rect.left + rect.width / 2;
                const endY = rect.top + rect.height / 2;
                
                const cloneWave = wave.cloneNode(true);
                document.body.appendChild(cloneWave);
                
                cloneWave.animate([
                    { 
                        left: startX + 'px', 
                        top: startY + 'px',
                        opacity: 1 
                    },
                    { 
                        left: endX + 'px', 
                        top: endY + 'px',
                        opacity: 0 
                    }
                ], {
                    duration: 800,
                    easing: 'cubic-bezier(0.4, 0, 0.2, 1)'
                }).onfinish = () => {
                    cloneWave.remove();
                    light.classList.add('active');
                };
            }, index * 200);
        });
        
        setTimeout(() => wave.remove(), 100);
    }
    
    sequentialLightActivation() {
        const lights = document.querySelectorAll('.feature-light');
        
        lights.forEach((light, index) => {
            setTimeout(() => {
                light.classList.add('active');
                const feature = light.dataset.feature;
                if (feature) {
                    this.features[feature] = true;
                }
            }, index * 300);
        });
    }
    
    sequentialLightDeactivation() {
        const lights = document.querySelectorAll('.feature-light');
        
        lights.forEach((light, index) => {
            setTimeout(() => {
                light.classList.remove('active');
                const feature = light.dataset.feature;
                if (feature) {
                    this.features[feature] = false;
                }
            }, index * 100);
        });
    }
    
    startCircuitAnimations() {
        // Continuous background circuit animations
        setInterval(() => {
            this.createRandomCircuitSpark();
        }, 3000);
        
        // Breathing effect for inactive elements
        this.startBreathingEffect();
    }
    
    createRandomCircuitSpark() {
        if (!this.isActive) return;
        
        const spark = document.createElement('div');
        spark.className = 'circuit-spark';
        spark.style.cssText = `
            position: fixed;
            width: 1px;
            height: 1px;
            background: var(--loki-circuit);
            box-shadow: 0 0 10px var(--loki-circuit);
            z-index: 999;
            pointer-events: none;
        `;
        
        const x = Math.random() * window.innerWidth;
        const y = Math.random() * window.innerHeight;
        
        spark.style.left = x + 'px';
        spark.style.top = y + 'px';
        
        document.body.appendChild(spark);
        
        spark.animate([
            { opacity: 0, transform: 'scale(0)' },
            { opacity: 1, transform: 'scale(1)' },
            { opacity: 0, transform: 'scale(0)' }
        ], {
            duration: 1000,
            easing: 'ease-in-out'
        }).onfinish = () => spark.remove();
    }
    
    updateInterface(data) {
        // Update statistics with Loki styling
        const stats = data.stats || {};
        
        this.animateCounter('media-processed', stats.media_processed || 0);
        this.animateCounter('successful-uploads', stats.successful_uploads || 0);
        this.animateCounter('failed-uploads', stats.failed_uploads || 0);
        this.animateCounter('errors-count', stats.errors_count || 0);
        
        // Update power button state
        if (data.running !== this.isActive) {
            this.isActive = data.running;
            this.updatePowerButton(this.isActive);
        }
    }
    
    animateCounter(elementId, targetValue) {
        const element = document.getElementById(elementId);
        if (!element) return;
        
        const currentValue = parseInt(element.textContent) || 0;
        const increment = targetValue > currentValue ? 1 : -1;
        const duration = Math.abs(targetValue - currentValue) * 50;
        
        if (currentValue !== targetValue) {
            element.style.animation = 'pulse 0.3s ease-in-out';
            
            const counter = setInterval(() => {
                const current = parseInt(element.textContent) || 0;
                if (current === targetValue) {
                    clearInterval(counter);
                    element.style.animation = '';
                } else {
                    element.textContent = current + increment;
                }
            }, duration / Math.abs(targetValue - currentValue));
        }
    }
    
    updatePowerButton(isActive) {
        const powerButton = document.getElementById('loki-power-button');
        if (!powerButton) return;
        
        if (isActive) {
            powerButton.classList.add('active');
        } else {
            powerButton.classList.remove('active');
        }
    }
    
    showLokiNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `loki-notification loki-notification-${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <span class="notification-icon">⚡</span>
                <span class="notification-message">${message}</span>
            </div>
        `;
        
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: rgba(10, 15, 10, 0.95);
            border: 2px solid var(--loki-primary);
            border-radius: 10px;
            padding: 1rem;
            color: var(--loki-primary);
            font-family: 'Orbitron', monospace;
            z-index: 9999;
            backdrop-filter: blur(10px);
            box-shadow: 0 0 20px rgba(0, 255, 136, 0.5);
            transform: translateX(100%);
            transition: transform 0.3s ease;
        `;
        
        document.body.appendChild(notification);
        
        // Animate in
        setTimeout(() => {
            notification.style.transform = 'translateX(0)';
        }, 10);
        
        // Animate out
        setTimeout(() => {
            notification.style.transform = 'translateX(100%)';
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    }
    
    // Additional utility methods
    refreshLokiStatus() {
        this.showLokiNotification('Refreshing Status...', 'info');
        
        fetch('/api/status')
            .then(response => response.json())
            .then(data => {
                this.updateInterface(data);
                this.showLokiNotification('Status Updated', 'success');
            })
            .catch(error => {
                this.showLokiNotification('Refresh Failed', 'error');
            });
    }
    
    adjustForOrientation() {
        const isLandscape = window.innerWidth > window.innerHeight;
        document.body.classList.toggle('landscape', isLandscape);
        
        // Adjust power button size for orientation
        const powerButton = document.getElementById('loki-power-button');
        if (powerButton) {
            if (isLandscape && this.isMobile) {
                powerButton.style.transform = 'scale(0.8)';
            } else {
                powerButton.style.transform = 'scale(1)';
            }
        }
    }
    
    // Feature-specific methods
    toggleFeature(featureName) {
        this.features[featureName] = !this.features[featureName];
        const light = document.querySelector(`[data-feature="${featureName}"]`);
        
        if (light) {
            light.classList.toggle('active', this.features[featureName]);
            
            const status = this.features[featureName] ? 'Enabled' : 'Disabled';
            this.showLokiNotification(`${featureName} ${status}`, 'info');
        }
    }
    
    activateAllFeatures() {
        Object.keys(this.features).forEach(feature => {
            this.features[feature] = true;
        });
    }
    
    deactivateAllFeatures() {
        Object.keys(this.features).forEach(feature => {
            this.features[feature] = false;
        });
    }
}

// Additional CSS for animations (injected via JavaScript)
const additionalStyles = `
    @keyframes restart-flash {
        0%, 100% { filter: brightness(1); }
        50% { filter: brightness(0.3); }
    }
    
    .circuit-wave, .circuit-spark {
        animation: circuitGlow 0.5s ease-in-out infinite alternate;
    }
    
    @keyframes circuitGlow {
        0% { box-shadow: 0 0 10px currentColor; }
        100% { box-shadow: 0 0 20px currentColor, 0 0 30px currentColor; }
    }
    
    .landscape .power-button {
        transition: transform 0.3s ease;
    }
    
    .notification-content {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    
    .notification-icon {
        animation: rotate 1s linear infinite;
    }
`;

// Inject additional styles
const styleSheet = document.createElement('style');
styleSheet.textContent = additionalStyles;
document.head.appendChild(styleSheet);

// Initialize Loki Interface
window.LokiInterface = new LokiInterface();

// Override global functions to integrate with Loki
if (typeof window.updateDashboard === 'function') {
    const originalUpdate = window.updateDashboard;
    window.updateDashboard = function(data) {
        originalUpdate.call(this, data);
        if (window.LokiInterface) {
            window.LokiInterface.updateInterface(data);
        }
    };
}

// Export for global use
window.lokiInterface = window.LokiInterface;