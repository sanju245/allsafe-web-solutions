/* Optional local motion; content is never hidden waiting for JavaScript. */
(() => {
  'use strict';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const desktop = matchMedia('(min-width: 865px) and (pointer: fine)');
  const connection = navigator.connection;
  const field = document.querySelector('.motion-field');
  const toggle = document.querySelector('.motion-toggle');
  const assets = '/assets/vendor/';
  const loads = new Map();
  let effect = null, timeout = 0, generation = 0, loading = false;
  let gsap = null, observer = null, started = false, active = true, motionGeneration = 0;
  const animations = new Set();
  const seen = new WeakSet();
  const motionAllowed = () => active && !document.hidden && !reduced.matches && !connection?.saveData;
  const heavyAllowed = () => motionAllowed() && desktop.matches &&
    (navigator.hardwareConcurrency || 2) >= 4 &&
    (navigator.deviceMemory || 4) >= 4 &&
    !/^(slow-2g|2g|3g)$/.test(connection?.effectiveType || '');
  function load(file, ready) {
    if (ready()) return Promise.resolve();
    if (loads.has(file)) return loads.get(file);
    const promise = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = assets + file;
      script.async = true;
      const timer = setTimeout(() => fail(), 12000);
      function fail() { clearTimeout(timer); script.remove(); reject(new Error('Optional motion unavailable')); }
      script.onload = () => { clearTimeout(timer); ready() ? resolve() : fail(); };
      script.onerror = fail;
      document.head.append(script);
    }).catch(error => { loads.delete(file); throw error; });
    loads.set(file, promise);
    return promise;
  }
  function animate(nodes, y = 8) {
    if (!gsap || !motionAllowed() || !nodes.length) return;
    const tween = gsap.fromTo(nodes, { y, opacity: .94 }, {
      y: 0, opacity: 1, duration: .36, stagger: .045, ease: 'power2.out',
      clearProps: 'transform,opacity', onComplete: () => animations.delete(tween)
    });
    animations.add(tween);
  }
  function clearMotion() {
    motionGeneration++;
    observer?.disconnect(); observer = null;
    for (const animation of animations) { animation.progress(1); animation.kill(); }
    animations.clear(); started = false;
  }
  async function initMotion() {
    if (started || !motionAllowed()) return;
    started = true;
    const token = ++motionGeneration;
    try {
      await load('gsap-3.13.0.min.js', () => !!window.gsap);
      if (token !== motionGeneration) return;
      if (!motionAllowed() || !started) { started = false; return; }
      gsap = window.gsap;
      if ('IntersectionObserver' in window) {
        observer = new IntersectionObserver(entries => {
          const visible = [];
          for (const entry of entries) if (entry.isIntersecting) {
            observer?.unobserve(entry.target);
            if (!seen.has(entry.target)) { seen.add(entry.target); visible.push(entry.target); }
          }
          animate(visible);
        }, { threshold: .12 });
        document.querySelectorAll('.feature-card,.step-card,.project-list li,.request-form').forEach(el => observer.observe(el));
      }
      if (window.scrollY < 80) animate([...document.querySelectorAll('.home-example,.hero-actions')], 5);
    } catch { if (token === motionGeneration) started = false; }
  }
  function stopField() {
    generation++; clearTimeout(timeout); loading = false;
    if (effect) {
      const renderer = effect.renderer;
      try { effect.destroy(); } catch { /* static fallback */ }
      finally {
        try { renderer?.dispose(); } catch { /* driver failure */ }
        try { renderer?.forceContextLoss(); } catch { /* driver failure */ }
        effect = null;
      }
    }
    field?.querySelectorAll('canvas').forEach(canvas => canvas.remove());
    if (toggle) { toggle.disabled = false; toggle.textContent = 'Play background motion'; toggle.setAttribute('aria-pressed','false'); toggle.hidden = !heavyAllowed(); }
  }
  async function playField() {
    if (!field || !toggle || !heavyAllowed()) return;
    if (effect || loading) { stopField(); return; }
    const token = ++generation; loading = true;
    toggle.disabled = true; toggle.textContent = 'Loading motion…';
    try {
      await load('three-r137.min.js', () => !!window.THREE);
      if (token !== generation || !heavyAllowed()) return;
      await load('vanta-net-0.5.24.min.js', () => !!window.VANTA?.NET);
      if (token !== generation || !heavyAllowed()) return;
      effect = window.VANTA.NET({
        el: field, THREE: window.THREE, mouseControls: false, touchControls: false,
        gyroControls: false, minHeight: 150, minWidth: 150, scale: 1.5, scaleMobile: 1.5,
        color: 0x2454c5, backgroundColor: 0xeaf0ff, backgroundAlpha: 0,
        points: 5, maxDistance: 18, spacing: 22, showDots: false
      });
      if (!effect?.renderer || !field.querySelector('canvas')) throw new Error('WebGL unavailable');
      toggle.textContent = 'Stop background motion';
      toggle.setAttribute('aria-pressed','true'); toggle.disabled = false;
      timeout = setTimeout(stopField, 4200);
    } catch { if (token === generation) { stopField(); toggle.textContent = 'Motion unavailable'; } }
    finally { if (token === generation) { loading = false; toggle.disabled = false; } }
  }
  function syncPreferences() {
    if (!motionAllowed()) clearMotion();
    if (!heavyAllowed()) stopField();
    if (toggle) toggle.hidden = !heavyAllowed();
  }
  // Defer libraries until the first actual interaction; do not compete with LCP.
  for (const event of ['pointerdown','keydown','scroll']) window.addEventListener(event, initMotion, { passive:true });
  toggle?.addEventListener('click', playField);
  document.querySelector('.menu-toggle')?.addEventListener('click', () => {
    const menu = document.querySelector('#mobile-navigation');
    if (menu && !menu.hidden) animate([menu], 4);
  });
  document.querySelectorAll('.faq-list details').forEach(details => details.addEventListener('toggle', () => {
    if (details.open) animate([...details.querySelectorAll('p')], 4);
  }));
  reduced.addEventListener('change', syncPreferences);
  desktop.addEventListener('change', syncPreferences);
  connection?.addEventListener?.('change', syncPreferences);
  document.addEventListener('visibilitychange', syncPreferences);
  window.addEventListener('pagehide', () => { active = false; stopField(); clearMotion(); });
  window.addEventListener('pageshow', () => { active = true; syncPreferences(); });
  syncPreferences();
})();
