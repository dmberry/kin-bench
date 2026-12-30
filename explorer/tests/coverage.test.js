// node tests/coverage.test.js : every view, in every language pack, with nothing of the page's own wording left in English.
// Opens the explorer on the invented family of fixture.js in a browser without a window (Google Chrome, where it is
// installed; the check is passed over where it is not). The fixture marks a family's own words with ¤; whatever else
// the page shows that the pack did not put into its language is listed, and the check fails.
'use strict';
var fs = require('fs'), path = require('path'), os = require('os');
var CHROME = [process.env.CHROME, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']
  .filter(function (p) { return p && fs.existsSync(p); })[0];
if (!CHROME) { console.log('coverage: no browser found, not run'); process.exit(0); }

var top = path.join(__dirname, '..'), data = require('./fixture.js');
var packs = fs.readdirSync(path.join(top, 'lang')).filter(function (f) { return /\.js$/.test(f); }).map(function (f) { return f.replace(/\.js$/, ''); });
var only = process.argv[2];
if (only) packs = packs.filter(function (c) { return c === only; });
var VIEWS = ['overview', 'pedigree', 'fan', 'relation&a=me&b=cous2', 'people', 'surnames', 'households', 'map', 'places', 'burials', 'photos', 'research', 'checks', 'sources',
  'person&p=gf', 'person&p=ggf', 'person&p=me', 'person&p=mgm', 'pedigree&p=gf&side=father', 'relation&a=me&b=hf',
  'person&p=fa&do=me', 'people&do=me', 'overview&do=me', 'pedigree&do=me', 'person&p=cous2&do=me', 'person&p=husb', 'burials&side=mother', 'map&side=father', 'photos&do=pick', 'help'];
// what may stay as it is: names of things, and the family's own words
// Also the wording of a record's own cells, which the fixture cannot mark: a census reference as a tree file gives it, and
// a date as a researcher writes it in a fact ("3 Mar 1870"). A date the page writes out itself has the month in full.
var PLAIN = /Kin bench|OpenStreetMap|example\.org|https?:\/\/\S+|S\d+: Class: \w+; Piece: \w+; Folio: \w+; Page: \w+|\bRG\d+\b|\bS\d+\b|\bL\d+\b|\b\d{1,2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}\b/g;
var IDS = Object.keys(data.people);
function own(s) { return IDS.indexOf(s) >= 0 ? '' : s.replace(/¤[^\s,;:()'’"]+/g, '').replace(PLAIN, ''); }

// In the page: bring up what only a visitor's hand brings up, then list what the pack did not have.
// "&do=me" in the address says who the visitor is first, so relationships are worded as "your ...".
function act() {
  function fire(el, type) { if (el) el.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true, view: window, detail: 1 })); }
  var me = /[#&]do=me/.test(location.hash);
  setTimeout(function () { if (me) fire(document.querySelector('[data-me]'), 'click'); }, 500);
  setTimeout(function () {
    var i = document.querySelector('.pbox .todo-i, .todo-i');
    fire(i, 'mouseover'); fire(i, 'mouseenter'); fire(i, 'click');                       // a person's card
    fire(document.querySelector('.km-mark'), 'click');                                    // the people at a place on the map
    fire(document.querySelector('.chip.has-def'), 'click');                               // a surname's entry
    if (/[#&]do=pick/.test(location.hash)) { fire(document.querySelector('[data-pk="place"]'), 'click'); setTimeout(function () { fire(document.querySelector('[data-ptheme]'), 'click'); }, 200); }
  }, 1000);
  setTimeout(function () {
    var p = document.createElement('pre');
    p.id = 'missed'; p.setAttribute('data-own-words', '');
    p.textContent = JSON.stringify(Object.keys(window.KinLang.missed));
    document.body.appendChild(p);
  }, 2300);
}

var spawn = require('child_process').spawn;
function open(url) {      // the page as the browser leaves it
  return new Promise(function (done) {
    var out = '', c = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-first-run', '--window-size=1300,900', '--virtual-time-budget=5000', '--dump-dom', url], { stdio: ['ignore', 'pipe', 'ignore'] });
    c.stdout.on('data', function (d) { out += d; });
    c.on('close', function () { done(out); });
    c.on('error', function () { done(''); });
  });
}
async function cover(code) {
  var dir = fs.mkdtempSync(path.join(os.tmpdir(), 'kin-cover-'));
  ['css', 'js', 'lang'].forEach(function (d) { fs.cpSync(path.join(top, d), path.join(dir, d), { recursive: true }); });
  fs.mkdirSync(path.join(dir, 'data'));
  fs.writeFileSync(path.join(dir, 'data', 'family.js'), 'window.KIN_DATA = ' + JSON.stringify(data) + ';');
  fs.writeFileSync(path.join(dir, 'index.html'), fs.readFileSync(path.join(top, 'index.html'), 'utf8')
    .replace('<!-- kin:langs -->', '<script>window.KIN_LANGS=' + JSON.stringify([code, 'en']) + ';</script><script src="lang/' + code + '.js"></script>')
    .replace('</body>', '<script>(' + String(act) + ')();</script></body>'));
  var left = {}, queue = VIEWS.slice();
  async function worker() {
    for (var v = queue.shift(); v; v = queue.shift()) {
      var m = /<pre id="missed"[^>]*>([\s\S]*?)<\/pre>/.exec(await open('file://' + dir + '/index.html#tab=' + v));
      if (!m) { left['(the view "' + v + '" did not open)'] = [v]; continue; }
      var view = v;
      JSON.parse(m[1].replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&#39;/g, "'").replace(/&amp;/g, '&')).forEach(function (s) {
        if (/[A-Za-z]{2,}/.test(own(s))) (left[s] = left[s] || []).push(view);
      });
    }
  }
  await Promise.all([worker(), worker(), worker(), worker(), worker()]);
  fs.rmSync(dir, { recursive: true, force: true });
  var list = Object.keys(left).sort();
  if (!list.length) { console.log('coverage: ' + code + ' covers all ' + VIEWS.length + ' views'); return true; }
  console.log('coverage: ' + code + ' leaves ' + list.length + ' pieces of wording in English:');
  list.forEach(function (s) { console.log('  ' + JSON.stringify(s) + '   [' + left[s][0].replace(/&.*/, '') + ']'); });
  return false;
}
(async function () {
  var ok = true;
  for (var i = 0; i < packs.length; i++) ok = (await cover(packs[i])) && ok;
  process.exit(ok ? 0 : 1);
})();
