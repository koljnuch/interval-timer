// При ЛЮБОМ обновлении файлов (в т.ч. звуков) увеличьте номер версии,
// иначе телефон продолжит показывать старую версию из кэша.
const CACHE_NAME = 'interval-timer-v3';
const ASSETS = [
  './',
  './index.html',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './sounds/work.mp3',
  './sounds/rest.mp3',
  './sounds/finish.mp3',
  './sounds/half.mp3'
];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS)));
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

// Cache-first: после первого запуска работает офлайн
self.addEventListener('fetch', (event) => {
  event.respondWith(
    caches.match(event.request).then((cached) => cached || fetch(event.request))
  );
});
