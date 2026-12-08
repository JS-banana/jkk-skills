(function () {
  'use strict';

  var SVG_NS = 'http://www.w3.org/2000/svg';
  var PADDING = 48;
  var MIN_SCALE = 0.12;
  var MAX_SCALE = 4.0;

  var dataEl = document.getElementById('excalidraw-data');
  var stageEl = document.getElementById('stage');
  var layerEl = document.getElementById('canvas-layer');
  var sceneEl = document.getElementById('scene');
  var zoomReadout = document.getElementById('zoom-readout');
  var metaCount = document.getElementById('meta-count');

  var btnZoomIn = document.getElementById('btn-zoom-in');
  var btnZoomOut = document.getElementById('btn-zoom-out');
  var btnFit = document.getElementById('btn-fit');
  var btnActual = document.getElementById('btn-actual');
  var btnStyle = document.getElementById('btn-style');
  var btnGrid = document.getElementById('btn-grid');
  var btnExportSvg = document.getElementById('btn-export-svg');
  var btnExportJson = document.getElementById('btn-export-json');

  if (!dataEl || !sceneEl || typeof window.rough === 'undefined') {
    return;
  }

  var doc = JSON.parse(dataEl.textContent || '{}');
  var rawElements = Array.isArray(doc.elements) ? doc.elements : [];
  var liveElements = rawElements.filter(function (e) {
    return e && !e.isDeleted;
  });
  var byId = Object.create(null);
  liveElements.forEach(function (e) {
    if (e.id) byId[e.id] = e;
  });

  var bgColor = (doc.appState && doc.appState.viewBackgroundColor) || '#ffffff';
  var filenameStem = document.body.getAttribute('data-filename') || 'diagram';

  var state = {
    scale: 1,
    tx: 0,
    ty: 0,
    handDrawn: true,
    showGrid: true,
    bounds: { x: 0, y: 0, width: 800, height: 600 },
    isPanning: false,
    panStartX: 0,
    panStartY: 0,
    panOrigTx: 0,
    panOrigTy: 0,
    dragDistance: 0,
  };

  function isSafeHref(link) {
    if (typeof link !== 'string') return false;
    var s = link.trim();
    if (!s || s.indexOf('//') === 0) return false;
    var colon = s.indexOf(':');
    var slash = s.indexOf('/');
    var hash = s.indexOf('#');
    var query = s.indexOf('?');
    if (colon === -1) return true;
    if (
      (slash !== -1 && slash < colon) ||
      (hash !== -1 && hash < colon) ||
      (query !== -1 && query < colon)
    ) {
      return true;
    }
    var scheme = s.slice(0, colon).toLowerCase();
    return scheme === 'http' || scheme === 'https' || scheme === 'mailto';
  }

  function svgEl(tag, attrs) {
    var el = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        if (attrs[k] !== undefined && attrs[k] !== null) {
          el.setAttribute(k, String(attrs[k]));
        }
      });
    }
    return el;
  }

  function elementBounds(e) {
    if ((e.type === 'arrow' || e.type === 'line') && Array.isArray(e.points) && e.points.length) {
      var minX = Infinity;
      var minY = Infinity;
      var maxX = -Infinity;
      var maxY = -Infinity;
      for (var i = 0; i < e.points.length; i++) {
        var px = e.x + e.points[i][0];
        var py = e.y + e.points[i][1];
        if (px < minX) minX = px;
        if (py < minY) minY = py;
        if (px > maxX) maxX = px;
        if (py > maxY) maxY = py;
      }
      var pad = Math.max(e.strokeWidth || 2, 10);
      return { x0: minX - pad, y0: minY - pad, x1: maxX + pad, y1: maxY + pad };
    }
    return {
      x0: e.x || 0,
      y0: e.y || 0,
      x1: (e.x || 0) + (e.width || 0),
      y1: (e.y || 0) + (e.height || 0),
    };
  }

  function computeBounds(elements) {
    if (!elements.length) {
      return { x: 0, y: 0, width: 800, height: 600 };
    }
    var minX = Infinity;
    var minY = Infinity;
    var maxX = -Infinity;
    var maxY = -Infinity;
    for (var i = 0; i < elements.length; i++) {
      var b = elementBounds(elements[i]);
      if (b.x0 < minX) minX = b.x0;
      if (b.y0 < minY) minY = b.y0;
      if (b.x1 > maxX) maxX = b.x1;
      if (b.y1 > maxY) maxY = b.y1;
    }
    return {
      x: minX - PADDING,
      y: minY - PADDING,
      width: Math.max(120, maxX - minX + PADDING * 2),
      height: Math.max(120, maxY - minY + PADDING * 2),
    };
  }

  function roundedRectPath(x, y, w, h, r) {
    var rad = Math.max(0, Math.min(r, w / 2, h / 2));
    return (
      'M ' + (x + rad) + ' ' + y +
      ' L ' + (x + w - rad) + ' ' + y +
      ' Q ' + (x + w) + ' ' + y + ' ' + (x + w) + ' ' + (y + rad) +
      ' L ' + (x + w) + ' ' + (y + h - rad) +
      ' Q ' + (x + w) + ' ' + (y + h) + ' ' + (x + w - rad) + ' ' + (y + h) +
      ' L ' + (x + rad) + ' ' + (y + h) +
      ' Q ' + x + ' ' + (y + h) + ' ' + x + ' ' + (y + h - rad) +
      ' L ' + x + ' ' + (y + rad) +
      ' Q ' + x + ' ' + y + ' ' + (x + rad) + ' ' + y +
      ' Z'
    );
  }

  function roughOptions(e) {
    var sw = e.strokeWidth != null ? e.strokeWidth : 2;
    var isHand = state.handDrawn;
    var rawRough = e.roughness != null ? e.roughness : 1;
    var opts = {
      seed: e.seed || 1,
      stroke: e.strokeColor || '#1e1e1e',
      strokeWidth: sw,
      roughness: isHand ? Math.min(Math.max(rawRough, 0), 2.5) : 0,
      bowing: isHand ? 1 : 0,
      disableMultiStroke: !isHand || rawRough === 0,
      disableMultiStrokeFill: !isHand,
    };

    if (e.backgroundColor && e.backgroundColor !== 'transparent' && e.backgroundColor !== 'none') {
      opts.fill = e.backgroundColor;
      opts.fillStyle = e.fillStyle || 'solid';
      opts.fillWeight = Math.max(1, sw * 0.6);
      opts.hachureGap = Math.max(4, sw * 3.5);
    }

    if (e.strokeStyle === 'dashed') {
      opts.strokeLineDash = [8, 6];
    } else if (e.strokeStyle === 'dotted') {
      opts.strokeLineDash = [2, 5];
    }
    return opts;
  }

  function fontStack(fontFamily) {
    if (fontFamily === 3) {
      return 'ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace';
    }
    if (fontFamily === 2) {
      return '-apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif';
    }
    // Excalifont / Virgil 优先，中文回退清晰可读的无衬线体（保证不超出估算宽）
    return '"Excalifont", "Virgil", "Xiaolai SC", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif';
  }

  function drawArrowhead(rc, parent, x1, y1, x2, y2, e, kind) {
    if (!kind) return;
    var sw = e.strokeWidth != null ? e.strokeWidth : 2;
    var ang = Math.atan2(y2 - y1, x2 - x1);
    var size = Math.max(11, sw * 4.8);
    var color = e.strokeColor || '#1e1e1e';
    var baseOpts = {
      seed: (e.seed || 1) + 17,
      stroke: color,
      strokeWidth: sw,
      roughness: state.handDrawn ? Math.min(e.roughness != null ? e.roughness : 1, 1.2) : 0,
      bowing: state.handDrawn ? 0.6 : 0,
      disableMultiStroke: !state.handDrawn,
    };

    if (kind === 'dot') {
      baseOpts.fill = color;
      baseOpts.fillStyle = 'solid';
      parent.appendChild(rc.circle(x2, y2, sw * 4.2, baseOpts));
      return;
    }

    if (kind === 'bar') {
      var px = Math.cos(ang + Math.PI / 2) * size * 0.5;
      var py = Math.sin(ang + Math.PI / 2) * size * 0.5;
      parent.appendChild(rc.line(x2 - px, y2 - py, x2 + px, y2 + py, baseOpts));
      return;
    }

    var spread = 0.46;
    var lx = x2 - size * Math.cos(ang - spread);
    var ly = y2 - size * Math.sin(ang - spread);
    var rx = x2 - size * Math.cos(ang + spread);
    var ry = y2 - size * Math.sin(ang + spread);

    if (kind === 'triangle') {
      baseOpts.fill = color;
      baseOpts.fillStyle = 'solid';
      parent.appendChild(rc.polygon([[x2, y2], [lx, ly], [rx, ry]], baseOpts));
      return;
    }

    parent.appendChild(rc.line(lx, ly, x2, y2, baseOpts));
    parent.appendChild(rc.line(rx, ry, x2, y2, baseOpts));
  }

  function wrapNode(e, node) {
    var wrapped = node;
    if (e.angle && Math.abs(e.angle) > 1e-4) {
      var cx = (e.x || 0) + (e.width || 0) / 2;
      var cy = (e.y || 0) + (e.height || 0) / 2;
      var deg = (e.angle * 180) / Math.PI;
      var rg = svgEl('g', { transform: 'rotate(' + deg.toFixed(2) + ' ' + cx.toFixed(2) + ' ' + cy.toFixed(2) + ')' });
      rg.appendChild(wrapped);
      wrapped = rg;
    }
    if (e.opacity != null && e.opacity < 100) {
      wrapped.setAttribute('opacity', String(Math.max(0, Math.min(1, e.opacity / 100))));
    }
    if (isSafeHref(e.link)) {
      var a = svgEl('a', {
        href: e.link.trim(),
        target: '_blank',
        rel: 'noopener noreferrer',
        class: 'excal-link',
      });
      var titleNode = svgEl('title');
      titleNode.textContent = e.link.trim();
      a.appendChild(titleNode);
      a.appendChild(wrapped);
      return a;
    }
    return wrapped;
  }

  function renderText(e) {
    var g = svgEl('g');
    var fs = e.fontSize || 16;
    var lh = e.lineHeight || 1.25;
    var align = e.textAlign || 'left';
    var tx = e.x || 0;
    var anchor = 'start';
    if (align === 'center') {
      tx = (e.x || 0) + (e.width || 0) / 2;
      anchor = 'middle';
    } else if (align === 'right') {
      tx = (e.x || 0) + (e.width || 0);
      anchor = 'end';
    }

    // 线上标签加浅色底块，避免线条穿字
    if (e.containerId && byId[e.containerId]) {
      var cType = byId[e.containerId].type;
      if (cType === 'arrow' || cType === 'line') {
        g.appendChild(
          svgEl('rect', {
            x: ((e.x || 0) - 5).toFixed(1),
            y: ((e.y || 0) - 2).toFixed(1),
            width: ((e.width || 0) + 10).toFixed(1),
            height: ((e.height || 0) + 4).toFixed(1),
            rx: 4,
            fill: bgColor,
            opacity: '0.94',
          })
        );
      }
    }

    var textEl = svgEl('text', {
      y: (e.y || 0).toFixed(2),
      fill: e.strokeColor || '#1e1e1e',
      'font-size': fs,
      'font-family': fontStack(e.fontFamily),
      'text-anchor': anchor,
      'xml:space': 'preserve',
    });

    var lines = String(e.text || '').split('\n');
    for (var i = 0; i < lines.length; i++) {
      var tspan = svgEl('tspan', {
        x: tx.toFixed(2),
        dy: (i === 0 ? fs * 0.92 : fs * lh).toFixed(2),
      });
      tspan.textContent = lines[i] || ' ';
      textEl.appendChild(tspan);
    }
    g.appendChild(textEl);
    return wrapNode(e, g);
  }

  function renderScene() {
    state.bounds = computeBounds(liveElements);
    var b = state.bounds;

    while (sceneEl.firstChild) {
      sceneEl.removeChild(sceneEl.firstChild);
    }

    sceneEl.setAttribute('width', String(Math.ceil(b.width)));
    sceneEl.setAttribute('height', String(Math.ceil(b.height)));
    sceneEl.setAttribute(
      'viewBox',
      b.x.toFixed(1) + ' ' + b.y.toFixed(1) + ' ' + b.width.toFixed(1) + ' ' + b.height.toFixed(1)
    );
    sceneEl.style.background = bgColor;

    // 显式底色矩形，确保导出 SVG 也有一致背景
    sceneEl.appendChild(
      svgEl('rect', {
        x: b.x.toFixed(1),
        y: b.y.toFixed(1),
        width: b.width.toFixed(1),
        height: b.height.toFixed(1),
        fill: bgColor,
      })
    );

    var rc = window.rough.svg(sceneEl);
    var shapesLayer = svgEl('g', { id: 'layer-shapes' });
    var edgesLayer = svgEl('g', { id: 'layer-edges' });
    var textsLayer = svgEl('g', { id: 'layer-texts' });

    for (var i = 0; i < liveElements.length; i++) {
      var e = liveElements[i];
      var x = e.x || 0;
      var y = e.y || 0;
      var w = e.width || 0;
      var h = e.height || 0;

      if (e.type === 'rectangle') {
        var opts = roughOptions(e);
        var node;
        if (e.roundness) {
          var rad = Math.min(12, w / 4, h / 4);
          node = rc.path(roundedRectPath(x, y, w, h, rad), opts);
        } else {
          node = rc.rectangle(x, y, w, h, opts);
        }
        shapesLayer.appendChild(wrapNode(e, node));
      } else if (e.type === 'ellipse') {
        var enode = rc.ellipse(x + w / 2, y + h / 2, w, h, roughOptions(e));
        shapesLayer.appendChild(wrapNode(e, enode));
      } else if (e.type === 'diamond') {
        var dpts = [
          [x + w / 2, y],
          [x + w, y + h / 2],
          [x + w / 2, y + h],
          [x, y + h / 2],
        ];
        var dnode = rc.polygon(dpts, roughOptions(e));
        shapesLayer.appendChild(wrapNode(e, dnode));
      } else if (e.type === 'line' || e.type === 'arrow') {
        if (!Array.isArray(e.points) || e.points.length < 2) continue;
        var absPts = e.points.map(function (pt) {
          return [x + pt[0], y + pt[1]];
        });
        var edgeGroup = svgEl('g');
        var lopts = roughOptions(e);
        delete lopts.fill;
        if (e.roundness && absPts.length > 2) {
          edgeGroup.appendChild(rc.curve(absPts, lopts));
        } else {
          edgeGroup.appendChild(rc.linearPath(absPts, lopts));
        }
        if (e.type === 'arrow') {
          var last = absPts[absPts.length - 1];
          var prev = absPts[absPts.length - 2];
          if (e.endArrowhead) {
            drawArrowhead(rc, edgeGroup, prev[0], prev[1], last[0], last[1], e, e.endArrowhead);
          }
          if (e.startArrowhead) {
            drawArrowhead(rc, edgeGroup, absPts[1][0], absPts[1][1], absPts[0][0], absPts[0][1], e, e.startArrowhead);
          }
        }
        edgesLayer.appendChild(wrapNode(e, edgeGroup));
      } else if (e.type === 'text') {
        textsLayer.appendChild(renderText(e));
      }
    }

    sceneEl.appendChild(shapesLayer);
    sceneEl.appendChild(edgesLayer);
    sceneEl.appendChild(textsLayer);

    if (metaCount) {
      metaCount.textContent = liveElements.length + ' 个元素';
    }
  }

  function applyTransform() {
    layerEl.style.transform =
      'translate(' + state.tx.toFixed(1) + 'px, ' + state.ty.toFixed(1) + 'px) scale(' + state.scale.toFixed(4) + ')';
    if (zoomReadout) {
      zoomReadout.textContent = Math.round(state.scale * 100) + '%';
    }
  }

  function fitToScreen() {
    var rect = stageEl.getBoundingClientRect();
    var margin = 28;
    var availW = Math.max(100, rect.width - margin * 2);
    var availH = Math.max(100, rect.height - margin * 2);
    var scale = Math.min(availW / state.bounds.width, availH / state.bounds.height, 1.0);
    state.scale = Math.max(MIN_SCALE, Math.min(MAX_SCALE, scale));
    state.tx = (rect.width - state.bounds.width * state.scale) / 2;
    state.ty = (rect.height - state.bounds.height * state.scale) / 2;
    applyTransform();
  }

  function setActualSize() {
    var rect = stageEl.getBoundingClientRect();
    state.scale = 1.0;
    state.tx = Math.max(24, (rect.width - state.bounds.width) / 2);
    state.ty = Math.max(24, (rect.height - state.bounds.height) / 2);
    applyTransform();
  }

  function zoomAt(factor, clientX, clientY) {
    var rect = stageEl.getBoundingClientRect();
    var px = (clientX != null ? clientX : rect.left + rect.width / 2) - rect.left;
    var py = (clientY != null ? clientY : rect.top + rect.height / 2) - rect.top;
    var next = Math.max(MIN_SCALE, Math.min(MAX_SCALE, state.scale * factor));
    var ratio = next / state.scale;
    state.tx = px - (px - state.tx) * ratio;
    state.ty = py - (py - state.ty) * ratio;
    state.scale = next;
    applyTransform();
  }

  function downloadBlob(content, mime, filename) {
    var blob = new Blob([content], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 1000);
  }

  // 鼠标拖拽平移（延迟捕获指针，避免拦截链接点击）
  stageEl.addEventListener('pointerdown', function (ev) {
    if (ev.button !== 0) return;
    state.isPanning = true;
    state.panStartX = ev.clientX;
    state.panStartY = ev.clientY;
    state.panOrigTx = state.tx;
    state.panOrigTy = state.ty;
    state.dragDistance = 0;
    state.capturedPointerId = null;
  });

  stageEl.addEventListener('pointermove', function (ev) {
    if (!state.isPanning) return;
    var dx = ev.clientX - state.panStartX;
    var dy = ev.clientY - state.panStartY;
    state.dragDistance = Math.hypot(dx, dy);
    if (state.dragDistance > 4 && state.capturedPointerId === null) {
      stageEl.classList.add('is-panning');
      if (stageEl.setPointerCapture) {
        try {
          stageEl.setPointerCapture(ev.pointerId);
          state.capturedPointerId = ev.pointerId;
        } catch (_err) {
          // 忽略合成事件异常
        }
      }
    }
    if (state.dragDistance > 4) {
      state.tx = state.panOrigTx + dx;
      state.ty = state.panOrigTy + dy;
      applyTransform();
    }
  });

  function endPan(ev) {
    if (!state.isPanning) return;
    state.isPanning = false;
    stageEl.classList.remove('is-panning');
    if (stageEl.releasePointerCapture && state.capturedPointerId !== null) {
      try {
        stageEl.releasePointerCapture(state.capturedPointerId);
      } catch (_err) {
        // 忽略
      }
    }
    state.capturedPointerId = null;
  }

  stageEl.addEventListener('pointerup', endPan);
  stageEl.addEventListener('pointercancel', endPan);

  sceneEl.addEventListener('click', function (ev) {
    if (state.dragDistance > 5) {
      ev.preventDefault();
      ev.stopPropagation();
    }
  });

  stageEl.addEventListener(
    'wheel',
    function (ev) {
      ev.preventDefault();
      var factor = ev.deltaY < 0 ? 1.12 : 1 / 1.12;
      zoomAt(factor, ev.clientX, ev.clientY);
    },
    { passive: false }
  );

  stageEl.addEventListener('dblclick', function () {
    fitToScreen();
  });

  // 工具栏交互
  if (btnZoomIn) {
    btnZoomIn.addEventListener('click', function () {
      zoomAt(1.2);
    });
  }
  if (btnZoomOut) {
    btnZoomOut.addEventListener('click', function () {
      zoomAt(1 / 1.2);
    });
  }
  if (btnFit) {
    btnFit.addEventListener('click', fitToScreen);
  }
  if (btnActual) {
    btnActual.addEventListener('click', setActualSize);
  }
  if (btnStyle) {
    btnStyle.addEventListener('click', function () {
      state.handDrawn = !state.handDrawn;
      btnStyle.textContent = state.handDrawn ? '手绘' : '规整';
      btnStyle.classList.toggle('is-active', state.handDrawn);
      renderScene();
    });
  }
  if (btnGrid) {
    btnGrid.addEventListener('click', function () {
      state.showGrid = !state.showGrid;
      stageEl.classList.toggle('show-grid', state.showGrid);
      btnGrid.classList.toggle('is-active', state.showGrid);
    });
  }
  if (btnExportSvg) {
    btnExportSvg.addEventListener('click', function () {
      var clone = sceneEl.cloneNode(true);
      clone.setAttribute('xmlns', SVG_NS);
      var xml = '<?xml version="1.0" encoding="UTF-8"?>\n' + new XMLSerializer().serializeToString(clone);
      downloadBlob(xml, 'image/svg+xml;charset=utf-8', filenameStem + '.svg');
    });
  }
  if (btnExportJson) {
    btnExportJson.addEventListener('click', function () {
      downloadBlob(JSON.stringify(doc, null, 2) + '\n', 'application/json;charset=utf-8', filenameStem + '.excalidraw');
    });
  }

  window.addEventListener('keydown', function (ev) {
    if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
    if (ev.key === '+' || ev.key === '=') {
      zoomAt(1.2);
    } else if (ev.key === '-') {
      zoomAt(1 / 1.2);
    } else if (ev.key === '0') {
      fitToScreen();
    } else if (ev.key === '1') {
      setActualSize();
    }
  });

  window.addEventListener('resize', function () {
    applyTransform();
  });

  renderScene();
  fitToScreen();
})();
