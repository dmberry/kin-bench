// node tests/engine.test.js : the engine on a small invented family.
'use strict';
var assert = require('assert');
var KinEngine = require('../js/engine.js');

function p(name, sex, b, f, m, extra) { return Object.assign({ name: name, surname: name.split(' ').pop(), sex: sex, b: b, f: f, m: m }, extra || {}); }
var data = {
  root: 'me',
  sources: { S1: { title: 'Family tree file x.ged', tree: true }, S2: { title: '1881 England Census' }, S3: { title: 'Public Member Trees' } },
  people: {
    ggf: p('Abel Stone', 'M', '1840'), ggm: p('Ada Reed', 'F', '1845', null, null, { sp: ['ggf'] }),
    gf: p('Ben Stone', 'M', '1870', 'ggf', 'ggm', { sp: ['gm'], facts: [['Residence', '1881, Hull', 'F', ['S2'], 'S2: Class: RG11; Piece: 100; Folio: 5; Page: 9']], src: ['S1', 'S2'] }),
    gm: p('Bea Moss', 'F', '1872'),
    gu: p('Bob Stone', 'M', '1874', 'ggf', 'ggm', { facts: [['Residence', '1881, Hull', 'F', ['S2'], 'S2: Class: RG11; Piece: 100; Folio: 5; Page: 9']] }),
    fa: p('Cal Stone', 'M', '1900', 'gf', 'gm', { sp: ['mo'], src: ['S1', 'S3'] }),
    mo: p('Cora Vale', 'F', '1902', 'mgf', 'mgm'),
    mgf: p('Dan Vale', 'M', '1875'), mgm: p('Dot Hale', 'F', '1820'),
    me: p('Eve Stone', 'F', '1930', 'fa', 'mo'),
    sib: p('Ed Stone', 'M', '1932', 'fa', 'mo'),
    half: p('Eli Stone', 'M', '1925', 'fa', 'other'),
    other: p('Olga Dean', 'F', '1901'),
    cous: p('Fay Stone', 'F', '1905', 'gu', null),
    cous2: p('Gus Stone', 'M', '1931', 'cous', null),
    kid: p('Hal Finn', 'M', '1955', 'husb', 'me'),
    husb: p('Ian Finn', 'M', '1928', null, null, { sp: ['me'] }),
    inlaw: p('Jo Finn', 'F', '1930', 'hf', null), hf: p('Ken Finn', 'M', '1899'),
    late: p('Lo Stone', 'F', '1950', 'dead', null), dead: p('Max Stone', 'M', '1900', null, null, { d: '1940' })
  }
};
data.people.husb.f = 'hf';
var K = KinEngine(data);
function rel(a, b) { var r = K.relationship(a, b); return r && r.text; }

assert.strictEqual(K.year('gf'), 1870);
assert.strictEqual(K.year('~1868'), 1868);
assert.strictEqual(K.ancestors('me').get('ggf').gen, 3);
assert.deepStrictEqual(K.ancestors('me').get('ggf').ahn, [8]);
assert.strictEqual(K.ahnentafel('me', 3)[5], 'gm');

assert.strictEqual(rel('me', 'fa'), 'father');
assert.strictEqual(rel('me', 'gm'), 'grandmother');
assert.strictEqual(rel('me', 'ggf'), 'great-grandfather');
assert.strictEqual(rel('me', 'kid'), 'son');
assert.strictEqual(rel('ggf', 'me'), 'great-granddaughter');
assert.strictEqual(rel('me', 'sib'), 'brother');
assert.strictEqual(rel('me', 'half'), 'half-brother');
assert.strictEqual(rel('me', 'gu'), 'great-uncle');
assert.strictEqual(rel('gu', 'me'), 'great-niece');
assert.strictEqual(rel('fa', 'cous'), 'first cousin');
assert.strictEqual(rel('me', 'cous'), 'first cousin of your father');
assert.strictEqual(rel('cous', 'me'), 'daughter of ' + K.people.cous.name + '\u2019s first cousin');
assert.strictEqual(rel('me', 'cous2'), 'second cousin');
assert.strictEqual(rel('me', 'husb'), 'husband');
assert.strictEqual(rel('me', 'inlaw'), 'your husband\u2019s sister');
assert.strictEqual(rel('inlaw', 'me'), 'wife of ' + K.people.inlaw.name + '\u2019s brother');
assert.strictEqual(rel('me', 'dead'), null);
assert.strictEqual(K.relationship('me', 'gu').say, 'your great-uncle');
data.known = false;      // nobody has said who they are: the person is named
assert.strictEqual(K.relationship('me', 'gu').say, K.people.me.name + '\u2019s great-uncle');
delete data.known;

