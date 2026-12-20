// MAHJIQ — Uygulama girişi: motoru, masayı ve arayüz düğmelerini birbirine bağlar.

import { Game, STATUS } from './engine/game.js';
import { BoardView } from './ui/boardView.js';
import { faceSVG } from './ui/faces.js';
import { createHinter } from './engine/hint.js';

const $ = (sel) => document.querySelector(sel);

const game = new Game();
const view = new BoardView($('#stage'), game);

const ui = {
  remaining: $('#stat-remaining'),
  matches: $('#stat-matches'),
  splash: $('#splash'),
  confirm: $('#confirm-new'),
  win: $('#win'),
  stuck: $('#stuck'),
  stuckLeft: $('#stuck-left'),
  rotateHint: $('#rotate-hint'),
  info: $('#info'),
  toast: $('#toast'),
};

// İpucu: mantık engine/hint.js'te; burada yalnızca düğme ve gösterim.
const hinter = createHinter();
let toastTimer = null;
function showToast(text) {
  ui.toast.textContent = text;
  ui.toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { ui.toast.hidden = true; }, 2600);
}

/** Süs taşı: oyunun kendi taş çizimiyle (dokunulmaz, ekran okuyucu görmez). */
function decoTile(kind, value, cls = '') {
  return `<div class="deco-tile ${cls}"><div class="face">${faceSVG({ kind, value })}</div></div>`;
}

// Kazanma panelinin üstündeki üç taş
document.querySelector('.win-tiles').innerHTML =
  decoTile('dots', 5, 'w1') + decoTile('dragon', 'green', 'w2') + decoTile('bamboo', 2, 'w3');

function show(el) {
  el.hidden = false;
  const btn = el.querySelector('button');
  if (btn) btn.focus({ preventScroll: true });
}
function hide(el) {
  el.hidden = true;
}

function setStat(el, value, animate) {
  const text = String(value);
  if (el.textContent === text) return;
  el.textContent = text;
  if (animate) {
    // Zorla yeniden ölçme (reflow) yapmadan animasyonu yeniden başlat
    el.classList.remove('bump');
    requestAnimationFrame(() => el.classList.add('bump'));
  }
}

function updateStats(animate = false) {
  setStat(ui.remaining, game.remaining, animate);
  setStat(ui.matches, game.matchesAvailable, animate);
}

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

/** Kazanınca sade konfeti kutlaması (yalnızca transform/opacity; hareket azaltmada yok). */
function celebrate() {
  if (reduceMotion.matches) return;
  // Yalnızca hafif altın tonları (brief: sade altın konfeti)
  const colors = ['#d9a520', '#f6d77a', '#b3171f', '#1e8a5a'];
  const box = document.createElement('div');
  box.className = 'confetti';
  box.setAttribute('aria-hidden', 'true');
  let html = '';
  for (let i = 0; i < 30; i++) {
    const left = Math.random() * 100;
    const dx = (Math.random() - 0.5) * 160;
    const rot = 360 + Math.random() * 540;
    const dur = 1.9 + Math.random() * 1.2;
    const delay = Math.random() * 0.6;
    const c = colors[i % colors.length];
    html += `<i style="left:${left.toFixed(1)}%;background:${c};--dx:${dx.toFixed(0)}px;--rot:${rot.toFixed(0)}deg;--dur:${dur.toFixed(2)}s;--delay:${delay.toFixed(2)}s"></i>`;
  }
  box.innerHTML = html;
  // Pencerenin içine, panelin ARKASINA eklenir: yazı ve düğme hep okunur kalır.
  ui.win.prepend(box);
  setTimeout(() => box.remove(), 3600);
}

game.onChange((ev) => {
  if (ev.type === 'new') {
    // Yeni oyunda ipucu yardımcısı sıfırlanır; dağıtımın kendi çözüm yolu ilk rehber olur.
    hinter.reset(game.solution, game.tiles.length);
    ui.toast.hidden = true;
    updateStats(false);
  }
  if (ev.type === 'match') updateStats(true);
  if (ev.type === 'match' && ev.status === STATUS.WON) {
    setTimeout(() => {
      show(ui.win);
      celebrate();
    }, 350);
  }
  if (ev.type === 'match' && ev.status === STATUS.STUCK) {
    ui.stuckLeft.textContent = String(game.remaining);
    setTimeout(() => show(ui.stuck), 350);
  }
});

