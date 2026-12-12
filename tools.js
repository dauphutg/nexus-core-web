/* NEXUS CORE free gold tools (13/12/2026): lot size, risk:reward, sessions clock.
   Pages carry their texts in <script type="application/json" id="tool-cfg"> (CSP: no inline script runs). */
(function () {
  'use strict';
  var cfgEl = document.getElementById('tool-cfg');
  if (!cfgEl) return;
  var cfg; try { cfg = JSON.parse(cfgEl.textContent); } catch (e) { return; }
  var L = cfg.L || {}, lang = cfg.lang || 'en';
  var loc = { en: 'en-GB', ar: 'ar-SA-u-nu-latn', vi: 'vi-VN', 'zh-hant': 'zh-TW' }[lang] || 'en-GB';
  function $(id) { return document.getElementById(id); }
  function num(id) { var v = parseFloat(String(($(id) || {}).value || '').replace(',', '.')); return isFinite(v) ? v : NaN; }
  function fmt(v, d) { return isFinite(v) ? v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }) : '–'; }
  function set(id, t) { var e = $(id); if (e) e.textContent = t; }
  function save(keys) { try { keys.forEach(function (k) { localStorage.setItem('nc_tool_' + k, $(k).value); }); } catch (e) {} }
  function load(keys) { try { keys.forEach(function (k) { var v = localStorage.getItem('nc_tool_' + k); if (v !== null && $(k)) $(k).value = v; }); } catch (e) {} }
  var PIP = 0.1;          // 1 pip on XAUUSD = $0.10 price move
  // ---------- lot size ----------
  function lot() {
    var keys = ['t-bal', 't-risk', 't-stop', 't-cs'];
    function run() {
      var bal = num('t-bal'), r = num('t-risk'), stop = num('t-stop'), cs = num('t-cs') || 100;
      var riskAmt = bal * r / 100, perPipLot = PIP * cs;          // $ per pip for 1.00 lot
      var lots = riskAmt / (stop * perPipLot);
      var lotsDown = Math.floor(lots * 100 + 1e-9) / 100;
      set('o-risk', '$' + fmt(riskAmt, 2));
      set('o-lot', isFinite(lots) && lots > 0 ? fmt(lotsDown, 2) : '–');
      set('o-pip', '$' + fmt(perPipLot, 2));
      set('o-pipyou', isFinite(lotsDown) && lotsDown > 0 ? '$' + fmt(perPipLot * lotsDown, 2) : '–');
      set('o-real', isFinite(lotsDown) && lotsDown > 0 ? '$' + fmt(perPipLot * lotsDown * stop, 2) : '–');
      set('o-warn', lotsDown <= 0 && isFinite(lots) ? (L.too_small || '') : '');
      save(keys);
    }
    load(keys); keys.forEach(function (k) { $(k).addEventListener('input', run); }); run();
  }
  // ---------- risk : reward ----------
  function rr() {
    var keys = ['t-entry', 't-sl', 't-tp', 't-lots', 't-cs2'];
    function run() {
      var e = num('t-entry'), s = num('t-sl'), t = num('t-tp'), lots = num('t-lots'), cs = num('t-cs2') || 100;
      var side = (t > e && s < e) ? (L.buy || 'BUY') : (t < e && s > e) ? (L.sell || 'SELL') : '';
      var riskP = Math.abs(e - s) / PIP, rewP = Math.abs(t - e) / PIP;
      var ok = side !== '';
      set('o-side', ok ? side : (L.bad || ''));
      set('o-rp', ok ? fmt(riskP, 0) : '–'); set('o-wp', ok ? fmt(rewP, 0) : '–');
      set('o-r', ok && riskP > 0 ? '1 : ' + fmt(rewP / riskP, 2) : '–');
      set('o-ru', ok && lots > 0 ? '$' + fmt(riskP * PIP * cs * lots, 2) : '–');
      set('o-wu', ok && lots > 0 ? '$' + fmt(rewP * PIP * cs * lots, 2) : '–');
      set('o-be', ok && riskP > 0 ? fmt(100 / (1 + rewP / riskP), 1) + '%' : '–');
      save(keys);
    }
    load(keys); keys.forEach(function (k) { $(k).addEventListener('input', run); }); run();
  }
  // ---------- sessions clock ----------
  function zoneOffset(tz, d) {            // minutes east of UTC for zone tz at instant d
    var p = {}; new Intl.DateTimeFormat('en-US', { timeZone: tz, hour12: false, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' })
      .formatToParts(d).forEach(function (x) { p[x.type] = x.value; });
    var asUtc = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second);
    return Math.round((asUtc - d.getTime()) / 60000);
  }
  function zoned(tz, y, m, d, h) {        // instant of local time h:00 on y-m-d in zone tz
    var guess = Date.UTC(y, m, d, h); var off = zoneOffset(tz, new Date(guess));
    var t = guess - off * 60000; var off2 = zoneOffset(tz, new Date(t));
    return new Date(guess - off2 * 60000);
  }
  function localDate(tz, d) {
    var p = {}; new Intl.DateTimeFormat('en-US', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit', weekday: 'short' })
      .formatToParts(d).forEach(function (x) { p[x.type] = x.value; });
    return { y: +p.year, m: +p.month - 1, d: +p.day, wd: p.weekday };
  }
  var SESS = [['asia', 'Asia/Tokyo', 9, 18], ['london', 'Europe/London', 8, 17], ['ny', 'America/New_York', 8, 17]];
  function hm(d) { return d.toLocaleTimeString(loc, { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }); }
  function dur(ms) { var m = Math.max(0, Math.round(ms / 60000)); var h = Math.floor(m / 60); return (h ? h + (L.h || 'h') + ' ' : '') + (m % 60) + (L.m || 'm'); }
  function window_(tz, from, to, now) {    // current or next weekday window [start,end]
    for (var k = -1; k < 8; k++) {
      var base = new Date(now.getTime() + k * 86400000), ld = localDate(tz, base);
      if (ld.wd === 'Sat' || ld.wd === 'Sun') continue;
      var s = zoned(tz, ld.y, ld.m, ld.d, from), e = zoned(tz, ld.y, ld.m, ld.d, to);
      if (e > now) return [s, e];
    }
    return null;
  }
  function goldOpen(now) {                 // Sun 18:00 – Fri 17:00 New York, daily break 17:00–18:00
    var ld = localDate('America/New_York', now), h = +new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: '2-digit', hour12: false }).format(now) % 24;
    if (ld.wd === 'Sat') return false;
    if (ld.wd === 'Sun') return h >= 18;
    if (ld.wd === 'Fri') return h < 17;
    return h !== 17;
  }
  function clock() {
    var tzName = ''; try { tzName = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
    set('c-tz', tzName);
    function tick() {
      var now = new Date();
      set('c-now', now.toLocaleTimeString(loc, { hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }));
      SESS.forEach(function (s) {
        var w = window_(s[1], s[2], s[3], now), row = $('s-' + s[0]);
        if (!w || !row) return;
        var open = w[0] <= now && now < w[1];
        row.className = 'sess ' + (open ? 'on' : 'off');
        set('s-' + s[0] + '-t', hm(w[0]) + '–' + hm(w[1]));
        set('s-' + s[0] + '-st', open ? (L.open || 'Open') + (L.sep || ', ') + (L.closes_in || 'closes in') + ' ' + dur(w[1] - now)
                                        : (L.closed || 'Closed') + (L.sep || ', ') + (L.opens_in || 'opens in') + ' ' + dur(w[0] - now));
      });
      var g = goldOpen(now);
      set('c-gold', g ? (L.gold_open || 'Gold market open') : (L.gold_closed || 'Gold market closed'));
      var ge = $('c-goldbox'); if (ge) ge.className = 'card gold-state ' + (g ? 'on' : 'off');
    }
    tick(); setInterval(tick, 1000);
    fetch('/data/nhap/nen-h1.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
      var i = j.c.length - 1; if (i < 0) return;
      var t = new Date((j.t[i] + 3600) * 1000);
      set('c-px', fmt(j.c[i], 2)); set('c-pxt', (L.as_of || 'hourly close') + ' ' + t.toLocaleString(loc, { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }));
    }).catch(function () {});
  }
  ({ lot: lot, rr: rr, clock: clock }[cfg.tool] || function () {})();
})();