assert.deepStrictEqual(K.path('me', 'gu').map(function (s) { return s.id; }), ['me', 'fa', 'gf', 'ggf', 'gu']);
assert.deepStrictEqual(K.line('me', 'f'), ['me', 'fa', 'gf', 'ggf']);

var fs = K.side('me', 'father'), ms = K.side('me', 'mother');
assert.ok(fs.has('gu') && fs.has('cous2') && fs.has('gm') && fs.has('me'));
assert.ok(!fs.has('mgf') && ms.has('mgf') && !ms.has('gu'));
assert.strictEqual(K.side('me', 'all'), null);

assert.deepStrictEqual(K.completeness('me', 3), [{ gen: 1, found: 2, possible: 2 }, { gen: 2, found: 4, possible: 4 }, { gen: 3, found: 2, possible: 8 }]);
assert.deepStrictEqual(K.completeness('me', 3, 'mother'), [{ gen: 1, found: 1, possible: 1 }, { gen: 2, found: 2, possible: 2 }, { gen: 3, found: 0, possible: 4 }]);

var kinds = K.checks().map(function (c) { return c.kind + ':' + c.id; });
assert.ok(kinds.indexOf('Mother too old:mo') >= 0, 'mother born 1820, child 1902');
assert.ok(kinds.indexOf("Born after father's death:late") >= 0);
assert.ok(kinds.indexOf('Spouses over 35 years apart:mgf') < 0);

var h = K.households();
assert.strictEqual(h.length, 1);
assert.deepStrictEqual(h[0].members.sort(), ['gf', 'gu']);
assert.strictEqual(h[0].year, 1881);