function startNewGame() {
  [ui.confirm, ui.win, ui.stuck].forEach(hide);
  game.newGame();
}

// Düğmeler
$('#btn-play').addEventListener('click', () => hide(ui.splash));
$('#btn-new').addEventListener('click', () => {
  // Oyun ortasında yanlışlıkla basılırsa oyun kaybolmasın diye sor.
  const fresh = game.remaining === 144;
  if (fresh || game.status !== STATUS.PLAYING) startNewGame();
  else show(ui.confirm);
});
$('#confirm-yes').addEventListener('click', startNewGame);
$('#confirm-no').addEventListener('click', () => hide(ui.confirm));
$('#win-new').addEventListener('click', startNewGame);
$('#stuck-new').addEventListener('click', startNewGame);
$('#stuck-look').addEventListener('click', () => hide(ui.stuck));
$('#btn-info').addEventListener('click', () => show(ui.info));
$('#btn-hint').addEventListener('click', () => {
  if (game.status === STATUS.WON) return; // oyun bitti: yeni hamle önerilmez
  const h = hinter.hint(game.tiles, game.neighbors); // oyun durumunu değiştirmez
  if (!h) {
    showToast('Şu anda eşleştirilebilecek taş bulunmuyor.');
    return;
  }
  view.showHint(h.pair);
});
$('#info-close').addEventListener('click', () => {
  hide(ui.info);
  $('#btn-info').focus({ preventScroll: true });
});

// Küçük dikey ekranda "yan çevir" önerisi
$('#stage').addEventListener('board-layout', (e) => {
  const portrait = window.innerHeight > window.innerWidth;
  ui.rotateHint.hidden = !(portrait && e.detail.tileWidth < 34);
});

game.newGame();

// ---------- Hız ölçer (yalnızca adres ?hiz ile açılırsa) ----------
// Gerçek cihazda (ör. annenin tableti) ölçüm almak için: https://…/mahjiq/?hiz
// Gösterir: son dokunuştan ekrana süre, son 10 dokunuşun ortancası, Yeni Oyun süresi, kare hızı.
if (new URLSearchParams(location.search).has('hiz')) {
  const box = document.createElement('div');
  box.className = 'perf-meter';
  box.setAttribute('aria-hidden', 'true');
  document.body.appendChild(box);
  const taps = [];
  let lastTap = '–';
  let lastNew = '–';
  let fps = '–';
  const med = (a) => (a.length ? [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)] : '–');
  const render = () => {
    box.textContent = `Dokunma: ${lastTap} ms (ortanca ${med(taps)} ms)\nYeni oyun: ${lastNew} ms\nKare hızı: ${fps} fps`;
  };
  // Dokunma: parmağın değdiği an (event.timeStamp) → değişikliğin çizildiği kare
  document.querySelector('#stage').addEventListener('pointerdown', (e) => {
    const t0 = e.timeStamp;
    requestAnimationFrame(() => requestAnimationFrame(() => {
      lastTap = Math.round(performance.now() - t0);
      taps.push(lastTap);
      if (taps.length > 10) taps.shift();
      render();
    }));
  }, true);
  // Yeni oyun: başlatma → ekranda görünme
  const origNew = game.newGame.bind(game);
  game.newGame = (...args) => {
    const t0 = performance.now();
    const r = origNew(...args);
    requestAnimationFrame(() => requestAnimationFrame(() => {
      lastNew = Math.round(performance.now() - t0);
      render();
    }));
    return r;
  };
  // Kare hızı: son 1 saniyede çizilen kare sayısı
  let frames = 0;
  let since = performance.now();
  const loop = (t) => {
    frames++;
    if (t - since >= 1000) {
      fps = Math.round((frames * 1000) / (t - since));
      frames = 0;
      since = t;
      render();
    }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
  render();
}

// Test ve hata ayıklama için (oyuncu görmez)
window.__mahjiq = { game, view, hinter };

// Çevrimdışı çalışma: service worker
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('./sw.js').catch(() => {});
  });
}
