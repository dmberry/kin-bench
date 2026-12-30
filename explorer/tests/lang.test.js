// node tests/lang.test.js : the language layer and each language pack, without a browser.
'use strict';
var assert = require('assert'), fs = require('fs'), path = require('path');
var dir = path.join(__dirname, '..', 'lang'), packs = fs.readdirSync(dir).filter(function (f) { return /\.js$/.test(f); });

function load(code) {
  global.window = { KIN_LANGS: [code] };
  global.document = { documentElement: {}, body: null, addEventListener: function () {} };
  global.localStorage = { getItem: function () { return null; } };
  delete require.cache[require.resolve(path.join(dir, code + '.js'))];
  delete require.cache[require.resolve('../js/lang.js')];
  require(path.join(dir, code + '.js'));
  require('../js/lang.js');
  return global.window;
}

packs.forEach(function (f) {
  var code = f.replace(/\.js$/, ''), w = load(code), pack = w.KIN_PACKS[code];
  assert.ok(pack && pack.name, code + ': a pack has a name');
  assert.strictEqual(w.KinLang.code, code);
  Object.keys(pack.words).forEach(function (k) { assert.strictEqual(typeof pack.words[k], 'string', code + ': ' + k); });
  pack.rules.forEach(function (r) { assert.ok(new RegExp('^(?:' + r[0] + ')$', r[2] || ''), code + ': ' + r[0]); });
  // text from a family's records is left alone
  assert.strictEqual(w.KinLang.t('Ben Stone was born at Hull in 1870.'), 'Ben Stone was born at Hull in 1870.');
  assert.strictEqual(w.KinLang.t('  1881  '), '  1881  ');
});

var t = load('no').KinLang.t;
assert.strictEqual(t('Map'), 'Kart');
assert.strictEqual(t(' Born '), ' Født ');
assert.strictEqual(t('Hide the ancestors of Ben Stone'), 'Skjul anene til Ben Stone');
assert.strictEqual(t('father'), 'far');
assert.strictEqual(t('great-grandmother'), 'oldemor');
assert.strictEqual(t('great-great-grandfather'), 'tippoldefar');
assert.strictEqual(t('3rd great-grandfather'), '2× tippoldefar');
assert.strictEqual(t('your great-uncle'), 'din grandonkel');
assert.strictEqual(t('your grandchild'), 'ditt barnebarn');
assert.strictEqual(t('Eve Stone’s great-aunt'), 'Eve Stones grandtante');
assert.strictEqual(t('Jens Moss’s father'), 'Jens Moss’ far');
assert.strictEqual(t('second cousin'), 'tremenning');
assert.strictEqual(t('first cousin of one of your great-grandparents'), 'søskenbarn til en av dine oldeforeldre');
assert.strictEqual(t('second cousin of Eve Stone’s mother'), 'tremenning til Eve Stones mor');
assert.strictEqual(t('son of your first cousin'), 'sønn av ditt søskenbarn');
assert.strictEqual(t('wife of your uncle'), 'kone til din onkel');
assert.strictEqual(t('wife of a second cousin of one of your great-grandparents'), 'kone til en tremenning til en av dine oldeforeldre');
assert.strictEqual(t('your wife’s great-grandfather'), 'din kones oldefar');
assert.strictEqual(t('c. 1800–c. 1880'), 'ca. 1800–ca. 1880');
assert.strictEqual(t('3 of 16'), '3 av 16');
assert.strictEqual(t('Documented: read in a record'), 'Dokumentert: lest i en kilde');
assert.strictEqual(t('born 1790; died 1868'), 'født 1790; død 1868');
assert.strictEqual(t('York: worked 1657, 1660'), 'York: arbeidet 1657, 1660');
assert.strictEqual(t('Property'), 'Eiendom');
assert.strictEqual(t('in English, as written'), 'på engelsk, som skrevet');
assert.strictEqual(t('4× great-grandparents'), '3× tippoldeforeldre');
assert.strictEqual(t('; 3 far from the rest, not on the map; 2 with no place recorded'), '; 3 langt fra resten, ikke på kartet; 2 uten nedtegnet sted');
console.log('languages: all checks pass (' + packs.join(', ') + ')');
