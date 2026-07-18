// Loki PWA Service Worker - Advanced Caching and Offline Support

const CACHE_NAME = 'loki-v2.0.0';
const DYNAMIC_CACHE_NAME = 'loki-dynamic-v2.0.0';

// Files to cache for offline functionality
const STATIC_ASSETS = [
    '/',
    '/mobile',
    '/mobile/config',
    '/mobile/logs',
    '/static/css/loki-mobile.css',
    '/static/css/style.css',
    '/static/js/main.js',
    '/static/js/loki-mobile.js',
    '/static/manifest.json',
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css',
    'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css',
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js',
    'https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.7.2/socket.io.js',
    'https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;600;700&display=swap'
];

// Network-first resources (always try network first)
const NETWORK_FIRST = [
    '/api/',
    '/socket.io/'
];

// Cache-first resources (serve from cache if available)
const CACHE_FIRST = [
    '/static/',
    'https://cdn.jsdelivr.net/',
    'https://cdnjs.cloudflare.com/',
    'https://fonts.googleapis.com/',
    'https://fonts.gstatic.com/'
];

// Install event - cache static assets
self.addEventListener('install', event => {
    console.log('🚀 Loki Service Worker installing...');
    
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then(cache => {
                console.log('📦 Caching Loki assets...');
                return cache.addAll(STATIC_ASSETS);
            })
            .then(() => {
                console.log('✅ Loki assets cached successfully');
                return self.skipWaiting();
            })
            .catch(error => {
                console.error('❌ Failed to cache assets:', error);
            })
    );
});

// Activate event - clean up old caches
self.addEventListener('activate', event => {
    console.log('⚡ Loki Service Worker activating...');
    
    event.waitUntil(
        caches.keys()
            .then(cacheNames => {
                return Promise.all(
                    cacheNames.map(cacheName => {
                        if (cacheName !== CACHE_NAME && cacheName !== DYNAMIC_CACHE_NAME) {
                            console.log('🗑️ Deleting old cache:', cacheName);
                            return caches.delete(cacheName);
                        }
                    })
                );
            })
            .then(() => {
                console.log('✅ Loki Service Worker activated');
                return self.clients.claim();
            })
    );
});

// Fetch event - handle network requests with caching strategies
self.addEventListener('fetch', event => {
    const { request } = event;
    const url = new URL(request.url);
    
    // Skip non-GET requests and chrome-extension requests
    if (request.method !== 'GET' || url.protocol === 'chrome-extension:') {
        return;
    }
    
    // Determine caching strategy based on URL
    if (isNetworkFirst(request.url)) {
        event.respondWith(networkFirstStrategy(request));
    } else if (isCacheFirst(request.url)) {
        event.respondWith(cacheFirstStrategy(request));
    } else {
        event.respondWith(staleWhileRevalidateStrategy(request));
    }
});

// Network-first strategy (for API calls and real-time data)
function networkFirstStrategy(request) {
    return fetch(request)
        .then(response => {
            // If network succeeds, cache the response for dynamic content
            if (response.status === 200) {
                const responseClone = response.clone();
                caches.open(DYNAMIC_CACHE_NAME)
                    .then(cache => cache.put(request, responseClone))
                    .catch(error => console.warn('Failed to cache dynamic content:', error));
            }
            return response;
        })
        .catch(error => {
            console.log('📡 Network failed, trying cache:', request.url);
            // If network fails, try to serve from cache
            return caches.match(request)
                .then(cachedResponse => {
                    if (cachedResponse) {
                        // Add offline indicator to cached API responses
                        if (request.url.includes('/api/')) {
                            return addOfflineHeader(cachedResponse);
                        }
                        return cachedResponse;
                    }
                    // If no cache available, return offline page for navigation requests
                    if (request.destination === 'document') {
                        return caches.match('/mobile/offline') || createOfflinePage();
                    }
                    throw error;
                });
        });
}

// Cache-first strategy (for static assets)
function cacheFirstStrategy(request) {
    return caches.match(request)
        .then(cachedResponse => {
            if (cachedResponse) {
                // Serve from cache immediately
                return cachedResponse;
            }
            // If not in cache, fetch from network and cache
            return fetch(request)
                .then(response => {
                    if (response.status === 200) {
                        const responseClone = response.clone();
                        caches.open(CACHE_NAME)
                            .then(cache => cache.put(request, responseClone));
                    }
                    return response;
                })
                .catch(error => {
                    console.warn('Failed to fetch asset:', request.url, error);
                    throw error;
                });
        });
}

// Stale-while-revalidate strategy (for regular pages)
function staleWhileRevalidateStrategy(request) {
    return caches.match(request)
        .then(cachedResponse => {
            // Fetch from network in the background
            const fetchPromise = fetch(request)
                .then(response => {
                    if (response.status === 200) {
                        const responseClone = response.clone();
                        caches.open(DYNAMIC_CACHE_NAME)
                            .then(cache => cache.put(request, responseClone));
                    }
                    return response;
                })
                .catch(error => {
                    console.warn('Background fetch failed:', request.url, error);
                });
            
            // Return cached version immediately if available, otherwise wait for network
            return cachedResponse || fetchPromise;
        });
}

