// Loki Circuit Board Animations - Advanced HUD Interface Elements

class CircuitAnimationEngine {
    constructor() {
        this.canvas = null;
        this.ctx = null;
        this.circuits = [];
        this.particles = [];
        this.pulses = [];
        this.isRunning = false;
        this.frameId = null;
        
        // Animation settings
        this.settings = {
            circuitColor: '#00ff88',
            particleColor: '#88ffaa',
            pulseColor: '#00cc6a',
            gridSize: 50,
            particleCount: 20,
            pulseSpeed: 2,
            maxCircuits: 15
        };
        
        this.init();
    }
    
    init() {
        this.createCanvas();
        this.generateCircuitNetwork();
        this.generateParticles();
        this.setupEventListeners();
        this.start();
    }
    
    createCanvas() {
        // Create background canvas for circuit animations
        this.canvas = document.createElement('canvas');
        this.canvas.id = 'circuit-canvas';
        this.canvas.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            z-index: -1;
            pointer-events: none;
            opacity: 0.6;
        `;
        
        document.body.appendChild(this.canvas);
        this.ctx = this.canvas.getContext('2d');
        this.resizeCanvas();
    }
    
    resizeCanvas() {
        this.canvas.width = window.innerWidth;
        this.canvas.height = window.innerHeight;
        
        // Regenerate circuits on resize
        this.generateCircuitNetwork();
    }
    
    generateCircuitNetwork() {
        this.circuits = [];
        
        const cols = Math.ceil(this.canvas.width / this.settings.gridSize);
        const rows = Math.ceil(this.canvas.height / this.settings.gridSize);
        
        // Create grid-based circuit network
        for (let i = 0; i < this.settings.maxCircuits; i++) {
            const circuit = {
                nodes: [],
                connections: [],
                active: Math.random() > 0.7,
                pulseProgress: Math.random(),
                type: Math.random() > 0.5 ? 'horizontal' : 'vertical'
            };
            
            // Generate random circuit path
            const startX = Math.random() * cols;
            const startY = Math.random() * rows;
            const length = 3 + Math.random() * 5;
            
            for (let j = 0; j < length; j++) {
                let nodeX, nodeY;
                
                if (circuit.type === 'horizontal') {
                    nodeX = (startX + j) % cols;
                    nodeY = startY;
                } else {
                    nodeX = startX;
                    nodeY = (startY + j) % rows;
                }
                
                circuit.nodes.push({
                    x: nodeX * this.settings.gridSize,
                    y: nodeY * this.settings.gridSize,
                    connected: j < length - 1
                });
            }
            
            this.circuits.push(circuit);
        }
    }
    
    generateParticles() {
        this.particles = [];
        
        for (let i = 0; i < this.settings.particleCount; i++) {
            this.particles.push({
                x: Math.random() * this.canvas.width,
                y: Math.random() * this.canvas.height,
                vx: (Math.random() - 0.5) * 0.5,
                vy: (Math.random() - 0.5) * 0.5,
                size: 1 + Math.random() * 2,
                opacity: 0.3 + Math.random() * 0.7,
                pulse: Math.random() * Math.PI * 2
            });
        }
    }
    
    start() {
        if (this.isRunning) return;
        this.isRunning = true;
        this.animate();
    }
    
    stop() {
        if (!this.isRunning) return;
        this.isRunning = false;
        if (this.frameId) {
            cancelAnimationFrame(this.frameId);
        }
    }
    
    animate() {
        if (!this.isRunning) return;
        
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        this.updateAndDrawCircuits();
        this.updateAndDrawParticles();
        this.updateAndDrawPulses();
        
        this.frameId = requestAnimationFrame(() => this.animate());
    }
    
    updateAndDrawCircuits() {
        this.ctx.strokeStyle = this.settings.circuitColor;
        this.ctx.lineWidth = 1;
        this.ctx.globalAlpha = 0.4;
        
        this.circuits.forEach(circuit => {
            // Draw circuit nodes
            circuit.nodes.forEach((node, index) => {
                if (index < circuit.nodes.length - 1 && node.connected) {
                    const nextNode = circuit.nodes[index + 1];
                    
                    this.ctx.beginPath();
                    this.ctx.moveTo(node.x, node.y);
                    this.ctx.lineTo(nextNode.x, nextNode.y);
                    
                    if (circuit.active) {
                        const gradient = this.ctx.createLinearGradient(
                            node.x, node.y, nextNode.x, nextNode.y
                        );
                        gradient.addColorStop(0, this.settings.circuitColor);
                        gradient.addColorStop(0.5, this.settings.pulseColor);
                        gradient.addColorStop(1, this.settings.circuitColor);
                        this.ctx.strokeStyle = gradient;
                    } else {\n                        this.ctx.strokeStyle = this.settings.circuitColor;\n                    }\n                    \n                    this.ctx.stroke();\n                }\n                \n                // Draw circuit nodes\n                this.ctx.fillStyle = circuit.active ? this.settings.pulseColor : this.settings.circuitColor;\n                this.ctx.beginPath();\n                this.ctx.arc(node.x, node.y, 2, 0, Math.PI * 2);\n                this.ctx.fill();\n            });\n            \n            // Update pulse progress\n            if (circuit.active) {\n                circuit.pulseProgress += 0.02;\n                if (circuit.pulseProgress > 1) {\n                    circuit.pulseProgress = 0;\n                    circuit.active = Math.random() > 0.3;\n                }\n            } else {\n                if (Math.random() > 0.995) {\n                    circuit.active = true;\n                    circuit.pulseProgress = 0;\n                }\n            }\n        });\n        \n        this.ctx.globalAlpha = 1;\n    }\n    \n    updateAndDrawParticles() {\n        this.ctx.fillStyle = this.settings.particleColor;\n        \n        this.particles.forEach(particle => {\n            // Update position\n            particle.x += particle.vx;\n            particle.y += particle.vy;\n            \n            // Boundary wrapping\n            if (particle.x < 0) particle.x = this.canvas.width;\n            if (particle.x > this.canvas.width) particle.x = 0;\n            if (particle.y < 0) particle.y = this.canvas.height;\n            if (particle.y > this.canvas.height) particle.y = 0;\n            \n            // Update pulse\n            particle.pulse += 0.05;\n            \n            // Draw particle with pulsing effect\n            const pulseSize = particle.size + Math.sin(particle.pulse) * 0.5;\n            const pulseOpacity = particle.opacity + Math.sin(particle.pulse) * 0.2;\n            \n            this.ctx.globalAlpha = Math.max(0.1, pulseOpacity);\n            this.ctx.beginPath();\n            this.ctx.arc(particle.x, particle.y, pulseSize, 0, Math.PI * 2);\n            this.ctx.fill();\n        });\n        \n        this.ctx.globalAlpha = 1;\n    }\n    \n    updateAndDrawPulses() {\n        // Draw energy pulses along active circuits\n        this.circuits.forEach(circuit => {\n            if (!circuit.active || circuit.nodes.length < 2) return;\n            \n            const progress = circuit.pulseProgress;\n            const totalSegments = circuit.nodes.length - 1;\n            const currentSegment = Math.floor(progress * totalSegments);\n            const segmentProgress = (progress * totalSegments) - currentSegment;\n            \n            if (currentSegment < circuit.nodes.length - 1) {\n                const startNode = circuit.nodes[currentSegment];\n                const endNode = circuit.nodes[currentSegment + 1];\n                \n                const pulseX = startNode.x + (endNode.x - startNode.x) * segmentProgress;\n                const pulseY = startNode.y + (endNode.y - startNode.y) * segmentProgress;\n                \n                // Draw pulse\n                const gradient = this.ctx.createRadialGradient(\n                    pulseX, pulseY, 0,\n                    pulseX, pulseY, 10\n                );\n                gradient.addColorStop(0, this.settings.pulseColor);\n                gradient.addColorStop(0.5, this.settings.circuitColor + '80');\n                gradient.addColorStop(1, 'transparent');\n                \n                this.ctx.fillStyle = gradient;\n                this.ctx.beginPath();\n                this.ctx.arc(pulseX, pulseY, 8, 0, Math.PI * 2);\n                this.ctx.fill();\n            }\n        });\n    }\n    \n    setupEventListeners() {\n        window.addEventListener('resize', () => {\n            this.resizeCanvas();\n        });\n        \n        // Increase activity on user interaction\n        document.addEventListener('click', (e) => {\n            this.createClickPulse(e.clientX, e.clientY);\n        });\n        \n        // Respond to power button activation\n        document.addEventListener('loki-activated', () => {\n            this.activateAllCircuits();\n        });\n        \n        document.addEventListener('loki-deactivated', () => {\n            this.deactivateAllCircuits();\n        });\n    }\n    \n    createClickPulse(x, y) {\n        // Create expanding pulse effect at click location\n        const pulse = {\n            x: x,\n            y: y,\n            radius: 0,\n            maxRadius: 50,\n            opacity: 1,\n            speed: 2\n        };\n        \n        const animatePulse = () => {\n            pulse.radius += pulse.speed;\n            pulse.opacity = 1 - (pulse.radius / pulse.maxRadius);\n            \n            if (pulse.radius < pulse.maxRadius) {\n                // Draw pulse\n                this.ctx.save();\n                this.ctx.globalAlpha = pulse.opacity;\n                this.ctx.strokeStyle = this.settings.pulseColor;\n                this.ctx.lineWidth = 2;\n                this.ctx.beginPath();\n                this.ctx.arc(pulse.x, pulse.y, pulse.radius, 0, Math.PI * 2);\n                this.ctx.stroke();\n                this.ctx.restore();\n                \n                requestAnimationFrame(animatePulse);\n            }\n        };\n        \n        animatePulse();\n        \n        // Activate nearby circuits\n        this.circuits.forEach(circuit => {\n            circuit.nodes.forEach(node => {\n                const distance = Math.sqrt(\n                    Math.pow(node.x - x, 2) + Math.pow(node.y - y, 2)\n                );\n                \n                if (distance < 100) {\n                    circuit.active = true;\n                    circuit.pulseProgress = 0;\n                }\n            });\n        });\n    }\n    \n    activateAllCircuits() {\n        this.circuits.forEach(circuit => {\n            circuit.active = true;\n            circuit.pulseProgress = Math.random() * 0.5;\n        });\n        \n        // Increase particle movement\n        this.particles.forEach(particle => {\n            particle.vx *= 2;\n            particle.vy *= 2;\n        });\n    }\n    \n    deactivateAllCircuits() {\n        this.circuits.forEach(circuit => {\n            if (Math.random() > 0.3) {\n                circuit.active = false;\n            }\n        });\n        \n        // Normalize particle movement\n        this.particles.forEach(particle => {\n            particle.vx *= 0.5;\n            particle.vy *= 0.5;\n        });\n    }\n    \n    setIntensity(level) {\n        // Adjust animation intensity (0-1)\n        const baseParticleCount = 20;\n        const baseCircuitCount = 15;\n        \n        // Update particle count\n        const targetParticleCount = Math.floor(baseParticleCount * level);\n        while (this.particles.length < targetParticleCount) {\n            this.particles.push({\n                x: Math.random() * this.canvas.width,\n                y: Math.random() * this.canvas.height,\n                vx: (Math.random() - 0.5) * 0.5,\n                vy: (Math.random() - 0.5) * 0.5,\n                size: 1 + Math.random() * 2,\n                opacity: 0.3 + Math.random() * 0.7,\n                pulse: Math.random() * Math.PI * 2\n            });\n        }\n        \n        while (this.particles.length > targetParticleCount) {\n            this.particles.pop();\n        }\n        \n        // Update circuit activity\n        const activeCircuitCount = Math.floor(baseCircuitCount * level);\n        this.circuits.forEach((circuit, index) => {\n            if (index < activeCircuitCount) {\n                circuit.active = true;\n            } else {\n                circuit.active = Math.random() > 0.8;\n            }\n        });\n        \n        // Update opacity\n        this.canvas.style.opacity = 0.3 + (level * 0.5);\n    }\n}\n\n// HUD Interface Elements\nclass HUDInterface {\n    constructor() {\n        this.elements = new Map();\n        this.init();\n    }\n    \n    init() {\n        this.createHUDElements();\n        this.setupAnimations();\n    }\n    \n    createHUDElements() {\n        // Create corner HUD elements\n        this.createCornerElement('top-left', '🔋 POWER');\n        this.createCornerElement('top-right', '📡 SIGNAL');\n        this.createCornerElement('bottom-left', '⚡ STATUS');\n        this.createCornerElement('bottom-right', '🛡️ SECURITY');\n    }\n    \n    createCornerElement(position, label) {\n        const element = document.createElement('div');\n        element.className = `hud-element hud-${position}`;\n        element.innerHTML = `\n            <div class=\"hud-label\">${label}</div>\n            <div class=\"hud-indicator\"></div>\n        `;\n        \n        element.style.cssText = `\n            position: fixed;\n            ${this.getPositionStyle(position)}\n            background: rgba(0, 255, 136, 0.1);\n            border: 1px solid var(--loki-primary);\n            border-radius: 5px;\n            padding: 0.5rem;\n            font-family: 'Orbitron', monospace;\n            font-size: 0.7rem;\n            color: var(--loki-primary);\n            backdrop-filter: blur(10px);\n            z-index: 1000;\n            pointer-events: none;\n            opacity: 0;\n            transition: opacity 0.3s ease;\n        `;\n        \n        document.body.appendChild(element);\n        this.elements.set(position, element);\n    }\n    \n    getPositionStyle(position) {\n        switch (position) {\n            case 'top-left': return 'top: 20px; left: 20px;';\n            case 'top-right': return 'top: 20px; right: 20px;';\n            case 'bottom-left': return 'bottom: 20px; left: 20px;';\n            case 'bottom-right': return 'bottom: 20px; right: 20px;';\n            default: return '';\n        }\n    }\n    \n    setupAnimations() {\n        // Animate HUD elements in sequence\n        setTimeout(() => {\n            this.elements.forEach((element, position) => {\n                setTimeout(() => {\n                    element.style.opacity = '1';\n                    this.animateIndicator(element);\n                }, this.getAnimationDelay(position));\n            });\n        }, 1000);\n    }\n    \n    getAnimationDelay(position) {\n        const delays = {\n            'top-left': 0,\n            'top-right': 200,\n            'bottom-right': 400,\n            'bottom-left': 600\n        };\n        return delays[position] || 0;\n    }\n    \n    animateIndicator(element) {\n        const indicator = element.querySelector('.hud-indicator');\n        if (indicator) {\n            indicator.style.cssText = `\n                width: 10px;\n                height: 10px;\n                background: var(--loki-primary);\n                border-radius: 50%;\n                margin-top: 0.25rem;\n                animation: hudPulse 2s ease-in-out infinite;\n            `;\n        }\n    }\n    \n    show() {\n        this.elements.forEach(element => {\n            element.style.display = 'block';\n        });\n    }\n    \n    hide() {\n        this.elements.forEach(element => {\n            element.style.display = 'none';\n        });\n    }\n}\n\n// Add HUD pulse animation to CSS\nconst hudStyles = `\n    @keyframes hudPulse {\n        0%, 100% { \n            opacity: 1;\n            box-shadow: 0 0 5px var(--loki-primary);\n        }\n        50% { \n            opacity: 0.5;\n            box-shadow: 0 0 15px var(--loki-primary);\n        }\n    }\n    \n    .hud-element {\n        user-select: none;\n    }\n    \n    .hud-label {\n        font-weight: 600;\n        text-shadow: 0 0 5px currentColor;\n    }\n`;\n\nconst hudStyleSheet = document.createElement('style');\nhudStyleSheet.textContent = hudStyles;\ndocument.head.appendChild(hudStyleSheet);\n\n// Initialize when DOM is ready\ndocument.addEventListener('DOMContentLoaded', () => {\n    // Initialize circuit animations\n    window.circuitEngine = new CircuitAnimationEngine();\n    \n    // Initialize HUD interface\n    window.hudInterface = new HUDInterface();\n    \n    // Listen for Loki events\n    if (window.LokiInterface) {\n        const originalActivate = window.LokiInterface.activateLoki;\n        const originalDeactivate = window.LokiInterface.deactivateLoki;\n        \n        window.LokiInterface.activateLoki = function() {\n            originalActivate.call(this);\n            document.dispatchEvent(new CustomEvent('loki-activated'));\n            if (window.circuitEngine) {\n                window.circuitEngine.setIntensity(1);\n            }\n        };\n        \n        window.LokiInterface.deactivateLoki = function() {\n            originalDeactivate.call(this);\n            document.dispatchEvent(new CustomEvent('loki-deactivated'));\n            if (window.circuitEngine) {\n                window.circuitEngine.setIntensity(0.3);\n            }\n        };\n    }\n});\n\n// Export for global access\nwindow.CircuitAnimationEngine = CircuitAnimationEngine;\nwindow.HUDInterface = HUDInterface;"
</invoke>