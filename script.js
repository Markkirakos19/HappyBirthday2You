/* Karina's birthday — plain JavaScript, no dependencies. Personal words live in content.js. */
(() => {
  'use strict';

  const C = window.CONTENT || {};
  const $ = (id) => document.getElementById(id);
  const body = document.body;
  const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
  let reduced = motionQuery.matches;
  const rand = (a, b) => a + Math.random() * (b - a);
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  /* ---------------------------------------------------------------- words */
  $('greeting').textContent = C.greeting;
  $('signature').textContent = C.signature;
  $('hint').textContent = C.letterHint;
  $('surprise').textContent = C.surpriseButton;
  $('restart').textContent = C.restartButton;
  $('letter-text').textContent = C.letter;
  document.querySelectorAll('.env-to').forEach((el) => { el.textContent = C.nickname ? 'for ' + C.nickname : ''; });
  $('envelope').setAttribute('aria-label', `Open the letter for ${C.nickname}: ${C.letterHint}`);
  document.title = C.greeting;

  /* ---------------------------------------------------------------- images */
  const loadImage = (src) => new Promise((resolve) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => resolve(null);
    img.src = src;
  });

  /* ---------------------------------------------------------------- scene layout */
  // fractions of the square rose render: flower head is .66 wide, .61 tall, centred at (.487, .446)
  const LEAVES = [   // t: position down the visible stem, rot: final angle, size: relative to the flower
    { t: 0.10, rot: -68, size: 0.40 },
    { t: 0.22, rot: 62, size: 0.43 },
    { t: 0.50, rot: -50, size: 0.34 },
    { t: 0.62, rot: 48, size: 0.31 },
  ];
  const LEAF_DEW = [[[40, 42, 1], [62, 64, .6]], [[60, 38, .85], [38, 58, .55], [55, 70, .4]], [[44, 50, .9]], [[58, 46, .7]]];
  const PETAL_DEW = [[27.5, 66, 1], [25.5, 49, .55], [51, 64.5, .7], [69, 41, .85], [36.5, 24.5, .5], [64, 72, .6]];

  const leafEls = LEAVES.map((cfg, i) => {
    const leaf = document.createElement('div');
    leaf.className = 'leaf';
    leaf.innerHTML = '<div class="leaf-sway"><img src="assets/leaf.webp" alt=""></div>';
    leaf.style.setProperty('--rot', cfg.rot + 'deg');
    leaf.style.setProperty('--dur', (4.6 + i * 1.15) + 's');
    leaf.style.setProperty('--delay', (1.7 + i * 0.35) + 's');
    LEAF_DEW[i].forEach(([x, y, s]) => leaf.firstChild.appendChild(makeDew(x, y, s)));
    $('leaves').appendChild(leaf);
    return leaf;
  });
  PETAL_DEW.forEach(([x, y, s]) => $('petal-dew').appendChild(makeDew(x, y, s)));

  function makeDew(x, y, scale) {
    const d = document.createElement('i');
    d.className = 'dew';
    d.style.left = x + '%';
    d.style.top = y + '%';
    d.style.setProperty('--s', `calc(var(--flower) * ${(0.034 * scale).toFixed(4)})`);
    d.style.setProperty('--dur', rand(5, 11).toFixed(2) + 's');
    d.style.setProperty('--delay', rand(0, 5).toFixed(2) + 's');
    return d;
  }

  let W = 0, H = 0;
  function layout() {
    W = document.documentElement.clientWidth;
    H = window.innerHeight;
    const side = H <= 500 && W > H;                 // landscape phone: words left, flower right
    let flower, cx, cy, gx, gy, gw, gsize;
    if (side) {
      flower = Math.min(H * 0.74, W * 0.42);
      cx = W * 0.66; cy = H * 0.47;
      gx = W * 0.23; gy = H * 0.36; gw = W * 0.42;
      gsize = clamp(W * 0.052, 28, 46);
    } else {
      gsize = clamp(Math.min(W * 0.105, H * 0.062), 30, 68);
      const twoLines = W < gsize * 10.5;
      const gBottom = 66 + gsize * (twoLines ? 2.25 : 1.15);
      const footer = 118;
      flower = Math.min(W * 0.95, (H - gBottom - footer) * 0.9, H * 0.6, 760);
      flower = Math.max(flower, 170);
      cx = W / 2;
      cy = gBottom + flower * 0.465 + Math.max(0, (H - gBottom - footer - flower * 1.2) * 0.35);
      gx = W / 2; gy = (66 + gBottom) / 2 - 6; gw = W - 24;
    }
    const head = flower / 0.66;
    const root = document.documentElement.style;
    const set = (k, v) => root.setProperty(k, v);
    set('--head', head + 'px'); set('--flower', flower + 'px');
    set('--cx', cx + 'px'); set('--cy', cy + 'px');
    set('--g-x', gx + 'px'); set('--g-y', gy + 'px'); set('--g-w', gw + 'px'); set('--g-size', gsize + 'px');
    set('--foot-w', W * 0.44 + 'px');

    // stem: starts inside the flower and runs off the bottom of the screen
    const stemTop = cy + flower * 0.2;
    const stemH = Math.max(H - stemTop + 20, flower);
    const stemW = stemH * 0.2;
    const stem = document.querySelector('.stem').style;
    stem.left = (cx - stemW * 0.42) + 'px'; stem.top = stemTop + 'px';
    stem.width = stemW + 'px'; stem.height = stemH + 'px';

    // leaves sit on the stem in the space below the flower
    const from = cy + flower * 0.44;
    const span = Math.max(H - from, flower * 0.35);
    leafEls.forEach((el, i) => {
      const y = from + span * LEAVES[i].t;
      const v = clamp(1 - (y - stemTop) / stemH, 0, 1);      // same curve as the rendered stem
      const x = cx - stemW * 0.42 + stemW * (0.5 + (0.16 * Math.sin(v * 3.4) - 0.06) * 0.83);
      el.style.left = x + 'px'; el.style.top = y + 'px';
      el.style.setProperty('--len', (flower * LEAVES[i].size * 0.72) + 'px');
    });
    sizeRose(head);
    particles.resize();
  }

  /* ---------------------------------------------------------------- the rose (bloom frame sequence) */
  const rose = $('rose');
  const roseCtx = rose.getContext('2d');
  const FRAMES = 80;
  const frameUrl = (i) => `assets/bloom/${String(i).padStart(3, '0')}.webp`;
  let finalRose = null, openness = 0;

  /* All frames are downloaded before the bloom starts (small, compressed). Only a short window of them is
     kept decoded, because eighty full-size bitmaps would not fit in a phone's memory. */
  const frames = (() => {
    const AHEAD = 14;
    const blobs = [];                       // compressed files (http)
    const ready = new Map();                // index -> decoded bitmap or image
    const busy = new Set();
    const canFetch = location.protocol.startsWith('http') && 'createImageBitmap' in window;
    let available = false;

    async function preload() {
      let next = 0, failed = 0;
      const worker = async () => {
        while (next < FRAMES && !failed) {
          const i = next++;
          try {
            if (canFetch) {
              const response = await fetch(frameUrl(i));
              if (!response.ok) throw new Error(response.status);
              blobs[i] = await response.blob();
            } else if (!(await loadImage(frameUrl(i)))) throw new Error('missing');
          } catch (e) { failed++; }
        }
      };
      await Promise.all(Array.from({ length: 6 }, worker));
      available = !failed;
      if (available) await Promise.all(Array.from({ length: AHEAD }, (_, i) => decode(i)));
      return available;
    }

    async function decode(i) {
      if (ready.has(i) || busy.has(i)) return;
      busy.add(i);
      try {
        if (canFetch) ready.set(i, await createImageBitmap(blobs[i]));
        else {
          const img = new Image(); img.src = frameUrl(i);
          await img.decode();
          ready.set(i, img);
        }
      } catch (e) { /* a frame that cannot be decoded is simply skipped */ }
      busy.delete(i);
    }

    function release(keep) {
      for (const [i, bitmap] of ready) {
        if (keep(i)) continue;
        if (bitmap.close) bitmap.close();
        ready.delete(i);
      }
    }

    return {
      preload,
      get ok() { return available; },
      get decoded() { return ready.size; },
      // frame i, or the closest earlier one that is ready
      get(i) {
        for (let k = i; k >= 0 && k > i - AHEAD; k--) if (ready.has(k)) return ready.get(k);
        return null;
      },
      advance(i) {
        release((k) => k >= i - 1 && k < i + AHEAD);
        for (let k = i; k < Math.min(i + AHEAD, FRAMES); k++) decode(k);
      },
      rewind() { return available ? Promise.all(Array.from({ length: AHEAD }, (_, i) => decode(i))) : Promise.resolve(); },
      finish() { release(() => false); },
    };
  })();

  function sizeRose(head) {
    const px = Math.round(Math.min(1600, head * Math.min(window.devicePixelRatio || 1, 2)));
    if (px > 0 && rose.width !== px) { rose.width = rose.height = px; drawRose(); }
  }

  function drawRose() {
    const s = rose.width;
    const f = openness * (FRAMES - 1);
    const i = Math.floor(f);
    const k = clamp((f - i - 0.3) * 2.5, 0, 1), mix = k * k * (3 - 2 * k);   // brief blend keeps edges clean
    const a = openness < 1 ? frames.get(i) : finalRose;
    if (!a && openness < 1 && frames.ok) return;        // keep the last picture rather than flash empty
    roseCtx.globalCompositeOperation = 'source-over';
    roseCtx.globalAlpha = 1;
    roseCtx.clearRect(0, 0, s, s);
    roseCtx.imageSmoothingQuality = 'high';
    if (openness >= 1 || !frames.ok) {
      if (finalRose) roseCtx.drawImage(finalRose, 0, 0, s, s);
      return;
    }
    const b = mix > 0.001 ? frames.get(i + 1) : null;
    roseCtx.globalCompositeOperation = 'lighter';       // true cross-fade between neighbouring frames
    roseCtx.globalAlpha = b ? 1 - mix : 1;
    roseCtx.drawImage(a, 0, 0, s, s);
    if (b) { roseCtx.globalAlpha = mix; roseCtx.drawImage(b, 0, 0, s, s); }
  }

  /* ---------------------------------------------------------------- particles (fixed pools, two canvases) */
  const particles = (() => {
    const back = $('fx-back'), front = $('fx-front');
    const bg = back.getContext('2d'), fg = front.getContext('2d');
    const small = Math.min(window.innerWidth, window.innerHeight) < 600;
    const MAX_PETALS = small ? 230 : 380;
    const sprites = [], blurred = [];
    let w = 0, h = 0, time = 0;
    let petalsOn = false, finale = false, finaleTime = 0;

    const glow = makeSprite(32, (c) => {
      const g = c.createRadialGradient(16, 16, 0, 16, 16, 16);
      g.addColorStop(0, 'rgba(255,240,200,1)'); g.addColorStop(0.25, 'rgba(214,179,106,.75)'); g.addColorStop(1, 'rgba(214,179,106,0)');
      c.fillStyle = g; c.fillRect(0, 0, 32, 32);
    });
    const star = makeSprite(48, (c) => {
      c.drawImage(glow, 12, 12, 24, 24);
      c.fillStyle = '#fff4d6'; c.beginPath(); c.moveTo(24, 2);
      c.quadraticCurveTo(25.5, 22.5, 46, 24); c.quadraticCurveTo(25.5, 25.5, 24, 46);
      c.quadraticCurveTo(22.5, 25.5, 2, 24); c.quadraticCurveTo(22.5, 22.5, 24, 2); c.fill();
    });
    function makeSprite(size, paint) {
      const c = document.createElement('canvas'); c.width = c.height = size; paint(c.getContext('2d')); return c;
    }

    const dust = Array.from({ length: small ? 42 : 80 }, () => newDust(true));
    const stars = Array.from({ length: small ? 12 : 22 }, () => ({ x: Math.random(), y: Math.random(), size: rand(8, 20), period: rand(4, 11), phase: rand(0, 11), peak: rand(0.35, 0.9) }));
    const petals = [];

    function newDust(anywhere) {
      return { x: Math.random(), y: anywhere ? Math.random() : 1.05, size: rand(3, 11), speed: rand(0.006, 0.026), sway: rand(0.004, 0.025), phase: rand(0, 6.28), alpha: rand(0.25, 0.85), rate: rand(0.3, 1.1) };
    }

    // depth: 0 far, 1 near. Near petals are drawn in front of everything, a few of them soft and large.
    function spawnPetal(p, midAir) {
      const roll = Math.random();
      const front = roll > (finale ? 0.55 : 0.82);
      const close = front && Math.random() < (finale ? 0.14 : 0.2);   // passes near the camera
      const unit = clamp(Math.min(w, h), 320, 900) / 390;
      const depth = front ? rand(0.6, 1) : rand(0.1, 0.6);
      p.front = front; p.close = close;
      p.size = (close ? rand(80, 130) : finale ? rand(46, 104) : 13 + depth * 26) * Math.sqrt(unit);
      p.kind = Math.floor(Math.random() * 4);
      p.x = rand(-0.1, 1.1) * w;
      p.y = midAir ? rand(0, 0.9) * h : -p.size - rand(0, h * 0.25);
      p.vy = (finale ? rand(34, 105) : rand(18, 46)) * (0.5 + depth) * (h / 800 + 0.3);
      p.vx = rand(-18, 24);
      p.amp = rand(10, 55); p.freq = rand(0.35, 1.1); p.phase = rand(0, 6.28);
      p.angle = rand(0, 6.28); p.spin = rand(-0.9, 0.9); p.flip = rand(0.5, 1.8);
      p.alpha = close ? rand(0.7, 0.9) : front ? rand(0.8, 1) : rand(0.4, 0.9);
      p.age = 0;
      return p;
    }

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      w = window.innerWidth; h = window.innerHeight;
      for (const c of [back, front]) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
      bg.setTransform(dpr, 0, 0, dpr, 0, 0); fg.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    async function load() {
      const imgs = await Promise.all(['a', 'b', 'c', 'd'].map((n) => loadImage(`assets/petal-${n}.webp`)));
      imgs.filter(Boolean).forEach((img) => {
        sprites.push(img);
        // soft-focus copy made once (ctx.filter is not available in every phone browser)
        const tiny = makeSprite(28, (c) => c.drawImage(img, 0, 0, 28, 28));
        blurred.push(makeSprite(112, (c) => { c.imageSmoothingQuality = 'high'; c.drawImage(tiny, 0, 0, 112, 112); }));
      });
    }

    function targetPetals() {
      if (finale) {
        const ramp = clamp(finaleTime / 11, 0, 1);
        return Math.round((reduced ? 0.3 : 1) * (18 + (MAX_PETALS - 18) * Math.pow(ramp, 1.4)));
      }
      return petalsOn ? (reduced ? 4 : small ? 11 : 18) : 0;
    }

    function step(dt) {
      time += dt;
      if (finale) finaleTime += dt;
      const slow = reduced ? 0.3 : 1;
      bg.clearRect(0, 0, w, h); fg.clearRect(0, 0, w, h);

      const boost = finale ? 1.45 : 1;
      for (const d of dust) {
        d.y -= d.speed * dt * slow * boost;
        if (d.y < -0.05) Object.assign(d, newDust(false));
        const x = (d.x + Math.sin(time * d.rate + d.phase) * d.sway) * w;
        bg.globalAlpha = clamp(d.alpha * (0.65 + 0.35 * Math.sin(time * d.rate * 1.7 + d.phase)) * boost, 0, 1);
        const s = d.size * boost;
        bg.drawImage(glow, x - s / 2, d.y * h - s / 2, s, s);
      }
      for (const s of stars) {
        const t = ((time + s.phase) % s.period) / s.period;
        const flash = reduced ? 0.4 : t < 0.18 ? Math.sin((t / 0.18) * Math.PI) : 0;
        if (flash <= 0.01) continue;
        const size = s.size * (0.6 + 0.4 * flash);
        bg.globalAlpha = flash * s.peak;
        bg.drawImage(star, s.x * w - size / 2, s.y * h - size / 2, size, size);
      }

      if (sprites.length) {
        const target = targetPetals();
        // add gradually, a few at a time; in the finale some appear mid-air all over the screen
        for (let n = 0; n < 3 && petals.length < target; n++) petals.push(spawnPetal({}, finale && Math.random() < 0.6));
        for (let i = petals.length - 1; i >= 0; i--) {
          const p = petals[i];
          p.age += dt;
          p.y += p.vy * dt * slow;
          p.x += (p.vx + Math.cos(time * p.freq + p.phase) * p.amp) * dt * slow;
          p.angle += p.spin * dt * slow;
          if (p.y > h + p.size || p.x < -w * 0.2 - p.size || p.x > w * 1.2 + p.size) {
            if (petals.length > target) { petals.splice(i, 1); continue; }
            spawnPetal(p, false);
          }
          const ctx = p.front ? fg : bg;
          const img = (p.close ? blurred : sprites)[p.kind % sprites.length];
          const turn = reduced ? 1 : 0.35 + 0.65 * Math.abs(Math.cos(time * p.flip + p.phase));   // tumbling
          ctx.save();
          ctx.globalAlpha = p.alpha * clamp(p.age / 1.2, 0, 1) * clamp((h + p.size - p.y) / (h * 0.12), 0, 1);
          ctx.translate(p.x, p.y);
          ctx.rotate(p.angle);
          ctx.scale(1, turn);
          ctx.drawImage(img, -p.size / 2, -p.size / 2, p.size, p.size);
          ctx.restore();
        }
      }
      bg.globalAlpha = fg.globalAlpha = 1;
    }

    return {
      load, resize, step,
      drift(on) { petalsOn = on; },
      finale() { finale = true; finaleTime = 0; },
      reset() { finale = false; petalsOn = false; petals.length = 0; },
      get count() { return petals.length; },
      max: MAX_PETALS,
    };
  })();

  /* ---------------------------------------------------------------- one clock for everything (stops when hidden) */
  let queue = [], clock = 0, last = 0, raf = 0, bloom = null;
  const later = (ms, fn) => queue.push({ at: clock + ms, fn });

  function frame(now) {
    const dt = last ? Math.min((now - last) / 1000, 0.1) : 0;
    last = now;
    clock += dt * 1000;
    if (queue.length) {
      const due = queue.filter((q) => q.at <= clock);
      if (due.length) { queue = queue.filter((q) => q.at > clock); due.forEach((q) => q.fn()); }
    }
    if (bloom) {
      const t = clamp((clock - bloom.start) / bloom.duration, 0, 1);
      openness = t * t * (3 - 2 * t) * 0.65 + t * 0.35;     // gentle start and finish, never stalls
      if (t >= 1) openness = 1;
      else frames.advance(Math.floor(openness * (FRAMES - 1)));
      drawRose();
      if (t >= 1) { bloom = null; frames.finish(); onBloomed(); }
    }
    particles.step(dt);
    raf = requestAnimationFrame(frame);
  }

  document.addEventListener('visibilitychange', () => {
    body.classList.toggle('paused', document.hidden);
    if (document.hidden) { cancelAnimationFrame(raf); raf = 0; music.suspend(); }
    else if (!raf) { last = 0; raf = requestAnimationFrame(frame); music.resume(); }
  });

  /* ---------------------------------------------------------------- the story: arrival → bloom → greeting → discovery */
  const PHASES = ['run', 'stem-up', 'bud-up', 'bloomed', 'settle', 'dewy', 'greeted', 'ui', 'ready', 'finale'];
  const add = (c) => () => body.classList.add(c);

  function onBloomed() {
    body.classList.add('settle');
    later(1800, () => { body.classList.remove('settle'); body.classList.add('bloomed'); });
    later(600, () => { body.classList.add('dewy'); particles.drift(true); });
    later(1200, add('greeted'));
    later(2600, add('ui'));
    later(4800, add('ready'));
  }

  let story = 0;
  async function startStory() {
    const mine = ++story;
    queue = []; bloom = null;
    body.classList.remove(...PHASES);
    leafEls.forEach((el) => el.classList.remove('open'));
    openness = 0;
    if (!reduced) await frames.rewind();
    if (mine !== story) return;
    openness = reduced || !frames.ok ? 1 : 0;
    drawRose();
    void body.offsetWidth;
    body.classList.add('run');
    if (reduced) {                      // simplified: one gentle fade
      body.classList.add('stem-up', 'bud-up');
      leafEls.forEach((el) => el.classList.add('open'));
      later(1400, () => { frames.finish(); onBloomed(); });
      return;
    }
    // stem, leaves and bud arrive together and the bloom begins while they are still moving
    later(300, () => {
      body.classList.add('stem-up', 'bud-up');
      leafEls.forEach((el) => el.classList.add('open'));
      if (frames.ok) bloom = { start: clock, duration: 6000 };
      else later(2600, onBloomed);
    });
  }

  /* ---------------------------------------------------------------- music */
  const music = (() => {
    const button = $('music'), toast = $('toast');
    const volume = clamp(Number(C.musicVolume ?? 0.55), 0, 1);
    let audio = null, ctx = null, gain = null, wanted = false, fadeTimer = 0, pauseTimer = 0;

    function setup() {
      audio = new Audio();
      audio.loop = true;
      audio.preload = 'auto';
      audio.addEventListener('error', unavailable);
      audio.src = C.music;
      // Web Audio fades work on iPhone (which ignores audio.volume); not usable from file://
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC && location.protocol.startsWith('http')) {
        try {
          ctx = new AC(); gain = ctx.createGain(); gain.gain.value = 0;
          ctx.createMediaElementSource(audio).connect(gain).connect(ctx.destination);
        } catch (e) { ctx = null; gain = null; }
      }
      if (!gain) audio.volume = 0;
    }

    function fade(to, seconds) {
      clearInterval(fadeTimer);
      if (gain) {
        const t = ctx.currentTime;
        gain.gain.cancelScheduledValues(t);
        gain.gain.setValueAtTime(gain.gain.value, t);
        gain.gain.linearRampToValueAtTime(to, t + seconds);
        return;
      }
      const from = audio.volume, start = performance.now();
      fadeTimer = setInterval(() => {
        const k = clamp((performance.now() - start) / (seconds * 1000), 0, 1);
        audio.volume = clamp(from + (to - from) * k, 0, 1);
        if (k >= 1) clearInterval(fadeTimer);
      }, 40);
    }

    function show(playing) {
      button.classList.toggle('playing', playing);
      button.setAttribute('aria-pressed', String(playing));
      button.setAttribute('aria-label', playing ? 'Pause music' : 'Play music');
    }

    function unavailable() {
      wanted = false; show(false);
      toast.textContent = 'Music is not available right now';
      clearTimeout(unavailable.timer);
      unavailable.timer = setTimeout(() => { toast.textContent = ''; }, 3500);
    }

    async function play() {
      clearTimeout(pauseTimer);
      if (!audio || audio.error) { if (ctx) ctx.close().catch(() => {}); ctx = gain = null; setup(); }
      wanted = true; show(true);
      try {
        if (ctx && ctx.state !== 'running') ctx.resume().catch(() => {});
        await audio.play();
        if (wanted) fade(volume, 2.5); else audio.pause();
      } catch (e) {
        if (e.name !== 'AbortError') unavailable();   // AbortError = paused again before it started
      }
    }

    function stop() {
      wanted = false; show(false);
      if (!audio) return;
      fade(0, 1.2);
      pauseTimer = setTimeout(() => audio.pause(), 1250);
    }

    button.addEventListener('click', () => (wanted ? stop() : play()));

    return {
      suspend() { if (audio) audio.pause(); },
      resume() { if (audio && wanted) audio.play().then(() => fade(volume, 1)).catch(() => { wanted = false; show(false); }); },
    };
  })();

  /* ---------------------------------------------------------------- the hidden letter */
  const letter = (() => {
    const env = $('envelope'), float = $('float'), mail = $('mail'), flyer = $('flyer');
    const paper = $('letter'), slot = $('slot'), veil = $('veil'), textBox = $('letter-body');
    const inertWhenOpen = [$('app'), mail, $('music')];
    let state = 'closed', anims = [], token = 0, restPose = 'none';

    const fullTime = () => (reduced ? 450 : 2800);

    /* Builds the whole journey as one timeline. Opening plays it forwards, closing plays it backwards. */
    function build() {
      const duration = fullTime();
      const options = { duration, fill: 'both', easing: 'linear' };
      const run = (el, frames) => { const a = el.animate(frames, options); a.pause(); return a; };

      // resting place of the floating envelope, measured without its idle transform
      const b = env.getBoundingClientRect();
      const rest = { x: b.left + (b.width - float.offsetWidth) / 2, y: b.top, w: float.offsetWidth, h: float.offsetHeight };
      Object.assign(flyer.style, { left: rest.x + 'px', top: rest.y + 'px', width: rest.w + 'px', height: rest.h + 'px' });

      const L = slot.getBoundingClientRect();
      const scale = clamp(Math.min((L.width * 0.78) / rest.w, (L.height * 0.5) / rest.h), 1.6, 4.4);
      const target = { x: L.left + L.width / 2, y: L.top + Math.min(L.height * 0.5, L.height - rest.h * scale / 2) };
      const dx = target.x - (rest.x + rest.w / 2), dy = target.y - (rest.y + rest.h / 2);
      const at = (fx, fy, s) => `translate(${dx * fx}px, ${dy * fy}px) rotate(0deg) scale(${s})`;
      // where the paper is once it has slid out of the envelope
      const pw = rest.w * 0.86 * scale, ph = rest.h * 0.82 * scale;
      const px = target.x - pw / 2, py = target.y - ph / 2 - rest.h * scale * 0.62;
      const fromPaper = `translate(${px - L.left}px, ${py - L.top}px) scale(${pw / L.width}, ${ph / L.height})`;

      if (reduced) {
        return [
          run(flyer, [{ opacity: 1, transform: restPose }, { opacity: 0, transform: restPose }]),
          run(paper, [{ opacity: 0, transform: 'translate(8px, 10px)' }, { opacity: 1, transform: 'none' }]),
          run(veil, [{ opacity: 0 }, { opacity: 1 }]),
        ];
      }

      const lift = 'cubic-bezier(.4,0,.3,1)';
      const list = [
        run(flyer, [
          { offset: 0, transform: restPose, opacity: 1, filter: 'drop-shadow(0 0 0px rgba(214,179,106,0))', easing: lift },
          { offset: 0.11, transform: 'translate(-2px, -20px) rotate(-5deg) scale(1.12)', filter: 'drop-shadow(0 0 8px rgba(214,179,106,.7))', easing: 'cubic-bezier(.45,0,.2,1)' },
          { offset: 0.30, transform: at(0.46, 0.58, 1 + (scale - 1) * 0.45), filter: 'drop-shadow(0 0 22px rgba(214,179,106,.95))', easing: 'cubic-bezier(.3,.3,.2,1)' },
          { offset: 0.48, transform: at(1, 1, scale), filter: 'drop-shadow(0 0 16px rgba(214,179,106,.8))' },
          { offset: 0.78, transform: at(1, 1, scale), opacity: 1 },
          { offset: 0.92, transform: `translate(${dx}px, ${dy + 40}px) rotate(0deg) scale(${scale * 0.94})`, opacity: 0 },
          { offset: 1, transform: `translate(${dx}px, ${dy + 48}px) rotate(0deg) scale(${scale * 0.92})`, opacity: 0, filter: 'drop-shadow(0 0 0px rgba(214,179,106,0))' },
        ]),
        run($('env-flap'), [
          { offset: 0, transform: 'rotateX(0deg)', zIndex: 3 }, { offset: 0.46, transform: 'rotateX(0deg)', zIndex: 3, easing: 'ease-in' },
          { offset: 0.54, transform: 'rotateX(90deg)', zIndex: 3 }, { offset: 0.541, transform: 'rotateX(90deg)', zIndex: 0, easing: 'ease-out' },
          { offset: 0.62, transform: 'rotateX(178deg)', zIndex: 0 }, { offset: 1, transform: 'rotateX(178deg)', zIndex: 0 },
        ]),
        run($('env-seal'), [{ offset: 0, opacity: 1 }, { offset: 0.40, opacity: 1 }, { offset: 0.48, opacity: 0 }, { offset: 1, opacity: 0 }]),
        run($('env-to'), [{ offset: 0, opacity: 1 }, { offset: 0.56, opacity: 1 }, { offset: 0.66, opacity: 0 }, { offset: 1, opacity: 0 }]),
        run($('env-paper'), [
          { offset: 0, transform: 'translateY(0)' }, { offset: 0.60, transform: 'translateY(0)', easing: 'cubic-bezier(.4,0,.2,1)' },
          { offset: 0.74, transform: 'translateY(-76%)' }, { offset: 0.76, transform: 'translateY(-76%)', opacity: 1 },
          { offset: 0.80, transform: 'translateY(-76%)', opacity: 0 }, { offset: 1, transform: 'translateY(-76%)', opacity: 0 },
        ]),
        run(paper, [
          { offset: 0, transform: fromPaper, opacity: 0 }, { offset: 0.73, transform: fromPaper, opacity: 0 },
          { offset: 0.76, transform: fromPaper, opacity: 1, easing: 'cubic-bezier(.5,0,.15,1)' },
          { offset: 1, transform: 'translate(0px, 0px) scale(1, 1)', opacity: 1 },
        ]),
        run(veil, [{ offset: 0, opacity: 0 }, { offset: 0.2, opacity: 0 }, { offset: 0.85, opacity: 1 }, { offset: 1, opacity: 1 }]),
      ];
      flyer.querySelectorAll('.burst').forEach((dot, i) => {
        const a = (i / 6) * Math.PI * 2 + 0.4, r = rest.w * (0.62 + (i % 3) * 0.13);
        const end = `translate(${Math.cos(a) * r}px, ${Math.sin(a) * r}px) scale(.3)`;
        list.push(run(dot, [
          { offset: 0, opacity: 0, transform: 'translate(0,0) scale(1)' }, { offset: 0.44 + i * 0.012, opacity: 0, transform: 'translate(0,0) scale(1)' },
          { offset: 0.55 + i * 0.012, opacity: 1 }, { offset: 0.74 + i * 0.012, opacity: 0, transform: end }, { offset: 1, opacity: 0, transform: end },
        ]));
      });
      return list;
    }

    function clearAnims() { anims.forEach((a) => a.cancel()); anims = []; }

    function playTimeline(direction) {
      const mine = ++token;
      anims.forEach((a) => { a.playbackRate = direction; a.play(); });
      return Promise.all(anims.map((a) => a.finished)).then(() => mine === token, () => false);
    }

    async function open() {
      if (state !== 'closed' || body.classList.contains('finale')) return;
      state = 'opening';
      env.classList.add('away');                          // pauses the float exactly where it is
      restPose = getComputedStyle(float).transform;
      env.setAttribute('aria-expanded', 'true');
      mail.classList.add('quiet', 'busy');
      inertWhenOpen.forEach((el) => { el.inert = true; });
      flyer.hidden = veil.hidden = paper.hidden = false;
      paper.classList.add('text-hidden');
      textBox.scrollTop = 0;
      clearAnims();
      anims = build();
      paper.focus({ preventScroll: true });
      if (!(await playTimeline(1))) return;
      state = 'open';
      flyer.hidden = true;
      paper.classList.remove('text-hidden');
      $('close').focus({ preventScroll: true });
    }

    async function close() {
      if (state !== 'open') return;
      state = 'closing';
      paper.focus({ preventScroll: true });
      paper.classList.add('text-hidden');                 // 1. words fade
      await new Promise((r) => setTimeout(r, 380));
      flyer.hidden = false;
      if (!(await playTimeline(-1))) return;              // 2–6. the same journey, backwards
      state = 'closed';
      env.classList.remove('away'); mail.classList.remove('busy');   // idle float resumes from the same pose
      env.setAttribute('aria-expanded', 'false');
      flyer.hidden = veil.hidden = paper.hidden = true;
      clearAnims();
      inertWhenOpen.forEach((el) => { el.inert = false; });
      env.focus({ preventScroll: true });
    }

    // rotating the phone / resizing: rebuild the path so it still starts and ends in the right places
    function refit() {
      if (state === 'closed' || !anims.length) return;
      const time = anims[0].currentTime, rate = anims[0].playbackRate;
      const running = anims.some((a) => a.playState === 'running');
      const progress = clamp(Number(time) / anims[0].effect.getTiming().duration, 0, 1);
      const old = anims;
      anims = build();
      anims.forEach((a) => { a.currentTime = progress * fullTime(); });
      if (running) {
        const direction = rate;
        playTimeline(direction).then((ok) => { if (ok) (direction > 0 ? settleOpen : settleClosed)(); });
      } else if (state === 'open') {
        anims.forEach((a) => a.finish());
      }
      old.forEach((a) => a.cancel());
    }
    function settleOpen() {
      state = 'open'; flyer.hidden = true; paper.classList.remove('text-hidden'); $('close').focus({ preventScroll: true });
    }
    function settleClosed() {
      state = 'closed'; env.classList.remove('away'); mail.classList.remove('busy'); env.setAttribute('aria-expanded', 'false');
      flyer.hidden = veil.hidden = paper.hidden = true; clearAnims();
      inertWhenOpen.forEach((el) => { el.inert = false; }); env.focus({ preventScroll: true });
    }

    env.setAttribute('aria-expanded', 'false');
    env.addEventListener('click', open);
    $('close').addEventListener('click', close);
    document.addEventListener('keydown', (e) => {
      if (state === 'closed') return;
      if (e.key === 'Escape') { e.preventDefault(); close(); return; }
      if (e.key !== 'Tab') return;                        // keep keyboard focus inside the letter
      const items = [$('close'), textBox];
      const i = items.indexOf(document.activeElement);
      e.preventDefault();
      items[i < 0 ? 0 : (i + (e.shiftKey ? items.length - 1 : 1)) % items.length].focus();
    });

    return { refit, forget() { mail.classList.remove('quiet'); }, get state() { return state; } };
  })();

  /* ---------------------------------------------------------------- final surprise and restart */
  $('surprise').addEventListener('click', () => {
    if (body.classList.contains('finale') || letter.state !== 'closed') return;
    body.classList.add('finale');
    particles.finale();
    $('app').inert = true; $('mail').inert = true;
    later(reduced ? 600 : 3500, () => { $('restart').hidden = false; $('restart').focus({ preventScroll: true }); });
  });

  $('restart').addEventListener('click', () => {
    $('restart').hidden = true;
    $('app').inert = false; $('mail').inert = false;
    particles.reset();
    letter.forget();
    // snap back to the opening darkness without playing everything in reverse
    body.classList.add('snap');
    startStory();                        // removes the old classes straight away, then waits for the first frames
    void body.offsetWidth;
    body.classList.remove('snap');
    $('music').focus({ preventScroll: true });
  });

  /* ---------------------------------------------------------------- go */
  let resizeFrame = 0;
  window.addEventListener('resize', () => {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(() => { layout(); letter.refit(); });
  });
  motionQuery.addEventListener?.('change', (e) => { reduced = e.matches; });

  async function init() {
    layout();
    raf = requestAnimationFrame(frame);
    const [b] = await Promise.all([
      loadImage('assets/rose.webp'), frames.preload(), particles.load(),
      ...['stem', 'leaf'].map((n) => loadImage(`assets/${n}.webp`)),
    ]);
    finalRose = b || null;
    body.classList.remove('loading');
    startStory();
  }

  // read-only peek used for testing
  window.__gift = { get letter() { return letter.state; }, get petals() { return particles.count; }, maxPetals: particles.max, get openness() { return openness; }, get decoded() { return frames.decoded; }, get queued() { return queue.length; } };

  init();
})();
