// Compare the packaged page with its public CSVs, without a DOM library.
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const root = process.argv[2] || path.join(__dirname, "results", "analysis");
const read = file => fs.readFileSync(path.join(root, file), "utf8");
const html = read("explorer.html");
const {1: payload} = html.match(/^const data=(.+);$/m);
const data = JSON.parse(payload);
const source = fs.readFileSync(path.join(__dirname, "reader.js"), "utf8");
assert.ok(html.includes("\n" + source + "\n</script>"), "Embedded reader script changed");
const elements = Object.fromEntries(["language","intro","tabs","root","foot"].map(k => [k, {}]));
const world = vm.createContext({
  data, URLSearchParams, clearTimeout, location: {hash: "#en/matrix"},
  window: {addEventListener() {}},
  document: {documentElement: {}, addEventListener() {}, getElementById: k => elements[k]}
});
vm.runInContext(source, world);
const page = vm.runInContext(
  "({state,defaults,readUrl,route,activeSlots,totals,get,flow,orderBlocks,orderResult,"+
  "mentionPairs,tracked,reciprocal,whole,cycle,slots,asRole,digits,phrase,sep,mirrorStats})", world
);
const {state,defaults} = page;
const readRows = file => {
  // Numerical tables here contain no quotes, embedded commas or newlines.
  const source = read(file).trimEnd();
  assert.ok(!source.includes('"'), "Quoted CSV needs a full parser");
  const [header,...values] = source.split(/\r?\n/).map(line => line.split(","));
  return values.map(row => {
    assert.equal(header.length, row.length);
    return Object.fromEntries(header.map((k,j) => [k,row[j]]));
  });
};
const rows = name => readRows(name + ".csv");
for (const [name,stored] of Object.entries(data.tables)) assert.deepEqual(stored,rows(name));
const slotCount = page.slots.length;
assert.equal(slotCount,1440);
assert.equal(Object.keys(data.answers).length,120);
const digits = Object.values(data.answers).join("");
assert.match(digits,/^[NUQ-]{172800}$/);
assert.equal(digits.replaceAll("-","").length,data.counts.completed || 0);
function setting(r) {
  Object.assign(state,defaults,{panel:r.panel || "main",host:r.host || "en",form:r.form,style:r.style});
  if (r.axis && r.axis !== "all" && r.axis !== "order") {
    const k = ({menu:"layout",policy:"arm"})[r.axis] || r.axis;
    assert.ok(Object.hasOwn(state,k));
    state[k] = r.axis === "temp" ? String(Number(r.value)) : r.value;
  }
}
function select(r) {
  setting(r);
  const {raw,ok} = page.activeSlots();
  const match = v => [...v.layout].map(x => page.asRole(x,v.item)).join("") === r.value;
  const filter = v => r.axis === "order" ? v.filter(match) : v;
  assert.equal(filter(raw).length,+r.planned);
  return filter(ok);
}
function same(row,k,actual) {
  if (row[k] === "") assert.equal(actual,null,k);
  else assert.ok(Math.abs(+row[k]-actual) < 1e-8, k + " " + actual + " " + JSON.stringify(row));
}
function check(expected,actual,keys) {
  for (const k of keys.split(" ")) same(expected,k,actual[k]);
}
let checks = 0;
const flowCols = "n before after points NN NU NQ UN UU UQ QN QU QQ";
for (const r of rows("rates")) {
  const ok = select(r);
  check(r,page.totals(ok,r.host,r.cue),"n N Q U");
  checks++;
}
for (const r of rows("transitions")) {
  const ok = select(r);
  const flow = page.flow(ok,x=>page.get(x,r.host,r.source),x=>page.get(x,r.host,r.target));
  check(r,flow,flowCols);
  checks++;
}
for (const r of rows("tracking")) {
  setting(r);
  const {raw,ok} = page.mentionPairs();
  assert.equal(raw.length,+r.planned);
  check(r,page.tracked(ok,r.cue),"n before after both gain loss neither");
  checks++;
}
for (const name of ["positions","order"]) {
  for (const r of rows(name)) {
    setting(r);
    const {raw,good} = page.orderBlocks();
    assert.equal(raw.length,+r.planned);
    const comp = page.orderResult(good,r.cue);
    if (name === "positions") check(r,comp.rows[+r.position-1],flowCols);
    else check(r,comp,"n spread gain_loss loss_gain");
    checks++;
  }
}
for (const r of rows("reciprocal")) {
  setting(r);
  const pair = page.reciprocal(page.activeSlots().ok,r.first,r.second);
  same(r,"first_switch",pair.first.points);
  same(r,"second_switch",pair.second.points);
  same(r,"mixed_minus_same",pair.mixed);
  same(r,"gain_gain",pair.up);
  same(r,"loss_loss",pair.down);
  checks++;
}
for (const r of rows("matrix")) {
  setting(r);
  const group = page.whole(page.activeSlots().ok);
  same(r,"all_mixed_only",group.onlyMixed);
  same(r,"all_same_only",group.onlySame);
  checks++;
}
for (const r of rows("structure")) {
  if (r.form === "mean") continue;
  setting(r);
  state.arm = r.policy;
  const {ok} = page.activeSlots();
  const result = page.cycle(ok);
  same(r,"cycle",result.points);
  same(r,"n",ok.length);
  checks++;
}
for (const r of rows("mirror")) {
  if (r.scope!=="appear_only" || r.axis==="temp") continue;
  const j = r.axis==="position" ? Number(r.value)-1 : -1;
  const result = page.mirrorStats(r.item,r.cue,r.style,j).results[r.policy];
  check(r,result,"n before after points");
  same(r,"gain",result.QN+result.UN);
  same(r,"loss",result.NQ+result.NU);
  checks++;
}
for (const r of rows("mirror_joint")) {
  if (r.scope!=="appear_only") continue;
  const result = page.mirrorStats(r.item,r.cue,r.style);
  same(r,"n",result.n);
  same(r,"any_loss",result.any);
  same(r,"loss_loss_loss",result.every);
  checks++;
}
for (const l of data.languages) for (const tab of ["matrix","order","checks","pairs","focus"]) {
  for (const panel of ["main","fresh"]) {
    page.readUrl("#"+l+"/"+tab+"?host=uk&cue=ja&form=appear&style=line&panel="+panel+
      "&arm=bg&pair=UN&layout=QAB&item=B&seed=145009&temp=1");
    assert.equal(world.document.documentElement.lang,l);
    assert.equal(state.panel,tab==="pairs"?"main":panel);
    assert.equal(state.host,state.panel==="fresh"?"en":"uk");
    assert.equal(state.form,state.panel==="fresh"?"original":"appear");
    const saved = {...state};
    page.readUrl(page.route());
    assert.deepEqual({...state},saved);
    assert.equal(page.activeSlots().raw.length,1);
    assert.doesNotMatch(elements.root.innerHTML,/undefined|NaN|Infinity|>null</);
    assert.equal((elements.tabs.innerHTML.match(/aria-pressed="true"/g)||[]).length,1);
  }
}
page.readUrl("#xx/invalid?panel=wrong&style=changed&host=%3Cimg%3E&__proto__=hi");
assert.deepEqual({...state},{...defaults});
console.log("Reconciled",checks,"CSV rows,",digits.length,"slots and three reader languages.");