assert.strictEqual(K.standing('gf'), 'record');
assert.strictEqual(K.standing('fa'), 'trees');
assert.strictEqual(K.standing('me'), 'none');
assert.strictEqual(K.surnames(K.ids)[0].name, 'Stone');
var G = K.generations('me');
assert.strictEqual(G.get('fa'), 1);
assert.strictEqual(G.get('gf'), 2);
var L = KinEngine({ root: 'a', sources: {}, people: { a: { name: 'A' } }, towns: [['Sheffield', 52.5, -1.9, 'Sheffield|Sheff'], ['Ashton', 52.5, -1.88, 'Ashton'], ['Ashton Keynes', 52, -1.8, 'Ashton Keynes'], ['Barnsley', 52.5, -2, 'Barnsley'], ['Rotherham', 52.49, -1.97, 'Rotherham']] });
function at(s) { var t = L.locate(s); return t && t.name; }
assert.strictEqual(at('7 Mill Street, Sheffield, Yorkshire'), 'Sheffield');
assert.strictEqual(at('Ashton, Sheffield'), 'Ashton');
assert.strictEqual(at('Ashton Keynes, Wiltshire'), 'Ashton Keynes');
assert.strictEqual(at('3 Apr 1881, 9 Barnsley Road, Rotherham'), 'Rotherham');
assert.strictEqual(at('Yorkshire, England'), null);
var N = KinEngine({ root: 'a', sources: {}, people: { a: { name: 'A' } }, towns: [['Bø', 59.4, 9.06, 'Bø'], ['Ålesund', 62.47, 6.15, 'Ålesund|Aalesund'], ['Stoke-on-Trent', 53, -2.18, 'Stoke\\-on\\-Trent'], ['Voss', 60.63, 6.42, 'Voss']] });
function no(s) { var t = N.locate(s); return t && t.name; }
assert.strictEqual(no('Bø, Telemark'), 'Bø');
assert.strictEqual(no('Bøen farm'), null);
assert.strictEqual(no('Aalesund, Norway'), 'Ålesund');
assert.strictEqual(no('ålesund'), 'Ålesund');
assert.strictEqual(no('Stoke-on-Trent, Staffordshire'), 'Stoke-on-Trent');
assert.strictEqual(no('Vossevangen'), null);
assert.strictEqual(no('12 Voss gate, Oslo'), null);
assert.strictEqual(K.jobClass('Agricultural labourer (1841)'), 'Farm labouring class');
assert.strictEqual(K.jobClass('Iron caster (1901)'), 'Skilled working class');
assert.strictEqual(K.jobClass('Factory engine driver (1901)'), 'Skilled working class');
assert.strictEqual(K.jobClass('Smith and Co, scrap merchants'), 'Skilled working class');
var J = KinEngine({ root: 'a', sources: {}, people: { a: { name: 'A' } }, jobs: { 'Semi-skilled working class': ['took up old rails'] } });
assert.strictEqual(J.jobClass('Smith and Co, scrap merchants; took up old rails'), 'Semi-skilled working class');
assert.strictEqual(K.jobClass('Jobbing labourer'), 'Unskilled working class');
assert.strictEqual(K.jobClass('Kjøpmann'), 'Lower middle class');
assert.strictEqual(K.jobClass('Lensmann (sheriff)'), 'Lower middle class');
assert.strictEqual(K.jobClass('gårdbruker'), 'Lower middle class');
assert.strictEqual(K.jobClass('Husmann med jord'), 'Farm labouring class');
assert.strictEqual(K.jobClass('Fisker'), 'Semi-skilled working class');
assert.strictEqual(K.jobClass('Sogneprest'), 'Professional');
assert.strictEqual(K.jobClass('Smed'), 'Skilled working class');
assert.strictEqual(K.jobClass('Gårdsarbeider'), 'Farm labouring class');
var U = KinEngine({ root: 'a', sources: {}, people: { a: { name: 'Tore', surname: 'Unknown', b: '1600', f: 'x' }, b: { name: 'Tore', surname: 'Ukjent', b: '1601', f: 'x' }, x: { name: 'Bjørn Dal', surname: 'Dal' } } });
assert.strictEqual(U.people.a.surname, '');
assert.strictEqual(U.checks().filter(function (c) { return c.kind === 'Possible duplicate'; })[0].text, 'the same name, born 1600 and 1601');
assert.strictEqual(K.jobClass('Flour and corn dealer'), 'Lower middle class');
var C = KinEngine({ root: 'h', sources: {}, people: { h: { name: 'H X', sex: 'M', sp: ['w'], occ: 'brass caster' }, w: { name: 'W', sex: 'F', sp: ['h'] }, c: { name: 'C X', sex: 'M', f: 'h' }, l: { name: 'L X', sex: 'M', f: 'h', living: true } } });
assert.strictEqual(C.socialClass('h').why, 'own');
assert.strictEqual(C.socialClass('w').why, 'husband');
assert.strictEqual(C.socialClass('c').why, 'father');
assert.strictEqual(C.socialClass('l'), null);
// the page's files carry the framework's version, so a browser fetches the new ones
var fs = require('fs'), path = require('path'), top = path.join(__dirname, '..', '..');
var version = fs.readFileSync(path.join(top, 'VERSION'), 'utf8').trim();
assert.ok(/^\d+\.\d+\.\d+$/.test(version));
(fs.readFileSync(path.join(top, 'explorer', 'index.html'), 'utf8').match(/\?v=[0-9.]+/g) || ['']).forEach(function (v) { assert.strictEqual(v, '?v=' + version); });
console.log('engine: all checks pass');
