// An invented family that puts something on every view, for the language coverage check.
// Every word that stands for a family's own writing begins with ¤ (names, places, stories, notes, titles), so that
// wording the page itself supplies can be told from it. Fact names, grades, source types and lead states are the
// format's own words and are written plainly.
'use strict';
function w(s) { return s.split(' ').map(function (x) { return '¤' + x; }).join(' '); }
var S = {
  S1: { title: w('Census of Hull 1881'), type: 'census', repository: w('National Archives'), reference: w('RG11 100'), url: 'https://example.org/1', reliability: 'original', n: 3 },
  S2: { title: w('Parish register of Bø'), type: 'parish register', repository: w('Regional Archive'), n: 2 },
  S3: { title: w('Family tree file x.ged'), type: 'other', reference: 'x.ged', tree: true, n: 4 },
  S4: { title: w('Hull Daily Mail 1901'), type: 'newspaper', n: 1 },
  S5: { title: w('Birth index 1870'), type: 'birth index', n: 1 },
  S6: { title: w('Grant of probate 1941'), type: 'probate', n: 1 },
  S7: { title: w('Marriage certificate 1899'), type: 'civil-marriage', n: 1 },
  S8: { title: w('Aunt Ada remembered'), type: 'oral history', n: 1 },
  S9: { title: w('Service record'), type: 'military', n: 1 },
  S10: { title: w('Portrait about 1900'), type: 'photograph', n: 1 },
  S11: { title: w('Death certificate 1940'), type: 'civil-death', n: 1 },
  S12: { title: w('Baptism entry 1870'), type: 'baptism', n: 1 },
  S13: { title: w('Trade directory 1890'), type: 'published list', n: 1 },
  S14: { title: w('Marriage entry'), type: 'marriage', n: 1 },
  S15: { title: w('Death entry'), type: 'death', n: 1 },
  S16: { title: w('Birth certificate'), type: 'civil-birth', n: 1 },
  S17: { title: w('Index entry'), type: 'index', n: 1 },
  S18: { title: w('A certificate'), type: 'certificate', n: 1 }
};
var census = 'S1: Class: RG11; Piece: 100; Folio: 5; Page: 9';
function person(name, sex, b, f, m, more) {
  var parts = name.split(' ');
  return Object.assign({ name: w(name), surname: '¤' + parts[parts.length - 1], sex: sex, b: b, f: f, m: m, grade: 'P', src: ['S3'] }, more || {});
}
var P = {
  ggf: person('Abel Stone', 'M', '1840-11-10', null, null, { d: '1900', bp: w('Hull, Yorkshire'), dp: w('Hull'), occ: w('labourer'), src: ['S1', 'S3'],
    facts: [['Born', '1840, ' + w('Hull'), 'D', ['S1'], census], ['Residence', '1881, ' + w('Hull'), 'D', ['S1'], census], ['Census', '1881, ' + w('Mill Street Hull'), 'D', ['S1'], census],
      ['Occupation', w('Labourer') + ' (1881)', 'D', ['S1'], census], ['Died', '1900, ' + w('Hull'), 'F', ['S3'], w('as given in the tree')], ['Buried', w('Western Cemetery, Hull'), 'F', ['S3'], ''],
      ['Religion', 'Methodist', 'F', [], ''], ['Probate', w('Granted at York'), 'D', ['S6'], '']] }),
  ggm: person('Ada Reed', 'F', '1845', null, null, { d: '1955', sp: ['ggf'], bp: w('York'), facts: [['Residence', '1881, ' + w('Hull'), 'D', ['S1'], census], ['Married', '1869, ' + w('Hull') + ', ' + w('to Abel Stone'), 'D', ['S14'], ''], ['Cremated', w('Hull Crematorium'), 'F', [], '']] }),
  gf: person('Ben Stone', 'M', '1870', 'ggf', 'ggm', { d: '1941-02-02', sp: ['gm'], bp: w('Hull'), dp: w('Leeds'), occ: w('clerk'), rel: 'Church of England', notable: w('Mayor of Hull'), grade: 'D', src: ['S1', 'S5', 'S12'],
    story: w('Ben was born at Hull and became a clerk.'), findings: '- ' + w('Found in the census.'), open: '- ' + w('Where was he buried?'),
    facts: [['Born', '3 Mar 1870, ' + w('Hull'), 'D', ['S5'], ''], ['Baptised', '1 May 1870, ' + w('Hull'), 'D', ['S12'], ''], ['Residence', '1881, ' + w('Hull'), 'D', ['S1'], census], ['Education', w('Hull Grammar School'), 'F', ['S8'], ''],
      ['Occupation', w('Clerk') + ' (1901)', 'P', ['S4'], ''], ['Occupation', w('Manager') + ' (1911)', 'H', ['S13'], ''], ['Military', w('East Yorkshire Regiment') + ', 1916', 'D', ['S9'], ''], ['Service', w('Home Guard'), 'F', [], ''],
      ['Married', '1899, ' + w('Leeds') + ', ' + w('to Bea Moss'), 'D', ['S7'], ''], ['Died', '2 Feb 1941, ' + w('Leeds'), 'D', ['S11'], ''], ['Buried', w('Lawnswood Cemetery, Leeds'), 'F', [], ''], ['Name variant', w('Benjamin Stone'), 'F', ['S3'], ''],
      ['Father', w('Abel Stone'), 'F', ['S3'], ''], ['Mother', w('Ada Reed'), 'F', ['S3'], ''], ['Spouse', w('Bea Moss'), 'F', ['S3'], ''], ['Child', w('Cal Stone'), 'F', ['S3'], ''], ['Description', w('Tall'), 'F', [], ''], ['Migration', w('To Leeds 1899'), 'F', [], '']] }),
  gm: person('Bea Moss', 'F', '1872', null, null, { d: '1871', bp: w('Leeds') }),
  gu: person('Bob Stone', 'M', '1874', 'ggf', 'ggm', { bp: w('Hull'), facts: [['Residence', '1881, ' + w('Hull'), 'D', ['S1'], census]] }),
  dup: person('Ben Stone', 'M', '1870', 'ggf', 'ggm', { bp: w('Hull') }),
  fa: person('Cal Stone', 'M', '1900', 'gf', 'gm', { d: '1970', sp: ['mo'], bp: w('Leeds'), occ: w('teacher'), mg: 'H', fg: 'P' }),
  mo: person('Cora Vale', 'F', '1902', 'mgf', 'mgm', { bp: w('Bø'), d: '1980', dp: w('Bø') }),
  mgf: person('Dan Vale', 'M', '1895', null, null, { bp: w('Bø'), src: [] }),
  mgm: person('Dot', 'F', '1820', null, null, { surname: '', bp: w('Bø'), sp: ['mgf'] }),
  me: person('Eve Stone', 'F', '1930', 'fa', 'mo', { bp: w('Leeds'), living: true, sp: ['husb'] }),
  sib: person('Ed Stone', 'M', '1932', 'fa', 'mo', { bp: w('Leeds'), d: '1936' }),
  half: person('Eli Stone', 'M', '1925', 'fa', 'other', { bp: w('York') }),
  other: person('Olga Dean', 'F', '1901'),
  cous: person('Fay Stone', 'F', '1905', 'gu', null, { bp: w('Hull') }),
  cous2: person('Gus Stone', 'M', '1931', 'cous', null),
  husb: person('Ian Finn', 'M', '1880', 'hf', null, { sp: ['me'], bp: w('Chicago') }),
  hf: person('Ken Finn', 'M', '1899'),
  kid: person('Hal Finn', 'M', '1955', 'husb', 'me', { living: true }),
  late: person('Lo Stone', 'F', '1950', 'dead', null),
  dead: person('Max Stone', 'M', '1900', null, null, { d: '1940' }),
  maybe: person('May Stone', 'F', '1790', null, null, { married: '¤Stone' })
};
module.exports = {
  project: w('The Stone family'), root: 'me', start: 'gf', made: '2026-01-01T10:00', kin: '0.0.0', people: P, sources: S,
  groups: [{ img: 'data/groups/none.jpg', title: w('Wedding 1899'), date: '1899', people: ['gf', 'gm'], others: [w('A friend')], theme: w('Weddings'), order: w('left to right'), by: 'ggf', byNote: w('presumably'), note: w('Outside the church') },
    { img: 'data/groups/none2.jpg', title: w('Mill Street'), date: '1880', theme: w('Places'), people: ['ggf'], place: true },
    { img: 'data/groups/none3.jpg', title: w('Hull Daily Mail'), theme: w('Papers'), people: ['gf'], kind: 'newspaper' }],
  leads: [{ id: 'L001', person: 'gf', kind: 'verify', goal: w('Confirm the birth'), status: 'needs_human', p_success: '0.5', value: '4', cost: '1', attempts: '1', record_sets: [w('Birth index')], notes: w('Not searchable'), last_result: w('Not confirmed'), updated: '2026-01-01 10:00' },
    { id: 'L002', person: 'ggf', kind: 'extend', goal: w('Find his parents'), status: 'open', p_success: '0.2', value: '5', cost: '3', attempts: '0', record_sets: [] },
    { id: 'L003', person: 'gm', kind: 'find', goal: w('Her baptism'), status: 'done', p_success: '0.9', value: '2', cost: '1', attempts: '2', record_sets: [] },
    { id: 'L004', person: 'gu', kind: 'find', goal: w('His marriage'), status: 'dropped', p_success: '0.1', value: '1', cost: '5', attempts: '3', record_sets: [] }],
  surnames: { '¤Stone': { variants: [w('Stones')], summary: w('A name for one who lived by a stone.'), says: [{ source: w('A dictionary'), text: w('Local.'), seen: w('read') }],
    where: { source: w('A survey'), text: w('Common in Yorkshire.'), seen: w('read') }, locally: { source: w('A list'), text: w('Found at Hull.'), seen: w('read') } } },
  places: [{ match: [w('Western Cemetery, Hull')], title: w('Western Cemetery'), url: 'https://example.org/c' }],
  records: 'en', words: {}, jobs: {},
  towns: [['¤Hull', 53.74, -0.33, '¤Hull'], ['¤York', 53.96, -1.08, '¤York'], ['¤Leeds', 53.8, -1.55, '¤Leeds'], ['¤Bø', 59.41, 9.06, '¤Bø'], ['¤Chicago', 41.88, -87.63, '¤Chicago']]
};
