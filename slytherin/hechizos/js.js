// Captura eventos de StreamElements antes de que cargue el módulo 3D (en el HTML).
window.__HZ = window.__HZ || { load: null, q: [] };
window.addEventListener('onWidgetLoad', (o) => { window.__HZ.load = o.detail; if (window.__HZ.onLoad) window.__HZ.onLoad(o.detail); });
window.addEventListener('onEventReceived', (o) => { if (window.__HZ.onEvent) window.__HZ.onEvent(o.detail); else window.__HZ.q.push(o.detail); });
