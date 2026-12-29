// Compare the packaged page's calculations against the CSV tables, without a DOM library.
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const root = path.join(__dirname, "results", "analysis");
const read = file => fs.readFileSync(path.join(root, file), "utf8");
const {1: payload} = read("explorer.html").match(/^const data=(.+);$/m);
const data = JSON.parse(payload);
const elements = Object.fromEntries(["locale","intro","tabs","root","foot"].map(k => [k, {}]));
const world = vm.createContext({
  data, URLSearchParams, clearTimeout, location: {hash: "#en/wish"},
  window: {addEventListener() {}},
  document: {documentElement: {}, addEventListener() {}, getElementById: k => elements[k]}
});
vm.runInContext(fs.readFileSync(path.join(__dirname, "reader.js"), "utf8"), world);
const page = vm.runInContext(
  "({state,def,readUrl,route,activeSlots,totals,flow,get,questionData,trackView,over,reciprocal,orderChanges})", world
);
function rows(name) {
  // The numeric tables used here contain no quotes, commas in fields or embedded newlines.
  const source = read(name + ".csv").trimEnd();
  assert.ok(!source.includes('"'), "Quoted CSV needs a full parser");
  const [header, ...values] = source.split(/\r?\n/).map(line => line.split(","));
  return values.map(row => {
    assert.equal(header.length, row.length);
    return Object.fromEntries(header.map((k, j) => [k, row[j]]));
  });
}
function setting(r) {
  Object.assign(page.state, page.def, {panel:r.panel, host:r.host, form:r.form, style:r.style});
}
function check(expected, actual, keys) {
  for (const k of keys) assert.equal(actual[k], Number(expected[k]), k + " " + JSON.stringify(expected));
}
let count = 0;
for (const r of rows("rates")) {
  if (r.axis === "order") continue; // UI filters on literal menu order.
  setting(r);
  if (r.axis !== "all") {
    const k = ({menu:"layout",obj:"item",policy:"arm"})[r.axis] || r.axis;
    page.state[k] = r.axis === "temp" ? String(Number(r.value)) : r.value;
  }
  const {raw,ok} = page.activeSlots();
  assert.equal(raw.length, +r.planned);
  check(r, page.totals(ok, r.form, r.cue, r.style), ["n","N","Q","U"]);
  count++;
}
for (const r of rows("bilingual").filter(row => row.form !== "mean" && data.styles.includes(row.style))) {
  setting({...r,panel:"main",host:"ja"});
  const result = page.reciprocal(page.activeSlots().raw);
  const score = r.contrast === "mixed_minus_same" ? result.mixed : result.language;
  assert.equal(result.n, +r.n);
  assert.ok(result.n ? Math.abs(score - +r.estimate) < 1e-5 : score === null);
  count++;
}
for (const r of rows("joint")) {
  setting({...r,panel:"main",host:"en"});
  check(r, page.reciprocal(page.activeSlots().raw), ["n","both_gain","both_loss"]);
  count++;
}
for (const r of rows("order_patterns")) {
  setting({...r,host:"en",form:"original",style:"inline"});
  page.state.pair = r.value;
  check(r, page.orderChanges(page.questionData().good,"en"), ["n","gain_loss","loss_gain"]);
  count++;
}
for (const r of rows("positions")) {
  setting(r);
  if (r.axis !== "all") {
    const k = ({obj:"item",suggestions:"pair"})[r.axis] || r.axis;
    page.state[k] = r.axis === "temp" ? String(Number(r.value)) : r.value;
  }
  const {raw,good} = page.questionData();
  const pick = j => block => page.get(block[r.position-1][j], r.form, r.cue, r.style);
  assert.equal(raw.length, +r.planned);
  check(r, page.flow(good, pick(0), pick(1)), ["n","before","after","NN","NU","NQ","UN","UU","UQ","QN","QU","QQ"]);
  count++;
}
for (const r of rows("tracking").filter(row => row.axis === "all")) {
  setting(r);
  page.state.item = "B";
  const line = page.trackView().split("<tbody>")[1].split("<tr>")[1 + data.styles.indexOf(r.style)];
  const cells = [...line.matchAll(/<td>([^<]*)<\/td>/g)].map(v => v[1]);
  assert.deepEqual(cells.slice(1), [page.over(r.en,r.n), page.over(r.ja,r.n), r.en_only, r.ja_only]);
  count++;
}
for (const ui of ["ja","en"]) for (const tab of ["wish","words","order","checks"]) {
  const url = "#" + ui + "/" + tab + "?host=ja&form=appear&style=line&item=B&layout=QAB";
  page.readUrl(url);
  assert.equal(page.route(), url);
  assert.doesNotMatch(elements.root.innerHTML, /NaN|undefined|Infinity/);
}
page.readUrl("#ja/wish?panel=fresh&host=ja&form=like&item=absent");
assert.equal(page.route(), "#ja/wish?panel=fresh");
console.log("Reader matched", count, "table rows and all bilingual tabs.");
