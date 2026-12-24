/* Weathery sky: the page background is tomorrow's sky for the predicted chance of rain.
 *
 * - A WebGL shader draws the sky colour, drifting clouds, the sun and the lightning glow.
 * - A 2D canvas on top draws the rain streaks and the lightning bolts.
 * - It lives on `window`, so a new prediction morphs the sky instead of restarting it.
 * - app.py calls  window.weatherySky.set({state: "empty" | "result" | "keep", p, windDir, windSpeed})
 *
 * Safety: lightning only at p >= 0.70, at most 2 flickers per strike, strikes >= 3 s apart
 * (WCAG 2.3.1 allows up to 3 flashes a second). Reduced motion: still sky, no rain, no lightning.
 */
(function () {
  "use strict";
  if (window.weatherySky) return;

  // lets CSS animate the % as a whole number (see style.css, .wy-count)
  try { CSS.registerProperty({ name: "--wy-n", syntax: "\u003Cinteger>", inherits: false, initialValue: "0" }); } catch (e) {}

  const EMPTY_P = 0.30;                 // the calm, undecided sky before any check
  const SKY_DARK_AT = 0.58;             // from here the sky is dark enough for white text (measured: mid-grey ~0.22 luminance at 58%)
  const reduceMQ = window.matchMedia("(prefers-reduced-motion: reduce)");

  const clamp01 = (x) => Math.min(1, Math.max(0, x));
  const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
  const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const now = () => performance.now() / 1000;

  // ---------- canvases ----------
  function makeCanvas(id, z) {
    const c = document.createElement("canvas");
    c.id = id;
    c.setAttribute("aria-hidden", "true");
    c.style.cssText = `position:fixed;left:0;top:0;width:100vw;height:100lvh;z-index:${z};pointer-events:none;display:block`;
    document.body.prepend(c);
    return c;
  }
  const fx = makeCanvas("wy-sky-fx", -1);    // rain + bolts
  const glc = makeCanvas("wy-sky", -2);       // the sky itself
  const ctx = fx.getContext("2d");
  const gl = glc.getContext("webgl", { antialias: false, alpha: false, preserveDrawingBuffer: false });

  // ---------- shader ----------
  const VERT = `attribute vec2 a; varying vec2 v_uv;
    void main(){ v_uv = a * 0.5 + 0.5; gl_Position = vec4(a, 0.0, 1.0); }`;

  const FRAG = `precision highp float;
    varying vec2 v_uv;
    uniform vec2 u_res; uniform float u_time; uniform float u_p; uniform vec2 u_drift;
    uniform float u_flash; uniform vec2 u_flashPos; uniform vec2 u_sun; uniform float u_sunR;
    uniform vec4 u_rects[8]; uniform int u_nrects; uniform float u_inkLight;

    float hash(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33);
                        return fract((p3.x + p3.y) * p3.z); }
    float noise(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
                 mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y); }
    float fbm(vec2 p){ float v = 0.0, a = 0.5; mat2 m = mat2(1.6, 1.2, -1.2, 1.6);
      for (int i = 0; i < 6; i++){ v += a * noise(p); p = m * p + 7.3; a *= 0.5; } return v; }
    // storm field: big bodies (low frequency) carved by detail
    float stormField(vec2 v){ return fbm(v) * 0.58 + fbm(v * 0.6 + vec2(11.3, 4.1)) * 0.64 - 0.11; }
    float boxDist(vec2 p, vec4 r){ vec2 c = r.xy + r.zw * 0.5; vec2 d = abs(p - c) - r.zw * 0.5;
      return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0); }

    void main(){
      vec2 px = vec2(v_uv.x * u_res.x, (1.0 - v_uv.y) * u_res.y);   // CSS pixels, y down
      float p = clamp(u_p, 0.0, 1.0);
      float grey = smoothstep(0.12, 0.55, p);
      float dark = smoothstep(0.35, 0.85, p);

      // sky: zenith -> horizon (clear blue -> overcast grey -> storm slate)
      vec3 zen = mix(mix(vec3(0.561, 0.784, 0.933), vec3(0.604, 0.655, 0.698), grey), vec3(0.165, 0.200, 0.239), dark);
      vec3 hor = mix(mix(vec3(0.847, 0.933, 0.984), vec3(0.788, 0.820, 0.843), grey), vec3(0.275, 0.314, 0.357), dark);
      float h = v_uv.y;
      vec3 col = mix(hor, zen, smoothstep(0.0, 1.0, h));

      // sun, behind the clouds: the disc is the brightest thing; its halo blends in (never added, so no clipping)
      float sunVis = 1.0 - smoothstep(0.42, 0.56, p);
      float sd = length(px - u_sun);
      float disc = 1.0 - smoothstep(u_sunR - 2.0, u_sunR + 2.0, sd);
      float glow = clamp(exp(-sd / (u_sunR * 2.4)) * 0.55 + exp(-sd / (u_sunR * 9.0)) * 0.25, 0.0, 0.68);
      vec3 sunCol = vec3(1.0, 0.99, 0.95);
      vec3 glowCol = vec3(1.0, 0.97, 0.90);

      vec3 skyCol = mix(col, glowCol, glow * sunVis);
      skyCol = mix(skyCol, sunCol, disc * sunVis);

      // fair-weather and overcast clouds: soft drifting fbm that gathers as the chance climbs
      float scale = mix(2.8, 1.7, dark);
      vec2 q = (px / u_res.y + u_drift) * scale * vec2(1.0, 1.7);   // clouds are wider than tall
      vec2 warp = vec2(fbm(q * 0.6 + vec2(0.0, u_time * 0.012)), fbm(q * 0.6 + vec2(5.2, 1.3 - u_time * 0.008)));
      float storm = smoothstep(0.50, 0.76, p);                        // soft clouds -> storm bodies
      float cover = mix(0.04, 0.97, smoothstep(0.0, 0.95, p));
      float cd = smoothstep(0.30, 0.75, p);
      vec3 colF = skyCol, colS = skyCol;
      float densF = 0.0, densS = 0.0;
      if (storm < 0.999) {
        float wa = mix(0.35, 0.6, dark);
        float n = fbm(q + warp * wa);
        float th = mix(0.74, 0.30, cover);
        densF = smoothstep(th, th + mix(0.10, 0.26, dark), n);
        float n2 = fbm(q + warp * wa + vec2(0.0, -0.09));            // toward the light (up)
        float lit = clamp(0.55 + (n - n2) * 5.0, 0.0, 1.0);
        vec3 cLight = mix(vec3(1.0), vec3(0.42, 0.46, 0.51), cd);
        vec3 cShade = mix(vec3(0.76, 0.82, 0.88), vec3(0.11, 0.135, 0.165), cd);
        vec3 cloud = mix(cShade, cLight, lit);
        cloud = mix(cloud, glowCol, glow * 0.35 * sunVis);            // clouds near the sun catch its light
        colF = mix(skyCol, cloud, densF * mix(0.92, 1.0, dark));
      }
      if (storm > 0.001) {
        // storm: separate heavy bodies with dark bases and lit tops, a paler deck showing through the gaps
        vec2 qs = (px / u_res.y + u_drift) * 1.1 * vec2(1.0, 2.1) + warp * 0.40;
        float th = mix(0.48, 0.39, smoothstep(0.60, 0.97, p));        // lower threshold = more cloud
        float ew = 0.045;                                               // crisp edges
        float f0 = stormField(qs);
        float a1 = smoothstep(th, th + ew * 1.5, stormField(qs + vec2(0.0, -0.07)));
        float a2 = smoothstep(th, th + ew * 1.5, stormField(qs + vec2(0.0, -0.18)));
        densS = smoothstep(th, th + ew, f0);
        float lit = clamp(1.0 - 0.55 * a1 - 0.45 * a2, 0.0, 1.0);     // open sky above = lit top
        float thick = smoothstep(th, th + 0.16, f0);                    // deep cloud is dark cloud
        vec3 body = mix(vec3(0.21, 0.24, 0.28), vec3(0.06, 0.075, 0.095), thick);
        vec3 cloud = mix(body, vec3(0.55, 0.59, 0.64), lit * 0.9);
        vec3 deck = mix(skyCol, vec3(0.33, 0.37, 0.42), 0.40);
        colS = mix(deck, cloud, densS);
      }
      col = mix(colF, colS, storm);
      float dens = mix(densF, densS, storm);

      // rain haze low in the sky during storms
      float rainAmt = smoothstep(0.55, 0.95, p);
      col = mix(col, hor * 0.92, rainAmt * 0.35 * (1.0 - smoothstep(0.0, 0.6, h)));

      // lightning: the clouds glow from inside (brightness capped)
      float fd = length(px - u_flashPos) / u_res.y;
      col += vec3(0.80, 0.86, 1.0) * u_flash * (0.08 + 0.50 * exp(-fd * 3.0) * (0.4 + 0.6 * dens));

      // legibility: behind large text keep the sky dark (white text) or light (dark text)
      float mask = 0.0;
      for (int i = 0; i < 8; i++){
        if (i >= u_nrects) break;
        mask = max(mask, 1.0 - smoothstep(0.0, 96.0, boxDist(px, u_rects[i])));
      }
      vec3 lin = pow(clamp(col, 0.0, 1.0), vec3(2.2));
      float L = dot(lin, vec3(0.2126, 0.7152, 0.0722));
      // targets: 4.5:1 away from the ink switch; right at it only the large-text floor (3.5:1 with margin),
      // which the bare mid-grey sky already meets there, so the clamp barely acts and no box shows
      float nearSwitch = 1.0 - smoothstep(0.03, 0.10, abs(p - ${SKY_DARK_AT.toFixed(2)}));
      float tWhite = mix(0.18, 0.25, nearSwitch);    // white text: sky luminance at most this
      float tDark = mix(0.26, 0.16, nearSwitch);     // dark text: sky luminance at least this
      vec3 darker = lin * min(1.0, tWhite / max(L, 1e-4));
      vec3 lighter = L < tDark ? lin + (1.0 - lin) * ((tDark - L) / (1.0 - L)) : lin;
      lin = mix(lin, mix(lighter, darker, u_inkLight), mask);
      gl_FragColor = vec4(pow(lin, vec3(1.0 / 2.2)), 1.0);
    }`;

  let prog = null, U = {};
  if (gl) {
    const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
    try {
      prog = gl.createProgram();
      gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT));
      gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG));
      gl.linkProgram(prog);
      gl.useProgram(prog);
      const buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      const a = gl.getAttribLocation(prog, "a");
      gl.enableVertexAttribArray(a);
      gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
      for (const name of ["u_res", "u_time", "u_p", "u_drift", "u_flash", "u_flashPos", "u_sun", "u_sunR",
                          "u_rects", "u_nrects", "u_inkLight"]) U[name] = gl.getUniformLocation(prog, name);
    } catch (err) {
      console.warn("Weathery sky: WebGL shader failed, using a flat sky", err);
      prog = null;
    }
  }

  // ---------- state ----------
  const S = {
    p: EMPTY_P, from: EMPTY_P, to: EMPTY_P, t0: 0, dur: 0,
    vel: [0.010, 0], velFrom: [0.010, 0], velTo: [0.010, 0],   // cloud drift, screen heights per second
    slant: 0.15, drift: [0, 0], time: 0, last: now(),
    ink: 0, inkTarget: 0,
    flash: 0, boltAlpha: 0, flashPos: [0, 0], bolt: null, strike: null, nextStrike: Infinity, lastStrike: -Infinity, log: [],
    drops: [], W: 0, H: 0, running: false, booted: false,
  };
  const reduced = () => reduceMQ.matches;

  function windVector(dirDeg, speedKmh) {
    // Meteorological direction = where the wind comes FROM. On screen only left/right shows:
    // wind from the west (270°) pushes the clouds to the right.
    const sign = -Math.sin((dirDeg * Math.PI) / 180);
    const speed = 0.006 + Math.min(speedKmh, 70) * 0.0008;
    const x = Math.abs(sign) < 0.25 ? (sign < 0 ? -0.25 : 0.25) : sign;   // north/south winds still drift a little
    return { vel: [x * speed, 0], slant: Math.sign(x) * Math.min(0.45, 0.08 + speedKmh / 110) };
  }

  function skyColors(p) {   // for the no-WebGL fallback: the same ramp as the shader
    const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
    const grey = smooth(0.12, 0.55, p), dark = smooth(0.35, 0.85, p);
    const zen = mix(mix([143, 200, 238], [154, 167, 178], grey), [42, 51, 61], dark);
    const hor = mix(mix([216, 238, 251], [201, 209, 215], grey), [70, 80, 91], dark);
    const css = (c) => `rgb(${c.map(Math.round).join(",")})`;
    return [css(zen), css(hor)];
  }

  function textRects() {
    const out = [];
    for (const el of document.querySelectorAll(".wy-sky-text")) {
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1 || r.bottom < 0 || r.top > S.H) continue;
      out.push(r.left - 10, r.top - 6, r.width + 20, r.height + 12);
      if (out.length >= 32) break;
    }
    return out;
  }

  // ---------- lightning ----------
  function makeBolt() {
    const W = S.W, H = S.H;
    const narrow = W < 700;
    const x0 = W * (narrow ? 0.2 + Math.random() * 0.7 : 0.48 + Math.random() * 0.48);
    const yEnd = H * (0.32 + Math.random() * 0.28);
    const main = [[x0, -10]];
    let x = x0, y = -10;
    while (y < yEnd) { y += 10 + Math.random() * 16; x += (Math.random() - 0.5) * 30; main.push([x, y]); }
    const branches = [];
    const nb = 1 + Math.floor(Math.random() * 3);
    for (let b = 0; b < nb; b++) {
      const start = main[2 + Math.floor(Math.random() * Math.max(1, main.length - 4))];
      const dir = Math.random() < 0.5 ? -1 : 1;
      let bx = start[0], by = start[1];
      const pts = [[bx, by]];
      const len = 4 + Math.floor(Math.random() * 6);
      for (let i = 0; i < len; i++) { by += 8 + Math.random() * 12; bx += dir * (6 + Math.random() * 14); pts.push([bx, by]); }
      branches.push(pts);
    }
    return { main, branches };
  }

  function startStrike(t) {
    const pulses = Math.random() < 0.55 ? [[0, 0.09, 1.0], [0.19, 0.07, 0.7]] : [[0, 0.10, 1.0]];
    S.bolt = makeBolt();
    S.strike = { t, pulses, end: t + 0.7 };
    S.flashPos = [S.bolt.main[0][0], S.H * 0.16];
    S.lastStrike = t;
    S.log.push({ t: Math.round(t * 1000) / 1000, flickers: pulses.length });
    if (S.log.length > 60) S.log.shift();
  }

  function strikeEnvelope(t) {
    if (!S.strike) return 0;
    let env = 0;
    for (const [start, dur, amp] of S.strike.pulses) {
      const d = t - S.strike.t - start;
      if (d >= 0 && d <= dur) env = Math.max(env, amp * (1 - d / dur));
    }
    if (t > S.strike.end) { S.strike = null; S.bolt = null; }
    return env;
  }

  function scheduleStrike(t) {
    const storm = clamp01((S.p - 0.70) / 0.25);
    const mean = 9 - 5 * storm;                                  // 9 s at 70% down to 4 s at 95%
    const wait = Math.max(3, -Math.log(1 - Math.random()) * mean);
    S.nextStrike = Math.max(t + wait, S.lastStrike + 3);
  }

  // ---------- rain ----------
  function drawFx(dt, t) {
    ctx.clearRect(0, 0, S.W, S.H);
    const amt = smooth(0.55, 0.95, S.p);
    if (!reduced() && amt > 0.01) {
      const want = Math.round(amt * (S.W * S.H) / 2400);
      while (S.drops.length < want) S.drops.push(newDrop(true));
      if (S.drops.length > want) S.drops.length = want;
      const dx = Math.sin(S.slant), dy = Math.cos(S.slant);
      for (const layer of [0, 1]) {
        ctx.beginPath();
        ctx.lineWidth = layer ? 1.4 : 0.9;
        ctx.strokeStyle = `rgba(206,219,233,${(layer ? 0.34 : 0.20) * (0.55 + 0.45 * amt)})`;
        for (const d of S.drops) {
          if (d.layer !== layer) continue;
          d.x += d.v * dt * dx; d.y += d.v * dt * dy;
          if (d.y - d.len > S.H || d.x < -60 || d.x > S.W + 60) Object.assign(d, newDrop(false));
          ctx.moveTo(d.x, d.y);
          ctx.lineTo(d.x - dx * d.len, d.y - dy * d.len);
        }
        ctx.stroke();
      }
    } else if (S.drops.length) {
      S.drops.length = 0;
    }
    if (S.bolt && S.boltAlpha > 0.01) {
      const paths = [S.bolt.main, ...S.bolt.branches];
      for (const [width, color] of [[7, `rgba(190,210,255,${0.25 * S.boltAlpha})`], [1.8, `rgba(255,255,255,${0.95 * S.boltAlpha})`]]) {
        ctx.lineWidth = width; ctx.strokeStyle = color; ctx.lineJoin = "round";
        for (const pts of paths) {
          ctx.beginPath();
          pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
          ctx.stroke();
        }
      }
    }
  }

  function newDrop(anywhere) {
    const layer = Math.random() < 0.6 ? 0 : 1;
    return {
      layer,
      x: Math.random() * (S.W + 120) - 60 - S.slant * 200,
      y: anywhere ? Math.random() * S.H : -Math.random() * 120,
      len: layer ? 18 + Math.random() * 14 : 10 + Math.random() * 8,
      v: layer ? 1050 + Math.random() * 350 : 700 + Math.random() * 250,
    };
  }

  // ---------- frame ----------
  function resize() {
    const W = window.innerWidth, H = Math.max(window.innerHeight, document.documentElement.clientHeight);
    if (W === S.W && H === S.H) return;
    S.W = W; S.H = H;
    const rs = W * H > 1.3e6 ? 0.5 : 0.7;                       // the sky is soft: render it smaller
    glc.width = Math.round(W * rs); glc.height = Math.round(H * rs);
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    fx.width = Math.round(W * dpr); fx.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function frame() {
    const t = now();
    const dt = Math.min(0.1, t - S.last);
    S.last = t;
    resize();

    // tween the chance (and the wind) toward the new prediction
    const k = S.dur > 0 ? clamp01((t - S.t0) / S.dur) : 1;
    const e = easeInOut(k);
    S.p = S.from + (S.to - S.from) * e;
    S.vel = [S.velFrom[0] + (S.velTo[0] - S.velFrom[0]) * e, 0];
    const still = reduced();
    if (!still) {
      S.time += dt;
      S.drift[0] -= S.vel[0] * dt;
    }

    // large text colour follows the sky
    const skyDark = S.p >= SKY_DARK_AT;
    S.inkTarget = skyDark ? 1 : 0;
    S.ink += (S.inkTarget - S.ink) * Math.min(1, dt * 8);
    const want = skyDark ? "dark" : "light";
    if (document.documentElement.dataset.wySky !== want) document.documentElement.dataset.wySky = want;

    // lightning
    if (!still && S.p >= 0.70) {
      if (S.nextStrike === Infinity) S.nextStrike = Math.max(t + 1.2 + Math.random(), S.lastStrike + 3);
      if (t >= S.nextStrike && !S.strike) { startStrike(t); scheduleStrike(t); }
    } else {
      S.nextStrike = Infinity;
    }
    S.flash = 0.55 * strikeEnvelope(t);
    // the bolt line lingers a moment after the flash (a thin line, not a flash of the whole sky)
    S.boltAlpha = S.strike ? Math.max(S.flash / 0.55, 0.6 * Math.exp(-(t - S.strike.t) / 0.22)) : 0;

    if (prog) {
      gl.viewport(0, 0, glc.width, glc.height);
      gl.uniform2f(U.u_res, S.W, S.H);
      gl.uniform1f(U.u_time, S.time);
      gl.uniform1f(U.u_p, S.p);
      gl.uniform2f(U.u_drift, S.drift[0], S.drift[1]);
      gl.uniform1f(U.u_flash, S.flash);
      gl.uniform2f(U.u_flashPos, S.flashPos[0], S.flashPos[1]);
      const narrow = S.W < 700;
      // top-right corner, up and out past the gauge's funnel (the gauge column ends near the right margin)
      gl.uniform2f(U.u_sun, narrow ? S.W * 0.82 : S.W - Math.max(70, S.W * 0.065), S.H * (narrow ? 0.085 : 0.075));
      gl.uniform1f(U.u_sunR, narrow ? 22 : Math.max(26, Math.min(40, S.H * 0.04)));
      const rects = textRects();
      const arr = new Float32Array(32);
      arr.set(rects);
      gl.uniform4fv(U.u_rects, arr);
      gl.uniform1i(U.u_nrects, rects.length / 4);
      gl.uniform1f(U.u_inkLight, S.ink);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    } else {
      const [zen, hor] = skyColors(S.p);
      glc.style.background = `linear-gradient(${zen}, ${hor})`;   // taste-skill-ignore: this IS the sky picture (no-WebGL fallback)
    }
    drawFx(dt, t);

    // keep animating unless the user asked for less motion and nothing is changing
    const busy = k < 1 || Math.abs(S.ink - S.inkTarget) > 0.01;
    if (!still || busy) requestAnimationFrame(frame);
    else S.running = false;
  }

  function wake() {
    if (S.running) return;
    S.running = true;
    S.last = now();
    requestAnimationFrame(frame);
  }

  reduceMQ.addEventListener("change", wake);
  window.addEventListener("resize", wake);

  window.weatherySky = {
    set(cfg) {
      cfg = cfg || {};
      if (cfg.state === "keep") { wake(); return; }
      const target = cfg.state === "result" ? clamp01(+cfg.p) : EMPTY_P;
      const w = windVector(cfg.windDir ?? 250, cfg.windSpeed ?? 10);
      const t = now();
      S.from = S.p; S.to = target; S.t0 = t;
      S.velFrom = S.vel.slice(); S.velTo = w.vel; S.slant = w.slant;
      S.dur = !S.booted && cfg.state !== "result" ? 0 : reduced() ? 0.3 : 2.5;
      S.booted = true;
      wake();
    },
    debug() {
      return { p: +S.p.toFixed(3), target: S.to, sky: document.documentElement.dataset.wySky,
               webgl: !!prog, reduced: reduced(), strikes: S.log.slice() };
    },
  };
})();
