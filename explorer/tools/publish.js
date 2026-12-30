#!/usr/bin/env node
/*
 * publish.js - lock the family data with a passphrase, for a copy of the explorer on the web.
 *
 *   node kin/explorer/tools/publish.js    run inside a family repository; asks for the passphrase twice, without showing it
 *   ... --hide-living                     living people as "Living", without dates, facts or photos
 *   ... --site ../my-family-site          write family.enc there, with a copy of the page's files
 *                                         (index.html, css/, js/), for a repository that holds only the site
 *
 * Reads _local/data/family.js in the family repository (run tools/export_data.py first) and the photos it names, puts the photos
 * inside the data, compresses it, and encrypts it into family.enc beside index.html:
 * AES-256-GCM, the key from the passphrase by PBKDF2-SHA-256 with a fresh salt. The page asks a
 * visitor for the passphrase and decrypts in their browser (js/app.js). family.enc is the only
 * file with family data in it that is meant to be committed.
 *
 * The file can be downloaded by anyone who has the address, so the passphrase is what protects
 * it: four or more unrelated words. A new passphrase means running this again and publishing.
 * Node's own modules only.
 */
'use strict';
const fs = require('fs'), path = require('path'), zlib = require('zlib'), crypto = require('crypto');

const CODE = path.resolve(__dirname, '..');             // the explorer's own files
// The family repository: the folder above here that holds kin.yaml and family/. Its _local/ holds the
// exported data, and kin.yaml its settings.
function familyRepo() {
  if (process.env.KIN_FAMILY) return path.dirname(path.resolve(process.env.KIN_FAMILY));
  for (let d = process.cwd(); ; d = path.dirname(d)) {
    const repo = (x) => fs.existsSync(path.join(x, 'family')) && (fs.existsSync(path.join(x, 'kin.yaml')) || fs.existsSync(path.join(x, 'family', 'kintrace.yaml')));
    if (repo(d)) return d;
    if (path.basename(d) === 'family' && repo(path.dirname(d))) return path.dirname(d);
    if (d === path.dirname(d)) { console.error('No family repository here or above: it is the folder that holds kin.yaml and family/.'); process.exit(1); }
  }
}
const REPO = familyRepo(), ROOT = path.join(REPO, '_local');
function settings() {
  const out = {}, f = path.join(REPO, 'kin.yaml');
  if (fs.existsSync(f)) for (let ln of fs.readFileSync(f, 'utf8').split('\n')) {
    ln = ln.split(' #')[0].trim();
    const i = ln.indexOf(':');
    if (ln && ln[0] !== '#' && i > 0) out[ln.slice(0, i).trim()] = ln.slice(i + 1).trim().replace(/^["']|["']$/g, '');
  }
  return out;
}
// The tags that tell the page which languages a family offers: `languages: en, no` in kin.yaml.
function languages(listed) {
  let codes = String(listed || 'en').trim().toLowerCase().split(/[,\s]+/).filter((c) => /^[a-z]{2,3}(-[a-z0-9]+)?$/.test(c));
  codes = codes.filter((c, i) => codes.indexOf(c) === i && (c === 'en' || fs.existsSync(path.join(CODE, 'lang', c + '.js'))));
  if (!codes.length) codes = ['en'];
  const vf = path.join(CODE, '..', 'VERSION'), version = fs.existsSync(vf) ? fs.readFileSync(vf, 'utf8').trim() : '0';
  return '<script>window.KIN_LANGS = ' + JSON.stringify(codes) + ';</script>' + codes.filter((c) => c !== 'en').map((c) => '\n<script src="lang/' + c + '.js?v=' + version + '"></script>').join('');
}
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
// The card a link to the shared page shows in WhatsApp, Messages and the like, from kin.yaml: `title`, `url`
// and, beside kin.yaml, card.png (1200 by 630). It says nothing about anyone in the tree.
function linkCard(S, hasCard) {
  if (!S.title && !S.url) return '';
  const url = S.url ? S.url.replace(/\/?$/, '/') : '';
  const english = !S.languages || /^\s*en\b/i.test(S.languages);
  return [['og:type', 'website'], ['og:site_name', 'Kin bench'], // The card's own wording comes from kin.yaml where it is given (card_title, card_description). Without them the
    // title is the family's title, with "tree" after it when the page's first language is English.
    (S.card_title || S.title) && ['og:title', S.card_title || (english && !/\btree$/i.test(S.title) ? S.title + ' tree' : S.title)],
    ['og:description', S.card_description || 'A private family tree, with its records, photographs and recordings. It opens with the family passphrase.'],
    url && ['og:url', url], url && hasCard && ['og:image', url + 'card.png'], url && hasCard && ['og:image:type', 'image/png'],
    url && hasCard && ['og:image:width', '1200'], url && hasCard && ['og:image:height', '630'],
    url && hasCard && S.title && ['og:image:alt', english ? 'Kin bench: ' + S.title.replace(/^The /, 'the ') + ', a private family tree' : 'Kin bench: ' + S.title]]
    .filter(Boolean).map(([k, v]) => '<meta property="' + k + '" content="' + esc(v) + '">').join('\n') +
    (url && hasCard ? '\n<meta name="twitter:card" content="summary_large_image">' : '');
}
const ITERATIONS = 600000;
const hideLiving = process.argv.includes('--hide-living');
const siteArg = process.argv.indexOf('--site');
const SITE = siteArg > 0 && process.argv[siteArg + 1] ? path.resolve(process.argv[siteArg + 1]) : null;

function load() {
  const file = path.join(ROOT, 'data', 'family.js');
  if (!fs.existsSync(file)) { console.error('No _local/data/family.js. Run the export first: python3 kin/explorer/tools/export_data.py'); process.exit(1); }
  const text = fs.readFileSync(file, 'utf8');
  return JSON.parse(text.slice(text.indexOf('{'), text.lastIndexOf('}') + 1));
}

function prepare(data) {
  let photos = 0, hidden = 0;
  for (const id of Object.keys(data.people)) {
    const p = data.people[id];
    if (hideLiving && p.living) {
      data.people[id] = { name: 'Living', sex: p.sex, f: p.f, m: p.m, sp: p.sp, living: true };
      hidden++;
      continue;
    }
    if (p.photo && !/^https?:/.test(p.photo)) {
      const f = path.join(ROOT, p.photo);
      if (fs.existsSync(f)) {
        const type = /\.png$/i.test(f) ? 'image/png' : /\.webp$/i.test(f) ? 'image/webp' : 'image/jpeg';
        p.photo = 'data:' + type + ';base64,' + fs.readFileSync(f).toString('base64');
        photos++;
      } else delete p.photo;
    }
  }
  delete data.from;                      // a path on this computer
  data.shared = new Date().toISOString().slice(0, 10);
  return { photos, hidden };
}

function ask(label) {
  return new Promise((resolve) => {
    const stdin = process.stdin;
    if (!stdin.isTTY) { console.error('Run this in a terminal, so the passphrase can be typed without being shown.'); process.exit(1); }
    process.stdout.write(label);
    stdin.setRawMode(true); stdin.resume(); stdin.setEncoding('utf8');
    let buf = '';
    const onData = (ch) => {
      for (const c of ch) {
        if (c === '\r' || c === '\n') { stdin.setRawMode(false); stdin.pause(); stdin.removeListener('data', onData); process.stdout.write('\n'); return resolve(buf); }
        if (c === '\u0003') { stdin.setRawMode(false); process.stdout.write('\n'); process.exit(130); }
        if (c === '\u007f' || c === '\b') buf = buf.slice(0, -1); else buf += c;
      }
    };
    stdin.on('data', onData);
  });
}

function weak(pass) {
  if (pass.length < 16) return 'It needs at least 16 characters.';
  if (pass.split(/\s+/).length < 3 && pass.length < 24) return 'Use four or more unrelated words, or 24 characters.';
  return '';
}

// KIN1 | iterations | salt | iv | ciphertext and tag. The page's decrypt() reads the same layout.
function seal(plain, pass) {
  const salt = crypto.randomBytes(16), iv = crypto.randomBytes(12);
  const key = crypto.pbkdf2Sync(Buffer.from(pass, 'utf8'), salt, ITERATIONS, 32, 'sha256');
  const cipher = crypto.createCipheriv('aes-256-gcm', key, iv);
  const body = Buffer.concat([cipher.update(plain), cipher.final(), cipher.getAuthTag()]);
  const head = Buffer.alloc(8);
  head.write('KIN1', 0, 'ascii'); head.writeUInt32BE(ITERATIONS, 4);
  return Buffer.concat([head, salt, iv, body]);
}
function unseal(buf, pass) {
  const key = crypto.pbkdf2Sync(Buffer.from(pass, 'utf8'), buf.subarray(8, 24), buf.readUInt32BE(4), 32, 'sha256');
  const d = crypto.createDecipheriv('aes-256-gcm', key, buf.subarray(24, 36));
  d.setAuthTag(buf.subarray(buf.length - 16));
  return Buffer.concat([d.update(buf.subarray(36, buf.length - 16)), d.final()]);
}

// Recordings are too large to travel inside family.enc, which every visit downloads. Each is locked into
// its own file with the same passphrase and fetched when a visitor asks to listen. A file already on the
// site that opens to the same sound is left as it is, so sharing again does not add a new copy to the site's history.
function recordings(data, pass, dir) {
  let n = 0;
  const keep = new Set();
  for (const sid of Object.keys(data.sources || {})) {
    const s = data.sources[sid];
    if (!s.audio || /^https?:/.test(s.audio)) continue;
    const f = path.join(ROOT, s.audio);
    if (!fs.existsSync(f)) { delete s.audio; continue; }
    const plain = fs.readFileSync(f), name = sid + '.enc', out = path.join(dir, 'audio', name);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    let same = false;
    if (fs.existsSync(out)) { try { same = unseal(fs.readFileSync(out), pass).equals(plain); } catch (e) { same = false; } }
    if (!same) fs.writeFileSync(out, seal(plain, pass));
    s.audio = 'audio/' + name; s.audioType = /\.m4a$/i.test(f) ? 'audio/mp4' : 'audio/mpeg'; s.audioMB = +(plain.length / 1048576).toFixed(1);
    keep.add(name); n++;
  }
  const adir = path.join(dir, 'audio');
  if (fs.existsSync(adir)) for (const x of fs.readdirSync(adir)) if (/\.enc$/.test(x) && !keep.has(x)) fs.rmSync(path.join(adir, x));
  return n;
}

// Photographs and document scans travel the same way: one locked file each, under photos/ and docs/, fetched when
// a page that shows it is opened, so the main file stays small however many are added. (A scan's thumbnail is in the data.)
function pictures(items, pass, dir, folder) {
  let n = 0;
  const keep = new Set(), pdir = path.join(dir, folder);
  for (const g of items) {
    if (!g.img || /^https?:/.test(g.img)) continue;
    const f = path.join(ROOT, g.img);
    if (!fs.existsSync(f)) { delete g.img; continue; }
    const plain = fs.readFileSync(f), name = path.basename(f).replace(/\.[a-z]+$/i, '') + '.enc', out = path.join(pdir, name);
    fs.mkdirSync(pdir, { recursive: true });
    let same = false;
    if (fs.existsSync(out)) { try { same = unseal(fs.readFileSync(out), pass).equals(plain); } catch (e) { same = false; } }
    if (!same) fs.writeFileSync(out, seal(plain, pass));
    g.img = folder + '/' + name; keep.add(name); n++;
  }
  if (fs.existsSync(pdir)) for (const x of fs.readdirSync(pdir)) if (/\.enc$/.test(x) && !keep.has(x)) fs.rmSync(path.join(pdir, x));
  return n;
}

(async () => {
  const data = load(), info = prepare(data);
  let pass = process.env.KIN_PASSPHRASE;                 // for tests only: a typed passphrase is not kept anywhere
  if (!pass) {
    console.log('The passphrase that will open the shared page. It is not shown as you type and is not saved.');
    pass = await ask('Passphrase: ');
    const why = weak(pass.trim());
    if (why) { console.error(why); process.exit(1); }
    if ((await ask('Again:      ')) !== pass) { console.error('The two did not match. Nothing was written.'); process.exit(1); }
  }
  pass = pass.trim().normalize('NFKC');
  if (SITE) {
    fs.mkdirSync(SITE, { recursive: true });
    for (const name of ['css', 'js', 'lang', '.nojekyll', 'robots.txt']) fs.cpSync(path.join(CODE, name), path.join(SITE, name), { recursive: true });
    const card = path.join(REPO, 'card.png'), hasCard = fs.existsSync(card);
    if (hasCard) fs.copyFileSync(card, path.join(SITE, 'card.png'));
    fs.writeFileSync(path.join(SITE, 'index.html'), fs.readFileSync(path.join(CODE, 'index.html'), 'utf8').replace('<!-- kin:card -->', linkCard(settings(), hasCard)).replace('<!-- kin:langs -->', languages(settings().languages)));
  }
  const pics = pictures(data.groups || [], pass, SITE || ROOT, 'photos');
  const scans = pictures(Object.values(data.sources || {}), pass, SITE || ROOT, 'docs');
  const sounds = recordings(data, pass, SITE || ROOT);      // before the data is sealed: it rewrites each recording's address
  const out = path.join(SITE || ROOT, 'family.enc');
  fs.writeFileSync(out, seal(zlib.gzipSync(Buffer.from(JSON.stringify(data), 'utf8'), { level: 9 }), pass));
  console.log(Object.keys(data.people).length + ' people, ' + info.photos + ' portraits, ' + pics + ' photographs, ' + scans + ' documents, ' + sounds + ' recordings' + (hideLiving ? ', ' + info.hidden + ' living people hidden' : '') +
    ' -> ' + path.relative(process.cwd(), out) + ' (' + (fs.statSync(out).size / 1024).toFixed(0) + ' KB, encrypted)');
})();
