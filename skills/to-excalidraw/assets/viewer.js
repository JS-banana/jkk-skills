(function () {
  'use strict';

  var SVG_NS = 'http://www.w3.org/2000/svg';
  var XML_NS = 'http://www.w3.org/XML/1998/namespace';
  var MIN_SCALE = 0.12;
  var MAX_SCALE = 4.0;
  var HEX_COLOR_RE = /^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/;
  var RGB_COLOR_RE = /^rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}(?:\s*,\s*(?:0|1|0?\.\d+))?\s*\)$/;
  var NAMED_COLOR_RE = /^[a-zA-Z]{3,20}$/;
  var SAFE_IMG_DATA_RE = /^data:image\/(?:png|jpeg|jpg|webp|gif|svg\+xml);base64,[A-Za-z0-9+/=\s]+$/;

  var dataEl = document.getElementById('excalidraw-data');
  var stageEl = document.getElementById('stage');
  var layerEl = document.getElementById('canvas-layer');
  var sceneEl = document.getElementById('scene');
  var zoomReadout = document.getElementById('zoom-readout');
  var metaCount = document.getElementById('meta-count');
  var metaWarn = document.getElementById('meta-warn');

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

  function safeNum(val, fallback) {
    var n = Number(val);
    return Number.isFinite(n) ? n : fallback;
  }

  function safeColor(val, fallback) {
    if (typeof val !== 'string') return fallback;
    var s = val.trim();
    if (s === 'transparent' || s === 'none') return s;
    if (HEX_COLOR_RE.test(s) || RGB_COLOR_RE.test(s) || NAMED_COLOR_RE.test(s)) return s;
    return fallback;
  }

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

  var doc = JSON.parse(dataEl.textContent || '{}');
  var rawElements = Array.isArray(doc.elements) ? doc.elements : [];
  var liveElements = rawElements.filter(function (e) {
    return e && !e.isDeleted;
  });
  var byId = Object.create(null);
  var linkedGroups = Object.create(null);
  liveElements.forEach(function (e) {
    if (e.id) byId[e.id] = e;
    if (isSafeHref(e.link) && Array.isArray(e.groupIds)) {
      e.groupIds.forEach(function (gid) {
        linkedGroups[gid] = true;
      });
    }
  });

  var filesMap = doc.files && typeof doc.files === 'object' ? doc.files : {};
  var bgColor = safeColor(doc.appState && doc.appState.viewBackgroundColor, '#ffffff');
  if (bgColor === 'transparent' || bgColor === 'none') bgColor = '#ffffff';
  var filenameStem = document.body.getAttribute('data-filename') || 'diagram';
  var PADDING = Math.max(0, safeNum(document.body.getAttribute('data-padding'), 48));
  var isPreview = document.body.classList.contains('is-preview');
  var previewScale = Math.max(0.1, Math.min(2.0, safeNum(document.body.getAttribute('data-preview-scale'), 1)));

  var RENDER_MODES = [
    { id: 'original', label: '原样' },
    { id: 'sketch', label: '草图' },
    { id: 'clean', label: '规整' },
  ];

  var state = {
    scale: 1,
    tx: 0,
    ty: 0,
    renderMode: 'original',
    showGrid: !isPreview,
    bounds: { x: 0, y: 0, width: 800, height: 600 },
    pointers: new Map(),
    isPanning: false,
    panStartX: 0,
    panStartY: 0,
    panOrigTx: 0,
    panOrigTy: 0,
    dragDistance: 0,
    capturedPointerId: null,
    pinchStartDist: 0,
    pinchStartScale: 1,
    pinchAnchorX: 0,
    pinchAnchorY: 0,
  };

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

  function rawElementBounds(e) {
    var x = safeNum(e.x, 0);
    var y = safeNum(e.y, 0);
    if ((e.type === 'arrow' || e.type === 'line') && Array.isArray(e.points) && e.points.length) {
      var minX = Infinity;
      var minY = Infinity;
      var maxX = -Infinity;
      var maxY = -Infinity;
      for (var i = 0; i < e.points.length; i++) {
        var px = x + safeNum(e.points[i][0], 0);
        var py = y + safeNum(e.points[i][1], 0);
        if (px < minX) minX = px;
        if (py < minY) minY = py;
        if (px > maxX) maxX = px;
        if (py > maxY) maxY = py;
      }
      var pad = Math.max(safeNum(e.strokeWidth, 2), 10);
      return { x0: minX - pad, y0: minY - pad, x1: maxX + pad, y1: maxY + pad };
    }
    return {
      x0: x,
      y0: y,
      x1: x + safeNum(e.width, 0),
      y1: y + safeNum(e.height, 0),
    };
  }

  function elementBounds(e) {
    var b = rawElementBounds(e);
    var ang = safeNum(e.angle, 0);
    if (Math.abs(ang) > 1e-4) {
      var cx = (b.x0 + b.x1) / 2;
      var cy = (b.y0 + b.y1) / 2;
      var ca = Math.cos(ang);
      var sa = Math.sin(ang);
      var pts = [
        [b.x0, b.y0],
        [b.x1, b.y0],
        [b.x1, b.y1],
        [b.x0, b.y1],
      ];
      var minX = Infinity;
      var minY = Infinity;
      var maxX = -Infinity;
      var maxY = -Infinity;
      for (var i = 0; i < pts.length; i++) {
        var rx = cx + (pts[i][0] - cx) * ca - (pts[i][1] - cy) * sa;
        var ry = cy + (pts[i][0] - cx) * sa + (pts[i][1] - cy) * ca;
        if (rx < minX) minX = rx;
        if (ry < minY) minY = ry;
        if (rx > maxX) maxX = rx;
        if (ry > maxY) maxY = ry;
      }
      return { x0: minX, y0: minY, x1: maxX, y1: maxY };
    }
    return b;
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

  function roundedDiamondPath(x, y, w, h) {
    var topX = x + w / 2;
    var topY = y;
    var rightX = x + w;
    var rightY = y + h / 2;
    var bottomX = x + w / 2;
    var bottomY = y + h;
    var leftX = x;
    var leftY = y + h / 2;
    var t = 0.14;
    function lerp(ax, ay, bx, by, f) {
      return [ax + (bx - ax) * f, ay + (by - ay) * f];
    }
    var p1 = lerp(topX, topY, rightX, rightY, t);
    var p2 = lerp(rightX, rightY, topX, topY, t);
    var p3 = lerp(rightX, rightY, bottomX, bottomY, t);
    var p4 = lerp(bottomX, bottomY, rightX, rightY, t);
    var p5 = lerp(bottomX, bottomY, leftX, leftY, t);
    var p6 = lerp(leftX, leftY, bottomX, bottomY, t);
    var p7 = lerp(leftX, leftY, topX, topY, t);
    var p8 = lerp(topX, topY, leftX, leftY, t);
    return (
      'M ' + p1[0] + ' ' + p1[1] +
      ' L ' + p2[0] + ' ' + p2[1] +
      ' Q ' + rightX + ' ' + rightY + ' ' + p3[0] + ' ' + p3[1] +
      ' L ' + p4[0] + ' ' + p4[1] +
      ' Q ' + bottomX + ' ' + bottomY + ' ' + p5[0] + ' ' + p5[1] +
      ' L ' + p6[0] + ' ' + p6[1] +
      ' Q ' + leftX + ' ' + leftY + ' ' + p7[0] + ' ' + p7[1] +
      ' L ' + p8[0] + ' ' + p8[1] +
      ' Q ' + topX + ' ' + topY + ' ' + p1[0] + ' ' + p1[1] +
      ' Z'
    );
  }

  function roughOptions(e, allowFill) {
    var sw = safeNum(e.strokeWidth, 2);
    var mode = state.renderMode;
    var rawRough = safeNum(e.roughness, 1);
    var isNonSolidStroke = e.strokeStyle === 'dashed' || e.strokeStyle === 'dotted';
    var isEdge = e.type === 'arrow' || e.type === 'line';
    var minDim = isEdge ? Infinity : Math.min(safeNum(e.width, 0), safeNum(e.height, 0));
    var isTiny = !isEdge && minDim < 24;
    var isSmall = !isEdge && minDim < 50;

    var effRough = 0;
    var effBowing = 0;
    var disableMulti = true;

    if (mode === 'original') {
      // 原样模式：对齐 Excalidraw 官方 adjustRoughness，小尺寸自动减抖防发毛，正常图形顺滑保留手绘温度
      var clamped = Math.min(Math.max(rawRough, 0), 2.5);
      effRough = isTiny ? clamped / 3 : isSmall ? clamped * 0.55 : clamped;
      effBowing = effRough > 0 ? Math.min(1, effRough) : 0;
      disableMulti = effRough === 0 || isNonSolidStroke || isSmall;
    } else if (mode === 'sketch') {
      // 草图模式：强制启用手绘笔触（适合给 roughness=0 的第三方图开启手绘风格）
      var sketchBase = Math.max(rawRough, 1.0);
      effRough = isTiny ? sketchBase / 3 : isSmall ? sketchBase * 0.55 : sketchBase;
      effBowing = isTiny ? 0.3 : isSmall ? 0.5 : 1.0;
      disableMulti = isSmall || isNonSolidStroke;
    } else {
      // 规整模式：零抖动几何矢量
      effRough = 0;
      effBowing = 0;
      disableMulti = true;
    }

    var opts = {
      seed: Math.max(1, Math.floor(safeNum(e.seed, 1))),
      stroke: safeColor(e.strokeColor, '#1e1e1e'),
      strokeWidth: sw,
      roughness: effRough,
      bowing: effBowing,
      maxRandomnessOffset: effRough > 0 ? Math.min(1.6, effRough * 1.6) : 0,
      preserveVertices: effRough < 2,
      disableMultiStroke: disableMulti,
      disableMultiStrokeFill: mode === 'clean' || effRough === 0,
    };

    if (allowFill !== false) {
      var bg = safeColor(e.backgroundColor, 'transparent');
      if (bg && bg !== 'transparent' && bg !== 'none') {
        opts.fill = bg;
        opts.fillStyle = e.fillStyle || 'solid';
        opts.fillWeight = Math.max(1, sw * 0.6);
        opts.hachureGap = Math.max(4, sw * 3.5);
      }
    }

    if (e.strokeStyle === 'dashed') {
      opts.strokeLineDash = [8, 6];
    } else if (e.strokeStyle === 'dotted') {
      opts.strokeLineDash = [2, 5];
    }
    return opts;
  }

  function fontStack(fontFamily) {
    // 对齐 Excalidraw 官方字体 ID：3 Cascadia / 8 Comic Shanns 为等宽；2 Helvetica / 6 Nunito / 9 Liberation / 10 Assistant 为无衬线
    if (fontFamily === 3 || fontFamily === 8) {
      return 'ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace';
    }
    if (
      state.renderMode === 'clean' ||
      fontFamily === 2 ||
      fontFamily === 6 ||
      fontFamily === 9 ||
      fontFamily === 10
    ) {
      return '-apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif';
    }
    return '"Excalifont", "Xiaolai", "Xiaolai SC", "LXGW WenKai", "Hannotate SC", "HanziPen SC", "Segoe Print", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif';
  }

  function drawArrowhead(rc, parent, x1, y1, x2, y2, e, kind) {
    if (!kind) return;
    var sw = safeNum(e.strokeWidth, 2);
    var ang = Math.atan2(y2 - y1, x2 - x1);
    var size = Math.max(11, sw * 4.8);
    var color = safeColor(e.strokeColor, '#1e1e1e');
    var isClean = state.renderMode === 'clean';
    var rawRough = safeNum(e.roughness, 1);
    var effRough = isClean ? 0 : state.renderMode === 'sketch' ? Math.max(rawRough, 1.0) : Math.min(rawRough, 1.0);
    var baseOpts = {
      seed: Math.max(1, Math.floor(safeNum(e.seed, 1))) + 17,
      stroke: color,
      strokeWidth: sw,
      roughness: effRough,
      bowing: effRough > 0 ? 0.5 : 0,
      maxRandomnessOffset: effRough > 0 ? Math.min(1.4, effRough * 1.4) : 0,
      preserveVertices: true,
      disableMultiStroke: isClean || effRough < 0.8,
    };

    if (kind === 'dot' || kind === 'circle' || kind === 'circle_outline') {
      if (kind !== 'circle_outline') {
        baseOpts.fill = color;
        baseOpts.fillStyle = 'solid';
      }
      parent.appendChild(rc.circle(x2, y2, sw * 4.4, baseOpts));
      return;
    }

    if (kind === 'bar') {
      var px = Math.cos(ang + Math.PI / 2) * size * 0.5;
      var py = Math.sin(ang + Math.PI / 2) * size * 0.5;
      parent.appendChild(rc.line(x2 - px, y2 - py, x2 + px, y2 + py, baseOpts));
      return;
    }

    if (kind === 'diamond' || kind === 'diamond_outline') {
      var d = size * 0.72;
      var bx = x2 - d * 2 * Math.cos(ang);
      var by = y2 - d * 2 * Math.sin(ang);
      var mx = (x2 + bx) / 2;
      var my = (y2 + by) / 2;
      var dpx = Math.cos(ang + Math.PI / 2) * d * 0.65;
      var dpy = Math.sin(ang + Math.PI / 2) * d * 0.65;
      if (kind === 'diamond') {
        baseOpts.fill = color;
        baseOpts.fillStyle = 'solid';
      }
      parent.appendChild(
        rc.polygon(
          [
            [x2, y2],
            [mx + dpx, my + dpy],
            [bx, by],
            [mx - dpx, my - dpy],
          ],
          baseOpts
        )
      );
      return;
    }

    var spread = 0.46;
    var lx = x2 - size * Math.cos(ang - spread);
    var ly = y2 - size * Math.sin(ang - spread);
    var rx = x2 - size * Math.cos(ang + spread);
    var ry = y2 - size * Math.sin(ang + spread);

    if (kind === 'triangle' || kind === 'triangle_outline') {
      if (kind === 'triangle') {
        baseOpts.fill = color;
        baseOpts.fillStyle = 'solid';
      }
      parent.appendChild(
        rc.polygon(
          [
            [x2, y2],
            [lx, ly],
            [rx, ry],
          ],
          baseOpts
        )
      );
      return;
    }

    parent.appendChild(rc.line(lx, ly, x2, y2, baseOpts));
    parent.appendChild(rc.line(rx, ry, x2, y2, baseOpts));
  }

  function wrapNode(e, node) {
    var wrapped = node;
    var ang = safeNum(e.angle, 0);
    if (Math.abs(ang) > 1e-4) {
      var rb = rawElementBounds(e);
      var cx = (rb.x0 + rb.x1) / 2;
      var cy = (rb.y0 + rb.y1) / 2;
      var deg = (ang * 180) / Math.PI;
      var rg = svgEl('g', {
        transform: 'rotate(' + deg.toFixed(2) + ' ' + cx.toFixed(2) + ' ' + cy.toFixed(2) + ')',
      });
      rg.appendChild(wrapped);
      wrapped = rg;
    }
    var op = safeNum(e.opacity, 100);
    if (op < 100) {
      wrapped.setAttribute('opacity', String(Math.max(0, Math.min(1, op / 100))));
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
      // 透明底图形补一个可点击透明热区，避免只有 2px 边框能点
      if (
        (e.type === 'rectangle' || e.type === 'ellipse' || e.type === 'diamond') &&
        (!e.backgroundColor || e.backgroundColor === 'transparent' || e.backgroundColor === 'none')
      ) {
        a.appendChild(
          svgEl('rect', {
            x: safeNum(e.x, 0),
            y: safeNum(e.y, 0),
            width: safeNum(e.width, 0),
            height: safeNum(e.height, 0),
            fill: 'transparent',
            'pointer-events': 'all',
          })
        );
      }
      a.appendChild(wrapped);
      return a;
    }
    return wrapped;
  }

  function renderText(e) {
    var g = svgEl('g');
    var x = safeNum(e.x, 0);
    var y = safeNum(e.y, 0);
    var w = safeNum(e.width, 0);
    var h = safeNum(e.height, 0);
    var fs = safeNum(e.fontSize, 16);
    var lh = safeNum(e.lineHeight, 1.25);
    var align = e.textAlign || 'left';
    var tx = x;
    var anchor = 'start';
    if (align === 'center') {
      tx = x + w / 2;
      anchor = 'middle';
    } else if (align === 'right') {
      tx = x + w;
      anchor = 'end';
    }

    // 与带 link 的卡片同组但自身无 link 的说明文字透传指针事件，让整张卡片可点
    if (!isSafeHref(e.link) && Array.isArray(e.groupIds)) {
      var inLinkedGroup = e.groupIds.some(function (gid) {
        return !!linkedGroups[gid];
      });
      if (inLinkedGroup) {
        g.setAttribute('class', 'excal-passthrough');
      }
    }

    // 线上标签加底块避免线条穿字，优先取下方容器底色自然融合
    if (e.containerId && byId[e.containerId]) {
      var cType = byId[e.containerId].type;
      if (cType === 'arrow' || cType === 'line') {
        var pillFill = bgColor;
        var lcx = x + w / 2;
        var lcy = y + h / 2;
        for (var bi = liveElements.length - 1; bi >= 0; bi--) {
          var cand = liveElements[bi];
          if (cand.id === e.containerId) continue;
          if (cand.type !== 'rectangle' && cand.type !== 'ellipse' && cand.type !== 'diamond') continue;
          var cbg = safeColor(cand.backgroundColor, 'transparent');
          if (!cbg || cbg === 'transparent' || cbg === 'none') continue;
          var cb = rawElementBounds(cand);
          if (lcx >= cb.x0 && lcx <= cb.x1 && lcy >= cb.y0 && lcy <= cb.y1) {
            pillFill = cbg;
            break;
          }
        }
        g.appendChild(
          svgEl('rect', {
            x: (x - 5).toFixed(1),
            y: (y - 2).toFixed(1),
            width: (w + 10).toFixed(1),
            height: (h + 4).toFixed(1),
            rx: 4,
            fill: pillFill,
            opacity: '0.96',
          })
        );
      }
    }

    var textEl = svgEl('text', {
      y: y.toFixed(2),
      fill: safeColor(e.strokeColor, '#1e1e1e'),
      'font-size': fs,
      'font-family': fontStack(e.fontFamily),
      'text-anchor': anchor,
      style: 'white-space:pre',
    });
    textEl.setAttributeNS(XML_NS, 'xml:space', 'preserve');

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

  function renderFrame(e) {
    var x = safeNum(e.x, 0);
    var y = safeNum(e.y, 0);
    var w = Math.max(safeNum(e.width, 0), 40);
    var h = Math.max(safeNum(e.height, 0), 40);
    var g = svgEl('g');
    g.appendChild(
      svgEl('rect', {
        x: x.toFixed(2),
        y: y.toFixed(2),
        width: w.toFixed(2),
        height: h.toFixed(2),
        rx: 8,
        fill: 'none',
        stroke: '#adb5bd',
        'stroke-width': 1.5,
        'stroke-dasharray': '6 4',
      })
    );
    var t = svgEl('text', {
      x: (x + 6).toFixed(2),
      y: (y - 6).toFixed(2),
      fill: '#868e96',
      'font-size': 13,
      'font-family': fontStack(2),
    });
    t.textContent = String(e.name || 'Frame');
    g.appendChild(t);
    return wrapNode(e, g);
  }

  function renderPlaceholder(e, label) {
    // 透明底虚线框 + 左上角小徽章，绝不遮挡底层已有内容
    var x = safeNum(e.x, 0);
    var y = safeNum(e.y, 0);
    var w = Math.max(safeNum(e.width, 0), 96);
    var h = Math.max(safeNum(e.height, 0), 36);
    var g = svgEl('g');
    g.appendChild(
      svgEl('rect', {
        x: x.toFixed(2),
        y: y.toFixed(2),
        width: w.toFixed(2),
        height: h.toFixed(2),
        rx: 6,
        fill: 'none',
        stroke: '#e8590c',
        'stroke-width': 1.5,
        'stroke-dasharray': '6 4',
      })
    );
    g.appendChild(
      svgEl('rect', {
        x: (x + 4).toFixed(2),
        y: (y + 4).toFixed(2),
        width: Math.min(w - 8, 148).toFixed(2),
        height: 20,
        rx: 4,
        fill: '#fff4e6',
        opacity: '0.92',
      })
    );
    var t = svgEl('text', {
      x: (x + 10).toFixed(2),
      y: (y + 18).toFixed(2),
      fill: '#c2410c',
      'font-size': 12,
      'font-family': fontStack(2),
    });
    t.textContent = label;
    g.appendChild(t);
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
    var contentLayer = svgEl('g', {
      id: 'layer-content',
      'stroke-linecap': 'round',
      'stroke-linejoin': 'round',
    });

    // 找出绑定在线条上的标签，紧随其线条绘制；其余元素严格按数组 z-order 渲染
    var edgeLabels = Object.create(null);
    var deferred = Object.create(null);
    for (var k = 0; k < liveElements.length; k++) {
      var cand = liveElements[k];
      if (cand.type === 'text' && cand.containerId && byId[cand.containerId]) {
        var ct = byId[cand.containerId].type;
        if (ct === 'arrow' || ct === 'line') {
          if (!edgeLabels[cand.containerId]) edgeLabels[cand.containerId] = [];
          edgeLabels[cand.containerId].push(cand);
          deferred[cand.id] = true;
        }
      }
    }

    var unsupportedCounts = Object.create(null);

    for (var i = 0; i < liveElements.length; i++) {
      var e = liveElements[i];
      if (e.id && deferred[e.id]) continue;
      var x = safeNum(e.x, 0);
      var y = safeNum(e.y, 0);
      var w = safeNum(e.width, 0);
      var h = safeNum(e.height, 0);

      if (e.type === 'rectangle') {
        var opts = roughOptions(e, true);
        var node;
        if (e.roundness) {
          // 对齐 Excalidraw ADAPTIVE 圆角规则：短边 25%，上限 32px
          var rad = Math.min(Math.min(w, h) * 0.25, 32);
          node = rc.path(roundedRectPath(x, y, w, h, rad), opts);
        } else {
          node = rc.rectangle(x, y, w, h, opts);
        }
        contentLayer.appendChild(wrapNode(e, node));
      } else if (e.type === 'ellipse') {
        contentLayer.appendChild(wrapNode(e, rc.ellipse(x + w / 2, y + h / 2, w, h, roughOptions(e, true))));
      } else if (e.type === 'diamond') {
        var dnode;
        if (e.roundness) {
          dnode = rc.path(roundedDiamondPath(x, y, w, h), roughOptions(e, true));
        } else {
          var dpts = [
            [x + w / 2, y],
            [x + w, y + h / 2],
            [x + w / 2, y + h],
            [x, y + h / 2],
          ];
          dnode = rc.polygon(dpts, roughOptions(e, true));
        }
        contentLayer.appendChild(wrapNode(e, dnode));
      } else if (e.type === 'line' || e.type === 'arrow') {
        if (!Array.isArray(e.points) || e.points.length < 2) continue;
        var absPts = e.points.map(function (pt) {
          return [x + safeNum(pt[0], 0), y + safeNum(pt[1], 0)];
        });
        var edgeGroup = svgEl('g');
        var isClosed =
          e.type === 'line' &&
          (e.polygon ||
            (absPts.length >= 3 &&
              Math.abs(absPts[0][0] - absPts[absPts.length - 1][0]) < 1 &&
              Math.abs(absPts[0][1] - absPts[absPts.length - 1][1]) < 1));
        var lopts = roughOptions(e, isClosed);
        if (isClosed) {
          edgeGroup.appendChild(rc.polygon(absPts, lopts));
        } else if (e.roundness && absPts.length > 2) {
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
        contentLayer.appendChild(wrapNode(e, edgeGroup));
        if (e.id && edgeLabels[e.id]) {
          edgeLabels[e.id].forEach(function (lbl) {
            contentLayer.appendChild(renderText(lbl));
          });
        }
      } else if (e.type === 'text') {
        contentLayer.appendChild(renderText(e));
      } else if (e.type === 'image') {
        var fobj = e.fileId && filesMap[e.fileId];
        var dataUrl = fobj && typeof fobj.dataURL === 'string' ? fobj.dataURL.trim() : '';
        if (SAFE_IMG_DATA_RE.test(dataUrl)) {
          var img = svgEl('image', {
            x: x.toFixed(2),
            y: y.toFixed(2),
            width: w.toFixed(2),
            height: h.toFixed(2),
            href: dataUrl,
            preserveAspectRatio: 'xMidYMid meet',
          });
          contentLayer.appendChild(wrapNode(e, img));
        } else {
          contentLayer.appendChild(renderPlaceholder(e, '[image 缺失]'));
        }
      } else if (e.type === 'frame') {
        contentLayer.appendChild(renderFrame(e));
      } else {
        var ut = String(e.type || 'unknown');
        unsupportedCounts[ut] = (unsupportedCounts[ut] || 0) + 1;
        contentLayer.appendChild(renderPlaceholder(e, '[暂不支持: ' + ut + ']'));
      }
    }

    sceneEl.appendChild(contentLayer);

    if (metaCount) {
      metaCount.textContent = liveElements.length + ' 个元素';
    }
    if (metaWarn) {
      var uKeys = Object.keys(unsupportedCounts);
      if (uKeys.length) {
        metaWarn.hidden = false;
        metaWarn.textContent =
          '占位元素: ' +
          uKeys
            .map(function (t) {
              return t + '×' + unsupportedCounts[t];
            })
            .join(', ');
      } else {
        metaWarn.hidden = true;
      }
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
    var margin = isPreview ? 0 : 28;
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

  // 指针交互：单指/鼠标拖拽平移，双指触控捏合缩放
  stageEl.addEventListener('pointerdown', function (ev) {
    if (ev.pointerType === 'mouse' && ev.button !== 0) return;
    state.pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });

    if (state.pointers.size === 1) {
      state.isPanning = true;
      state.panStartX = ev.clientX;
      state.panStartY = ev.clientY;
      state.panOrigTx = state.tx;
      state.panOrigTy = state.ty;
      state.dragDistance = 0;
      state.capturedPointerId = null;
    } else if (state.pointers.size === 2) {
      state.isPanning = false;
      var pts = Array.from(state.pointers.values());
      state.pinchStartDist = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y) || 1;
      state.pinchStartScale = state.scale;
      state.pinchAnchorX = (pts[0].x + pts[1].x) / 2;
      state.pinchAnchorY = (pts[0].y + pts[1].y) / 2;
    }
  });

  stageEl.addEventListener('pointermove', function (ev) {
    if (!state.pointers.has(ev.pointerId)) return;
    state.pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });

    if (state.pointers.size === 2) {
      var pts = Array.from(state.pointers.values());
      var dist = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y) || 1;
      var midX = (pts[0].x + pts[1].x) / 2;
      var midY = (pts[0].y + pts[1].y) / 2;
      var targetScale = Math.max(MIN_SCALE, Math.min(MAX_SCALE, state.pinchStartScale * (dist / state.pinchStartDist)));
      var factor = targetScale / state.scale;
      zoomAt(factor, midX, midY);
      state.tx += midX - state.pinchAnchorX;
      state.ty += midY - state.pinchAnchorY;
      state.pinchAnchorX = midX;
      state.pinchAnchorY = midY;
      applyTransform();
      return;
    }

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
    state.pointers.delete(ev.pointerId);
    if (state.pointers.size < 2) {
      state.pinchStartDist = 0;
    }
    if (state.pointers.size === 1) {
      var remaining = Array.from(state.pointers.values())[0];
      state.isPanning = true;
      state.panStartX = remaining.x;
      state.panStartY = remaining.y;
      state.panOrigTx = state.tx;
      state.panOrigTy = state.ty;
      return;
    }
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

  // 滚轮/触控板：Ctrl（触控板捏合）或 Meta 走指数平滑缩放；普通双指/滚轮平移
  stageEl.addEventListener(
    'wheel',
    function (ev) {
      ev.preventDefault();
      if (ev.ctrlKey || ev.metaKey) {
        var clamped = Math.max(-120, Math.min(120, ev.deltaY));
        var factor = Math.exp(-clamped * 0.0045);
        zoomAt(factor, ev.clientX, ev.clientY);
      } else {
        state.tx -= ev.deltaX;
        state.ty -= ev.deltaY;
        applyTransform();
      }
    },
    { passive: false }
  );

  stageEl.addEventListener('dblclick', function () {
    fitToScreen();
  });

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
      var curIdx = RENDER_MODES.findIndex(function (m) {
        return m.id === state.renderMode;
      });
      var next = RENDER_MODES[(curIdx + 1) % RENDER_MODES.length];
      state.renderMode = next.id;
      btnStyle.textContent = next.label;
      btnStyle.classList.toggle('is-active', next.id !== 'clean');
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
      var fontStyleEl = document.getElementById('embedded-fonts');
      if (fontStyleEl && fontStyleEl.textContent) {
        var defs = svgEl('defs');
        var st = svgEl('style');
        st.textContent = fontStyleEl.textContent;
        defs.appendChild(st);
        clone.insertBefore(defs, clone.firstChild);
      }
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

  if (isPreview) {
    stageEl.classList.remove('show-grid');
  }

  renderScene();
  if (isPreview) {
    // 预览截图模式：固定左上角 (0,0) 与后端下发的比例，不受 headless 视口最小宽/标题栏差值影响
    state.scale = previewScale;
    state.tx = 0;
    state.ty = 0;
    applyTransform();
  } else {
    fitToScreen();
  }
})();
