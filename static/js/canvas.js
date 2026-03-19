/**
 * Lyca — Infinite Canvas
 * Handles pan, zoom, widget drag, widget resize, text block drag, SSE chat stream.
 */

(function () {
  'use strict';

  // ── State ──────────────────────────────────────────────────────────────────
  let panX = 0, panY = 0, scale = 1;
  let isPanning = false, spaceDown = false;
  let panStartX = 0, panStartY = 0;

  let dragging = null;  // { el, startMouseX, startMouseY, startLeft, startTop }
  let resizing = null;  // { el, startMouseX, startMouseY, startW, startH }

  // ── Elements ───────────────────────────────────────────────────────────────
  function world() { return document.getElementById('canvas-world'); }
  function viewport() { return document.getElementById('canvas-viewport'); }

  // ── Transform ─────────────────────────────────────────────────────────────
  function applyTransform() {
    const w = world();
    if (w) w.style.transform = `translate(${panX}px, ${panY}px) scale(${scale})`;
  }

  // ── Keyboard ───────────────────────────────────────────────────────────────
  document.addEventListener('keydown', e => {
    if (e.code === 'Space' && e.target === document.body) {
      e.preventDefault();
      spaceDown = true;
      const vp = viewport();
      if (vp) vp.style.cursor = 'grab';
    }
  });

  document.addEventListener('keyup', e => {
    if (e.code === 'Space') {
      spaceDown = false;
      const vp = viewport();
      if (vp) vp.style.cursor = '';
    }
  });

  // ── Zoom (Ctrl+scroll) ─────────────────────────────────────────────────────
  document.addEventListener('wheel', e => {
    if (e.ctrlKey || e.metaKey) {
      e.preventDefault();
      const zoomFactor = e.deltaY < 0 ? 1.08 : 0.93;
      const vp = viewport();
      const rect = vp ? vp.getBoundingClientRect() : { left: 0, top: 48 };
      // Zoom toward mouse position
      const mouseX = e.clientX - rect.left;
      const mouseY = e.clientY - rect.top;
      const newScale = Math.min(3, Math.max(0.1, scale * zoomFactor));
      panX = mouseX - (mouseX - panX) * (newScale / scale);
      panY = mouseY - (mouseY - panY) * (newScale / scale);
      scale = newScale;
      applyTransform();
    } else {
      // Scroll to pan
      panX -= e.deltaX;
      panY -= e.deltaY;
      applyTransform();
    }
  }, { passive: false });

  // ── Mouse events ───────────────────────────────────────────────────────────
  document.addEventListener('mousedown', e => {
    // Start pan: space+left-click OR middle mouse on viewport bg
    if ((spaceDown && e.button === 0) || e.button === 1) {
      const vp = viewport();
      if (!vp) return;
      e.preventDefault();
      isPanning = true;
      panStartX = e.clientX - panX;
      panStartY = e.clientY - panY;
      vp.style.cursor = 'grabbing';
      return;
    }

    // Start widget drag via drag handle
    const handle = e.target.closest('.drag-handle');
    if (handle) {
      e.preventDefault();
      const card = handle.closest('.widget-card, .text-block');
      if (!card) return;
      card.classList.add('dragging');
      dragging = {
        el: card,
        startMouseX: e.clientX,
        startMouseY: e.clientY,
        startLeft: parseInt(card.style.left) || 0,
        startTop: parseInt(card.style.top) || 0,
      };
      return;
    }

    // Start text block drag (drag the whole block)
    const tb = e.target.closest('.text-block');
    if (tb && !e.target.closest('[contenteditable]')) {
      e.preventDefault();
      dragging = {
        el: tb,
        startMouseX: e.clientX,
        startMouseY: e.clientY,
        startLeft: parseInt(tb.style.left) || 0,
        startTop: parseInt(tb.style.top) || 0,
      };
      return;
    }

    // Start resize
    const rh = e.target.closest('.resize-handle');
    if (rh) {
      e.preventDefault();
      const card = rh.closest('.widget-card');
      if (!card) return;
      resizing = {
        el: card,
        startMouseX: e.clientX,
        startMouseY: e.clientY,
        startW: parseInt(card.style.width) || card.offsetWidth,
        startH: parseInt(card.style.height) || card.offsetHeight,
      };
    }
  });

  document.addEventListener('mousemove', e => {
    if (isPanning) {
      panX = e.clientX - panStartX;
      panY = e.clientY - panStartY;
      applyTransform();
      return;
    }

    if (dragging) {
      const dx = (e.clientX - dragging.startMouseX) / scale;
      const dy = (e.clientY - dragging.startMouseY) / scale;
      dragging.el.style.left = Math.max(0, dragging.startLeft + dx) + 'px';
      dragging.el.style.top  = Math.max(0, dragging.startTop  + dy) + 'px';
      return;
    }

    if (resizing) {
      const dx = (e.clientX - resizing.startMouseX) / scale;
      const dy = (e.clientY - resizing.startMouseY) / scale;
      const newW = Math.max(240, resizing.startW + dx);
      const newH = Math.max(120, resizing.startH + dy);
      resizing.el.style.width  = newW + 'px';
      resizing.el.style.height = newH + 'px';
    }
  });

  document.addEventListener('mouseup', e => {
    const vp = viewport();

    if (isPanning) {
      isPanning = false;
      if (vp) vp.style.cursor = spaceDown ? 'grab' : '';
    }

    if (dragging) {
      const el = dragging.el;
      el.classList.remove('dragging');
      const x = parseInt(el.style.left) || 0;
      const y = parseInt(el.style.top)  || 0;
      const w = parseInt(el.style.width)  || el.offsetWidth;
      const h = parseInt(el.style.height) || el.offsetHeight;

      // Persist via HTMX
      if (el.classList.contains('widget-card')) {
        const id = el.dataset.widgetId;
        htmx.ajax('PATCH', `/w/${id}/layout`, {
          values: { x, y, w, h },
          swap: 'none'
        });
      } else if (el.classList.contains('text-block')) {
        const id = el.dataset.tbId;
        htmx.ajax('PATCH', `/tb/${id}`, {
          values: { x, y },
          swap: 'none'
        });
      }
      dragging = null;
    }

    if (resizing) {
      const el = resizing.el;
      const id = el.dataset.widgetId;
      const x = parseInt(el.style.left) || 0;
      const y = parseInt(el.style.top)  || 0;
      const w = parseInt(el.style.width)  || el.offsetWidth;
      const h = parseInt(el.style.height) || el.offsetHeight;
      htmx.ajax('PATCH', `/w/${id}/layout`, {
        values: { x, y, w, h },
        swap: 'none'
      });
      resizing = null;
    }
  });

  // Prevent middle-click scroll
  document.addEventListener('auxclick', e => {
    if (e.button === 1) e.preventDefault();
  });

  // ── Widget done / reload ───────────────────────────────────────────────────
  window.reloadWidget = function (widgetId) {
    const card = document.getElementById(`widget-${widgetId}`);
    if (!card) return;
    const content = card.querySelector('.widget-content');
    if (!content) return;

    // Remove skeleton / empty state
    const skeleton = content.querySelector('.skeleton-placeholder');
    if (skeleton) skeleton.remove();

    // Replace or create iframe
    let iframe = content.querySelector('iframe');
    if (iframe) {
      // Force reload by resetting src
      iframe.src = iframe.src;
    } else {
      iframe = document.createElement('iframe');
      iframe.src = `/w/${widgetId}/frame`;
      iframe.sandbox = 'allow-scripts allow-same-origin allow-forms';
      iframe.className = 'w-full h-full border-0';
      iframe.loading = 'lazy';
      content.innerHTML = '';
      content.appendChild(iframe);
    }
  };

  // ── SSE Chat Stream ────────────────────────────────────────────────────────
  window.startChatStream = function (widgetId, message) {
    const url = `/chat/${widgetId}/stream?msg=${encodeURIComponent(message)}`;
    const es = new EventSource(url);
    let accText = '';
    const bubble = document.getElementById('streaming-bubble');

    es.onmessage = function (e) {
      try {
        const d = JSON.parse(e.data);

        if (d.type === 'text') {
          accText += d.text;
          if (bubble) {
            bubble.textContent = accText;
          }
        } else if (d.type === 'done') {
          es.close();
          // Remove streaming bubble
          if (bubble) bubble.remove();

          // Update widget title in header
          if (d.title) {
            const titleEl = document.getElementById(`widget-title-${d.widget_id}`);
            if (titleEl) titleEl.textContent = d.title;
          }

          // Reload the widget iframe
          if (d.status === 'ready') {
            reloadWidget(d.widget_id);
          }

          // Append the assistant message to chat
          const msgContainer = document.getElementById(`messages-${widgetId}`);
          if (msgContainer && d.status === 'ready') {
            const msg = document.createElement('div');
            msg.className = 'flex justify-start mb-3';
            msg.innerHTML = `
              <div class="max-w-[85%] rounded-lg px-3 py-2 bg-base-300 text-base-content">
                <span class="text-xs font-semibold mb-1 block text-secondary">Lyca AI</span>
                <p class="text-sm leading-relaxed">✓ Widget built successfully.</p>
              </div>`;
            msgContainer.appendChild(msg);
            msgContainer.scrollTop = msgContainer.scrollHeight;
          }
        } else if (d.type === 'error') {
          es.close();
          if (bubble) {
            bubble.innerHTML = `<div class="text-error text-xs p-2">Error: ${d.text}</div>`;
          }
        }
      } catch (err) {
        // ignore parse errors
      }
    };

    es.onerror = function () {
      es.close();
      if (bubble && bubble.querySelector('.loading')) {
        bubble.innerHTML = '<span class="text-xs text-error">Connection lost.</span>';
      }
    };
  };

  // ── Add resize handles to all widget cards ─────────────────────────────────
  function addResizeHandles() {
    document.querySelectorAll('.widget-card:not([data-resize-init])').forEach(card => {
      card.setAttribute('data-resize-init', '1');
      const handle = document.createElement('div');
      handle.className = 'resize-handle';
      card.appendChild(handle);
    });
  }

  // Run on load and after HTMX swaps
  document.addEventListener('DOMContentLoaded', addResizeHandles);
  document.addEventListener('htmx:afterSettle', addResizeHandles);

})();