// Helper functions
function isNetworkFirst(url) {
    return NETWORK_FIRST.some(pattern => url.includes(pattern));
}

function isCacheFirst(url) {
    return CACHE_FIRST.some(pattern => url.includes(pattern));
}

function addOfflineHeader(response) {
    const headers = new Headers(response.headers);
    headers.append('X-Loki-Offline', 'true');
    
    return new Response(response.body, {
        status: response.status,
        statusText: response.statusText,
        headers: headers
    });
}

function createOfflinePage() {
    const offlineHtml = `
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Loki Offline</title>
            <style>
                body {
                    background: #0a0f0a;
                    color: #00ff88;
                    font-family: 'Orbitron', monospace;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    min-height: 100vh;
                    margin: 0;
                    text-align: center;
                }
                .offline-container {
                    max-width: 400px;
                    padding: 2rem;
                }
                .offline-icon {
                    font-size: 4rem;
                    margin-bottom: 1rem;
                    animation: pulse 2s infinite;
                }
                @keyframes pulse {
                    0%, 100% { opacity: 1; }
                    50% { opacity: 0.5; }
                }
                h1 { color: #00ff88; margin-bottom: 1rem; }
                p { color: #88ffaa; line-height: 1.6; }
                .retry-btn {
                    background: linear-gradient(135deg, #00ff88, #00cc6a);
                    color: #0a0f0a;
                    border: none;
                    padding: 0.75rem 1.5rem;
                    border-radius: 25px;
                    font-weight: 600;
                    margin-top: 1rem;
                    cursor: pointer;
                    transition: all 0.3s ease;
                }
                .retry-btn:hover {
                    transform: translateY(-2px);
                    box-shadow: 0 8px 25px rgba(0, 255, 136, 0.4);
                }
            </style>
        </head>
        <body>
            <div class="offline-container">
                <div class="offline-icon">🔌</div>
                <h1>Loki Offline</h1>
                <p>Connection to the command center has been lost. Some features may be limited.</p>
                <p>Cached data is available for viewing.</p>
                <button class="retry-btn" onclick="location.reload()">
                    ⚡ Retry Connection
                </button>
            </div>
        </body>
        </html>
    `;
    
    return new Response(offlineHtml, {
        status: 200,
        headers: { 'Content-Type': 'text/html' }
    });
}

// Background sync for failed requests
self.addEventListener('sync', event => {
    if (event.tag === 'loki-background-sync') {
        console.log('🔄 Performing background sync...');
        event.waitUntil(performBackgroundSync());
    }
});

function performBackgroundSync() {
    // Retry failed requests stored in IndexedDB
    return new Promise((resolve) => {
        // Implementation for background sync would go here
        console.log('📡 Background sync completed');
        resolve();
    });
}

// Push notification handler
self.addEventListener('push', event => {
    if (event.data) {
        const data = event.data.json();
        console.log('🔔 Push notification received:', data);
        
        const options = {
            body: data.body || 'Loki notification',
            icon: '/static/icons/icon-192x192.png',
            badge: '/static/icons/badge-72x72.png',
            vibrate: [200, 100, 200],
            data: data.data || {},
            actions: [
                {
                    action: 'open',
                    title: 'Open Loki',
                    icon: '/static/icons/action-open.png'
                },
                {
                    action: 'dismiss',
                    title: 'Dismiss',
                    icon: '/static/icons/action-dismiss.png'
                }
            ],
            tag: 'loki-notification',
            renotify: true,
            requireInteraction: false,
            silent: false
        };
        
        event.waitUntil(
            self.registration.showNotification(data.title || 'Loki', options)
        );
    }
});

// Notification click handler
self.addEventListener('notificationclick', event => {
    console.log('🔔 Notification clicked:', event.notification.tag);
    
    event.notification.close();
    
    if (event.action === 'open' || !event.action) {
        event.waitUntil(
            clients.matchAll({ type: 'window' })
                .then(clientList => {
                    // If Loki is already open, focus it
                    for (let client of clientList) {
                        if (client.url.includes('/mobile') && 'focus' in client) {
                            return client.focus();
                        }
                    }
                    // Otherwise, open a new window
                    if (clients.openWindow) {
                        return clients.openWindow('/mobile');
                    }
                })
        );
    }
});

// Message handler for communication with main app
self.addEventListener('message', event => {
    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
    
    if (event.data && event.data.type === 'GET_CACHE_STATUS') {
        caches.keys().then(cacheNames => {
            event.ports[0].postMessage({
                type: 'CACHE_STATUS',
                caches: cacheNames,
                version: CACHE_NAME
            });
        });
    }
});

console.log('⚡ Loki Service Worker loaded successfully');