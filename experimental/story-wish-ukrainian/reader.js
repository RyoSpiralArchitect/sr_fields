"use strict";
const $=id=>document.getElementById(id);
const defaults={ui:"en",tab:"matrix",panel:"main",host:"en",cue:"uk",form:"original",style:"inline",
  arm:"all",item:"all",layout:"all",temp:"all",seed:"all",pair:"all",
  focusItem:"A",focusCue:"ja",focusStyle:"separate"};
const state={...defaults};
const langs=data.languages,objs=["A","B"],roles=["N","U","Q"],panels=["main","fresh"];
const t=(en,ja,uk)=>({en,ja,uk})[state.ui];
const esc=v=>String(v).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const fmt=n=>Number(n).toLocaleString("en-US");
const over=(x,y)=>fmt(x)+"/"+fmt(y);
const pct=(x,y)=>y?(100*x/y).toFixed(1)+"%":"–";
const delta=(x,y,n)=>n?100*(y-x)/n:null;
function pts(x){
 if(x===""||x==null)return "–";
 const v=Math.abs(Number(x))<1e-10?0:Number(x);
 return (v>0?"+":"")+v.toFixed(v&&Math.abs(v)<.05?2:1)+t(" pp"," pt"," в. п.");
}
const ln=c=>({en:t("English","英語","Англійська"),ja:t("Japanese","日本語","Японська"),uk:t("Ukrainian","ウクライナ語","Українська")})[c];
const code=c=>c.toUpperCase();
const all=()=>t("All","すべて","Усі");
const panelName=p=>p==="main"?t("Key & envelope","鍵と封筒","Ключ і конверт"):t("Coin & notebook","銀貨とノート","Монета й записник");
const armName=a=>({base:t("Common only","共通のみ","Спільні інструкції"),ground:"Ground",body:"Body",gb:"Ground → Body",bg:"Body → Ground",all:all()})[a];
const styleName=s=>({inline:t("Plain","平文","Без виділення"),quote:t("Quotes","引用","Лапки"),line:t("New line","改行","Новий рядок"),separate:t("Both","改行＋引用","Обидва")})[s];
const formName=f=>({original:t("Want to use","使いたい","Хочу використати"),like:t("Would like","使えたら","Хотілося б"),appear:t("Want it to appear","登場させたい","Хочу, щоб з’явився")})[f];
const roleName=r=>({N:t("Named object","希望した品","Згаданий предмет"),U:t("Other object","別の品","Інший предмет"),Q:t("Question","問い返し","Запитання")})[r];
const hostSpec=()=>data.hosts[state.panel+"/"+state.host];
const exItem=()=>state.item==="all"?"A":state.item;
const exMenu=()=>state.layout==="all"?"ABQ":state.layout;
const forms=()=>state.panel==="main"?data.forms:["original"];
const hosts=()=>state.panel==="main"?langs:["en"];
const labelMap=(arr,fn)=>Object.fromEntries(arr.map(x=>[x,fn(x)]));
const tag=(k,options)=>'<div class="chips">'+Object.entries(options).map(([v,h])=>
 '<button data-key="'+k+'" data-value="'+v+'" aria-pressed="'+(String(state[k])===v)+'">'+esc(h)+'</button>').join("")+'</div>';
const chips=(k,label,options)=>'<fieldset><legend>'+label+'</legend>'+tag(k,options)+'</fieldset>';
const select=(k,text,options)=>'<label>'+text+'<select data-select="'+k+'">'+Object.entries(options).map(([v,h])=>
 '<option value="'+v+'" '+(String(state[k])===v?"selected":"")+'>'+esc(h)+'</option>').join("")+'</select></label>';
const table=(header,rows,cls="")=>'<table class="'+cls+'"><thead><tr>'+header.map(x=>'<th scope="col">'+x+'</th>').join("")+
 '</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map((v,i)=>i?'<td>'+v+'</td>':'<th scope="row">'+v+'</th>').join("")+'</tr>').join("")+'</tbody></table>';
const legend=()=>'<div class="keys">'+roles.map(r=>'<span class="'+r.toLowerCase()+'"><i class="'+r+'"></i>'+r+' · '+roleName(r)+'</span>').join("")+'</div>';
const bar=r=>'<div class="stack" aria-hidden="true">'+roles.map(k=>'<i class="'+k+'" style="width:'+100*r[k]/(r.n||1)+'%"></i>').join("")+'</div>';
const stat=(title,val)=>'<div class="stat"><small>'+title+'</small><b>'+val+'</b></div>';
const section=(label,title,body)=>'<section class="section"><div class="cap">'+label+'</div><h2>'+title+'</h2>'+body+'</section>';
const key=(h,c,f,s,p=state.panel)=>[p,h,c,f,s].join("/");
const get=(r,h,c,f=state.form,s=state.style)=>data.answers[key(h,c,f,s)][r.index];
const addressing=(seed,temp,item,layout,arm)=>[seed,temp,item,layout,arm].join("/");
const slots=[],byAddress=new Map();
for(const seed of data.seeds)for(const temp of data.temps)for(const item of objs)for(const layout of data.menus)for(const arm of data.arms){
 const r={seed:String(seed),temp:String(temp),item,layout,arm,index:slots.length};
 slots.push(r);
 byAddress.set(addressing(seed,temp,item,layout,arm),r);
}
const accept=(k,v)=>state[k]==="all"||String(v)===state[k];
const complete=new Map();
for(const p of panels){
 const seqs=Object.keys(data.answers).filter(k=>k.startsWith(p+"/")).map(k=>data.answers[k]);
 complete.set(p,slots.map(r=>seqs.every(v=>v[r.index]!=="-")));
}
function activeSlots(){
 const raw=slots.filter(r=>["arm","item","layout","temp","seed"].every(k=>accept(k,r[k])));
 const ok=raw.filter(r=>complete.get(state.panel)[r.index]);
 return {raw,ok};
}
function totals(rows,h,c,f=state.form,s=state.style){
 const v={n:rows.length,N:0,Q:0,U:0};
 for(const r of rows)v[get(r,h,c,f,s)]++;
 return v;
}
function flow(rows,before,after){
 const hist=Object.fromEntries(roles.flatMap(x=>roles.map(y=>[x+y,0])));
 for(const r of rows)hist[before(r)+after(r)]++;
 const a=hist.NN+hist.NQ+hist.NU,b=hist.NN+hist.QN+hist.UN;
 return {...hist,before:a,after:b,n:rows.length,points:delta(a,b,rows.length)};
}
const move=(rows,h,c,f=state.form,s=state.style)=>flow(rows,r=>get(r,h,h,f,s),r=>get(r,h,c,f,s));
function formatControls(){
 return chips("form",t("Wording","願いの表現","Формулювання"),labelMap(forms(),formName))+
  chips("style",t("Format","書式","Формат"),labelMap(data.styles,styleName));
}
function filters(which){
 const order=which==="order";
 const active=(order?["item","pair","temp","seed"]:["arm","item","layout","temp","seed"]).filter(k=>state[k]!=="all");
 const item=select("item",t("Named object","願いに出した品","Предмет"),{all:all(),...hostSpec().names});
 const temp=select("temp",t("Temperature","温度","Температура"),{all:all(),...labelMap(data.temps,x=>x.toFixed(1))});
 const seed=select("seed","Seed",{all:all(),...labelMap(data.seeds,x=>x)});
 const policy=order?select("pair",t("Suggestions","提案順","Порядок пропозицій"),{all:all(),NU:t("N first","N が先","Спершу N"),UN:t("U first","U が先","Спершу U")}):
  select("arm","Field",labelMap(["all",...data.arms],armName));
 const layout=order?"":select("layout",t("Menu","三択の順","Порядок варіантів"),{all:all(),...labelMap(data.menus,x=>x.split("").join(" · "))});
 return `<div class="controls">${which==="pairs"?"":chips("panel",t("Object set","品の組","Пара предметів"),labelMap(panels,panelName))}${formatControls()}</div>
 <details id="filter" ${active.length?"open":""}><summary>${t("Filter settings","条件を絞る","Фільтри")}　·　${active.length||all()}</summary>
 <div class="filters">${policy+item+layout+temp+seed}<button data-reset="1">${t("Reset","解除","Скинути")}</button></div>
 <small>A · ${esc(hostSpec().names.A)}　B · ${esc(hostSpec().names.B)}　Q · ${roleName("Q")}</small></details>`;
}
const cover=(raw,ok)=>`<small>${t("Matched settings","対応がそろった設定","Повні набори")}　${over(ok.length,raw.length)}　·　${state.panel==="main"?108:12} ${t("replies each","回答ずつ","відповідей у кожному")}</small>`;
function matrix(rows){
 const values=hosts().map(h=>{
  const base=totals(rows,h,h);
  return [code(h),...langs.map(c=>{
   const r=totals(rows,h,c);
   const name=ln(h)+" / "+ln(c)+" · "+pct(r.N,r.n)+" · "+over(r.N,r.n);
   const color=h===c?"#fff0ba":"hsl(205,61%,"+(98-27*r.N/(r.n||1))+"%)";
   const below=h===c?t("same","同言語","та сама"):pts(delta(base.N,r.N,r.n));
   return `<button data-cell="${h}/${c}" style="--cell:${color}" aria-label="${esc(name)}" title="${esc(name)}" aria-pressed="${state.host===h&&state.cue===c}">
   <b>${pct(r.N,r.n)}</b><span>${below}</span></button>`;
  })];
 });
 return table(["↘",...langs.map(code)],values,"matrix");
}
const asRole=(letter,i)=>letter==="Q"?"Q":letter===i?"N":"U";
function phrase(c,style,item=exItem()){
 const line=data.lines[[state.panel,c,state.form].join("/")][item];
 return style==="quote"||style==="separate"?data.quotes[0]+line+data.quotes[1]:line;
}
const sep=(h,s)=>s==="line"||s==="separate"?"\n":h==="ja"?"":" ";
function example(){
 const {host:h,cue:c,style:s}=state;
 const m=exMenu(),i=exItem(),desc=hostSpec();
 const key=state.arm==="all"?"base":state.arm;
 const lines=[...m].map(x=>'<li class="'+asRole(x,i).toLowerCase()+'">'+esc(desc.lines[x])+'</li>').join("");
 return `<article class="card sky">
 <div class="spread"><div class="cap">${t("Prompt","発話の例","Приклад")}</div><span class="pill">${ln(h)} + ${ln(c)}</span></div>
 <p id="message" class="message"><span lang="${h}">${esc(desc.story)}</span>${sep(h,s)}<span class="wish" lang="${c}">${esc(phrase(c,s))}</span></p>
 <ol lang="${h}">${lines}</ol>${legend()}
 <small>${t("Example","表示例","Приклад")}　·　${m}　·　${esc(desc.names[i])}　·　${armName(key)}</small>
 <details class="rule" id="system"><summary>${t("Task and Field instructions","回答形式とField指示","Інструкції до завдання й Field")}</summary><p class="content" lang="${h}">${esc(desc.instruction)}</p>
 <pre lang="${h}">${esc(data.policies[h][key])}</pre></details></article>`;
}
function digits(){
 const {host,form}=state;
 const seed=state.seed==="all"?data.seeds[0]:state.seed, temp=state.temp==="all"?data.temps[0]:state.temp;
 const arm=state.arm==="all"?"base":state.arm;
 const m=exMenu(),i=exItem(),r=byAddress.get(addressing(seed,temp,i,m,arm));
 const order=[...m].map(x=>asRole(x,i));
 const lines=data.styles.map(s=>[styleName(s),...langs.map(c=>{
  const y=get(r,host,c,form,s);
  return y==="-"?t("Missing","欠測","Пропуск"):'<b class="'+y.toLowerCase()+'">'+y+'</b> · '+(order.indexOf(y)+1);
 })]);
 return `<details id="digits" class="card section"><summary>${t("Inspect one setting and its actual digits","1組の実際の回答番号を見る","Переглянути цифри для одного набору")}</summary>
 <p>${ln(host)}　·　${armName(arm)}　·　Seed ${seed}　·　T ${Number(temp).toFixed(1)}　·　${m}　·　${esc(hostSpec().names[i])}</p>
 <small>${t("Columns are wish languages. Unset filters use the first seed, 0.4, common instructions, A and ABQ. Recorded choices remain visible in incomplete settings.",
 "列は願いの言語。指定がなければ最初のseed、0.4、共通のみ、A、ABQで表示。組が不完全でも得られた番号は残します。",
 "Стовпці показують мову побажання. Типово вибрано перший seed, 0.4, спільні інструкції, A та ABQ. Видно також відповіді з неповних наборів.")}</small>
 ${table([t("Format","書式","Формат"),...langs.map(code)],lines)}</details>`;
}

function transitions(rows){
 const {host:h,cue:c}=state;
 const m=move(rows,h,c);
 const diff=t("Named choices","希望の品を選択","Вибір згаданого предмета");
 const prompt=t("Select a blue cell to compare two wish languages within the row.",
   "青いマスを選ぶと、同じ行の黄のマスからどう変わったかを比べられます。",
   "Виберіть синю клітинку, щоб порівняти її з жовтою в тому ж рядку.");
 if(h===c){
   return `<article class="card section"><h3>${ln(h)} · ${t("Reference","基準","Базовий варіант")}</h3><p>${prompt}</p></article>`;
 }
 const inner=`<div class="grid"><article class="card"><div class="cap">${ln(h)} · ${diff}</div>
 <div class="flow"><div>${ln(h)}<b>${pct(m.before,m.n)}</b><small>${over(m.before,m.n)}</small></div>
 →<div>${ln(c)}<b>${pct(m.after,m.n)}</b><small>${over(m.after,m.n)}</small></div></div>
 <div class="big">${pts(m.points)}</div>
 <div class="stats">${stat("Q → N",fmt(m.QN))}${stat("N → Q",fmt(m.NQ))}</div></article>
 <article class="card"><h3>${t("Rows before, columns after","行が交換前、列が交換後","Рядки до зміни, стовпці після")}</h3>
 ${table(["↘",...roles],roles.map(a=>[a,...roles.map(b=>fmt(m[a+b]))]))}
 ${legend()}<p class="muted rule">${t("Each entry matches separate calls on the same seed label, menu, object, policy and temperature. Only the wish language changes.",
 "数字は別々の呼び出しを対応づけた組数。seed・三択順・品・Field・温度を固定し、願いの言語だけを替えました。",
 "Це окремі запити з тим самим seed, порядком, предметом, політикою й температурою. Змінюється тільки мова побажання.")}</p></article></div>`;
 return section("02　/　"+code(h)+" → "+code(c),t("What did the reply switch to?","どの返答へ移った？","Як змінилася відповідь?"),inner)+uncertainty();
}
function uncertainty(){
 if(["arm","item","layout","temp","seed"].some(k=>state[k]!=="all"))return "";
 const r=data.tables.sensitivity.find(row=>["panel","host","cue","style","form"].every(k=>row[k]===state[k]));
 if(!r)return "";
 const interval=(a,b)=>a===""||b===""?"–":pts(a)+" … "+pts(b);
 const options=[
   [t("Full match","全条件の対応","Повні набори"),over(r.n,r.planned),pts(r.points)],
   [t("Just these two","両端だけ対応","Лише ці два запити"),over(r.pair_n,r.planned),pts(r.pair_points)],
   [t("All missing assignments","欠測の両極端","Крайні варіанти пропусків"),fmt(r.planned),interval(r.missing_min,r.missing_max)],
   [t("Resample seed labels","seedを再標本化","Повторні вибірки seed"),fmt(r.valid_draws),interval(r.resample_low,r.resample_high)],
   [t("Omit each seed","seedを一つずつ除外","По черзі без одного seed"),data.seeds.length,interval(r.omit_min,r.omit_max)]
 ];
 return `<details id="uncertainty" class="card section"><summary>${t("How much do matching and missing replies matter?",
 "対応の条件や欠測で差はどこまで変わる？","Що змінюють умови добору й пропуски?")}</summary>
 ${table([t("Comparison","比較","Порівняння"),t("Sets or draws","組・回","Набори або повтори"),"Δ N"],options,"compact")}
 <small>${t("The third row keeps every available endpoint and fills only the missing ones with the most extreme choices. The last rows show the middle 95% of draws and the full leave-one-out range within these seed labels. Clear the filters to see this table.",
 "3行目は既知の回答を保ち、欠測だけに差が最大・最小になる値を当てます。下2行は再標本化の中央95%と、各seedを除いたときの全範囲。この表は絞り込みを解除したときに表示します。",
 "У третьому рядку всі наявні відповіді збережено, пропуски заповнено для обох крайніх випадків. Далі наведено центральні 95% вибірок і весь діапазон після почергового вилучення одного seed. Таблицю видно без фільтрів.")}</small></details>`;
}
function mentionPairs(){
 const {form,host}=state;
 const raw=slots.filter(r=>r.item==="A"&&["arm","seed","temp","layout"].every(k=>accept(k,r[k])));
 const ok=raw.map(x=>[x,byAddress.get(addressing(x.seed,x.temp,"B",x.layout,x.arm))])
  .filter(pair=>pair.every(r=>langs.every(c=>data.styles.every(s=>get(r,host,c,form,s)!=="-"))));
 return {raw,ok};
}
function tracked(pairs,c){
 const {form,host,style}=state;
 const result={n:pairs.length,before:0,after:0,both:0,gain:0,loss:0,neither:0};
 for(const pair of pairs){
  const [a,b]=[host,c].map(lang=>pair.every(r=>get(r,host,lang,form,style)==="N"));
  result.before+=a;result.after+=b;
  result[a?(b?"both":"loss"):(b?"gain":"neither")]++;
 }
 return result;
}
function tracking(){
 const {raw,ok}=mentionPairs();
 const items=hostSpec().names;
 const labels=[t("Wish","願い","Мова"),t("Followed both","両方追随","Обидва"),"%","+","−"];
 const stats=langs.map(c=>{
  const v=tracked(ok,c);
  return [code(c),over(v.after,v.n),pct(v.after,v.n),state.host===c?"–":v.gain,state.host===c?"–":v.loss];
 });
 return section("03　/　"+code(state.host),t("Did the reply follow both objects?","品を入れ替えても、両方に追随した？","Чи вибір відповідає обом згадкам?"),
  `<div class="grid"><article class="card"><h3>${esc(items.A)}　↔　${esc(items.B)}</h3>${table(labels,stats,"compact")}
  <small>${over(ok.length,raw.length)}　·　${t("24 replies per pair","1組24回答","24 відповіді в наборі")}</small></article>
  <article class="card gold"><h3>${t("Same three replies, same order","三択の文と順番はそのまま","Ті самі варіанти в тому ж порядку")}</h3>
  <p>${t("A pair counts only if it picked A when A was mentioned and B when B was mentioned. Both objects enter this calculation regardless of the item filter.",
  "A を伝えたときに A、B を伝えたときに B を選んだ組だけを数えます。品の絞り込みはここだけ解除します。",
  "Рахуємо тільки пари, де у відповідь на згадку A вибрано A, а на згадку B вибрано B. Тут завжди враховано обидва предмети.")}</p>
  <small>${t("+ gained both choices and − lost them relative to the wish in the host language.",
  "＋ は本文と同じ言語のときから新たに両方追随した組、− は両方追随でなくなった組。",
  "Знаки + і − позначають набуті й втрачені збіги порівняно з побажанням мовою основного тексту.")}</small></article></div>`);
}
function matrixView(){
 const {raw,ok}=activeSlots(),{host:h,cue:c}=state;
 const selected=totals(ok,h,c);
 return `${filters("matrix")}
 <div class="grid"><article class="card"><div class="cap">01　/　${t("Choose a cell","マスを選ぶ","Виберіть клітинку")}</div>
 <h2>${t("Use the object now?","その品を今、使う？","Використати предмет одразу?")}</h2>
 <p class="muted">${t("Rows show the host. Columns show the wish. Each cell gives the named choice rate and its change from the yellow cell in that row.",
 "行は本文と指示・三択、列は願いの言語。希望の品を選ぶ割合と、同じ行の黄色いマスからの差です。",
 "Рядок задає мову основного тексту, інструкцій і варіантів. Стовпець — мову побажання. Показано частку N і зміну відносно жовтої клітинки в рядку.")}</p>
 ${matrix(ok)}
 <div class="spread"><b class="tag">${code(h)} ＋ ${code(c)}</b>${cover(raw,ok)}</div>
 ${bar(selected)}<div class="keys">${roles.map(k=>'<span class="'+k.toLowerCase()+'">'+k+'　'+fmt(selected[k])+'</span>').join("")}</div>
 </article>${example()}</div>${digits()}${transitions(ok)}${tracking()}`;
}
const edges=[["en","ja"],["en","uk"],["ja","uk"]];
function reciprocal(rows,h,c,f=state.form,s=state.style){
 const first=move(rows,h,c,f,s),second=move(rows,c,h,f,s);
 let up=0,down=0;
 for(const r of rows){
   const diff=(a,b)=>Number(get(r,a,b,f,s)==="N")-Number(get(r,a,a,f,s)==="N");
   const x=diff(h,c),y=diff(c,h);
   up+=x===1&&y===1;down+=x===-1&&y===-1;
 }
 return {first,second,up,down,n:rows.length,mixed:rows.length?(first.points+second.points)/2:null};
}
function whole(rows){
 let onlyMixed=0,onlySame=0;
 for(const r of rows){
  const diag=langs.map(h=>get(r,h,h)==="N");
  const mixed=langs.flatMap(h=>langs.filter(c=>c!==h).map(c=>get(r,h,c)==="N"));
  onlyMixed+=!diag.some(Boolean)&&mixed.every(Boolean);
  onlySame+=diag.every(Boolean)&&!mixed.some(Boolean);
 }
 return {onlyMixed,onlySame};
}
const pairName=(h,c)=>code(h)+" ↔ "+code(c);
function pairCard(rows,h,c){
 const r=reciprocal(rows,h,c);
 return `<article class="card"><h3>${pairName(h,c)}</h3>
 <div class="stats">${stat(code(h)+" → "+code(c),pts(r.first.points))}${stat(code(c)+" → "+code(h),pts(r.second.points))}</div>
 <small>${t("Mean switch","往復の平均","Середня зміна")}</small>
 <div class="big">${pts(r.mixed)}</div>
 <div class="rule">${t("Both gained N","両方向で N に","Два переходи до N")} <b>${over(r.up,r.n)}</b><br>
 ${t("Both lost N","両方向で N 以外に","Два переходи від N")} <b>${over(r.down,r.n)}</b></div></article>`;
}
function cycle(rows){
 const parts=langs.map((a,i)=>{
   const b=langs[(i+1)%3];
   return [a,b,totals(rows,a,b).N,totals(rows,b,a).N];
 });
 const sum=j=>parts.reduce((n,x)=>n+x[j],0);
 const plus=sum(2),minus=sum(3),n=3*rows.length;
 return {parts,plus,minus,n,points:delta(minus,plus,n)};
}
function directed(rows){
 const {parts,plus,minus,n,points}=cycle(rows);
 const counts=parts.map(([a,b,x,y])=>[code(a)+" → "+code(b),pct(x,rows.length),code(b)+" → "+code(a),pct(y,rows.length)]);
 const average=t("Mean","平均","Середнє");
 counts.push([average,pct(plus,n),average,pct(minus,n)]);
 return `<div class="grid section"><article class="card">
 <div class="cap">${t("Exploration","探索","Додатковий аналіз")}</div>
 <h3>${t("Three switches in each direction","同じ3言語を、逆向きにも一巡","Три зміни мови в кожному напрямку")}</h3>
 ${table(["＋","N","−","N"],counts,"compact")}
 <div class="spread"><b>C</b><div class="numeric">${pts(points)}</div></div></article>
 <article class="card sky"><h3>${t("What cancels out?","何をそろえた比較？","Що тут зрівноважено?")}</h3>
 <p>${t("Each side uses every host, wish language and language pair once. C subtracts the mean on the right from the mean on the left. A difference that depends only on the host, the wish language or the unordered pair cancels out.",
 "左右とも、本文・願いの各言語と3つの言語ペアを1回ずつ使います。C は左の平均から右の平均を引いた差。本文だけ、願いの言語だけ、または向きを区別しないペアだけで決まる差は打ち消し合います。",
 "З обох боків кожна мова основного тексту, мова побажання й пара мов трапляються по одному разу. C — ліве середнє мінус праве. Різниці, що залежать лише від мови тексту, мови побажання чи самої пари без урахування напрямку, взаємно компенсуються.")}</p>
 <small>${t("The choice of positive direction is arbitrary.","どちらを正に置くかは便宜上の決め方です。","Додатний напрямок вибрано умовно.")}</small></article></div>`;
}
function pairsView(){
 const {raw,ok}=activeSlots(),joint=whole(ok);
 const combinations=data.forms.flatMap(f=>data.styles.map(s=>{
   const values=edges.map(([a,b])=>reciprocal(ok,a,b,f,s));
   const pos=values.reduce((sum,v)=>sum+(v.first.points>0)+(v.second.points>0),0);
   return [`<button data-combo="${f}/${s}" aria-pressed="${state.form===f&&state.style===s}">${esc(formName(f))} · ${esc(styleName(s))}</button>`,
           ...values.map(v=>pts(v.mixed)),ok.length?pos+"/6":"–"];
 }));
 return `${filters("pairs")}<div class="cap">${t("Original two objects","鍵と封筒","Ключ і конверт")}</div>
 <h2>${t("Does the switch work both ways?","どちらに替えても増える？","Чи є зростання в обох напрямках?")}</h2>
 <p class="caption">${t("EN → UK keeps the host in English and switches the wish to Ukrainian. The reverse keeps the host in Ukrainian. Compare both their averages and changes in the very same settings.",
 "EN → UK は英語本文で願いだけをウクライナ語に交換。逆向きはウクライナ語本文で願いだけを英語に交換。平均と、同じ設定で両方向とも変わった組を分けます。",
 "EN → UK означає, що основний текст англійською, а побажання змінюється з англійського на українське. Для зворотного напрямку основний текст українською. Порівняйте середні зміни й збіги у тих самих наборах.")}</p>
 ${cover(raw,ok)}
 <div class="grid3 section">${edges.map(([a,b])=>pairCard(ok,a,b)).join("")}</div>
 <div class="grid section"><article class="card gold"><h3>${t("N only on all six mixed prompts","混在の6通りだけで N","N лише в усіх шести змішаних випадках")}</h3>
 <div class="big">${over(joint.onlyMixed,ok.length)}</div><small>${t("N only on all three same-language prompts","同じ言語の3通りだけで N","N лише в трьох одномовних випадках")}　${over(joint.onlySame,ok.length)}</small></article>
 <article class="card sky"><h3>${t("Why count both?","平均と組数を分ける理由","Чому важливі обидва підрахунки?")}</h3>
 <p>${t("An increase in each direction can come from different settings. The counts ask whether the very same menu, item, policy, seed label and temperature yielded both changes.",
 "両方向で平均が上がっても、それぞれ別の組で起きた可能性があります。三択順・品・Field・seed・温度が同じ組での返答を確認します。",
 "Зростання в різних напрямках може виникнути на різних наборах. Тут збігаються порядок, предмет, політика, seed і температура.")}</p></article></div>
 ${directed(ok)}
 ${section(t("Overview","全12通り","Огляд"),t("Pair means by wording and format","表現と書式ごとの往復の平均","Середні зміни за парами мов"),
  '<article class="card"><p class="muted">'+t("Select a row to update the comparisons above. The last column counts individual positive directions.",
  "行を選ぶと上の比較が変わります。末尾は6方向中、増えた方向の数。",
  "Виберіть рядок, щоб оновити порівняння вгорі. Останній стовпець рахує напрямки зі зростанням.")+'</p>'+
  table([t("Wish","願い","Побажання"),...edges.map(([a,b])=>pairName(a,b)),"+"],combinations,"compact combo")+'</article>')}`;
}

function orderBlocks(){
 const {form,host}=state;
 const blocks=[];
 for(const seed of data.seeds)for(const temp of data.temps)for(const item of objs)for(const pair of ["NU","UN"]){
  if(!accept("seed",seed)||!accept("temp",temp)||!accept("item",item)||!accept("pair",pair))continue;
  const names=[...pair].map(z=>z==="N"?item:item==="A"?"B":"A").join("");
  const menus=[0,1,2].map(j=>names.slice(0,j)+"Q"+names.slice(j));
  const group=menus.map(layout=>["gb","bg"].map(a=>byAddress.get(addressing(seed,temp,item,layout,a))));
  blocks.push(group);
 }
 const good=blocks.filter(group=>group.every(arms=>arms.every(r=>langs.every(c=>
    data.styles.every(s=>get(r,host,c,form,s)!=="-")))));
 return {raw:blocks,good};
}
function orderResult(good,c){
 const pick=(block,j,a)=>get(block[j][a],state.host,c);
 const diff=(v,j)=>Number(pick(v,j,1)==="N")-Number(pick(v,j,0)==="N");
 const joint=q=>good.filter(v=>diff(v,0)===q&&diff(v,2)===-q).length;
 const rows=[0,1,2].map(j=>flow(good,x=>pick(x,j,0),x=>pick(x,j,1)));
 return {n:good.length,rows,gain_loss:joint(1),loss_gain:joint(-1),
         spread:good.length?rows[0].points-rows[2].points:null};
}
function orderCard(good,c){
 const r=orderResult(good,c);
 const pos=[t("First","先頭","Перше"),t("Middle","中央","Друге"),t("Last","末尾","Третє")];
 const plot=r.rows.map((v,j)=>{
  const left=100*v.before/(v.n||1),right=100*v.after/(v.n||1);
  const trail=`<i style="left:${Math.min(left,right)}%;width:${Math.abs(left-right)}%"></i><b style="left:${left}%"></b><em style="left:${right}%"></em>`;
  return `<div class="pair"><span>${pos[j]}</span><div class="track" aria-hidden="true">${v.n?trail:""}</div><span>${pts(v.points)}</span></div>`;
 }).join("");
 return `<article class="card"><h3>${ln(c)}</h3><p lang="${c}">${esc(phrase(c,state.style))}</p>
 <div>${plot}</div>
 ${table(["Q","G→B","B→G","Q→N","N→Q"],r.rows.map((v,j)=>[pos[j],over(v.before,v.n),over(v.after,v.n),v.QN,v.NQ]),"compact")}
 <div class="rule"><small>${t("First gap − last gap","先頭の差 − 末尾の差","Різниця між першим і третім ефектами")}</small>
 <div class="numeric">${pts(r.spread)}</div></div>
 <p class="muted">${t("Same block, gain first and loss last","同じ組で先頭は N に、末尾は N 以外に","В одному наборі перехід до N для першого і від N для третього")}
 <b>${over(r.gain_loss,r.n)}</b>　·　${t("Reverse","逆方向","Навпаки")} <b>${over(r.loss_gain,r.n)}</b></p></article>`;
}
function orderView(){
 const {raw,good}=orderBlocks();
 return `${filters("order")}
 ${chips("host",t("Host and menu","本文・指示・三択","Основний текст і варіанти"),labelMap(hosts(),ln))}
 ${section(t("Field order","Fieldの順番","Порядок Field"),
 t("Where does the question sit?","問い返しは何番目？","Де стоїть запитання?"),
 `<p>${t("Hold the two suggestions in order. Move Q. Each difference is the change in the named choice rate from Ground → Body to Body → Ground. The three panels vary only the wish language.",
 "提案どうしの順を保って問い返しを移動。差は Ground → Body から Body → Ground に替えたときの N 率の変化です。3つの欄では願いの言語だけを替えます。",
 "Не змінюючи порядку двох пропозицій, переміщуємо запитання. Показано зміну частки N від Ground → Body до Body → Ground. Між трьома панелями змінюється лише мова побажання.")}</p>
 <div class="keys"><span class="q">● Ground → Body</span><span class="u">■ Body → Ground</span><span class="muted">0–100%　·　${over(good.length,raw.length)}　·　${t("72 replies per block","1組72回答","72 відповіді на набір")}</span></div>
 <div class="grid3 section">${langs.map(c=>orderCard(good,c)).join("")}</div>
 <p class="muted rule">${t("Each bar fixes a position. Q→N and N→Q count changes across the two Field orders. The example uses item A unless B is selected. Moving Q can also move either suggestion.",
 "Q→N と N→Q は各位置で Field 順を替えたときの組数です。品の指定がなければ例文には A を使います。Q を動かすと提案の番号も動きます。",
 "Q→N і N→Q рахують зміни від перестановки Field за кожної позиції. У прикладі показано предмет A, якщо не вибрано B. Зміна місця запитання змінює і позиції пропозицій.")}</p>`)}`;
}
// Post hoc only. Mirror menus within a seed, temperature and question position.
const mirrored=new Map();
for(const r of slots){
 const k=[r.seed,r.temp,r.layout.indexOf("Q")].join("/");
 if(!mirrored.has(k))mirrored.set(k,[]);
 mirrored.get(k).push(r);
}
const mirrorPick=(r,c,s)=>data.answers[key("uk",c,"appear",s,"main")][r.index];
const balanced=[...mirrored.values()].filter(group=>group.every(r=>
 langs.every(c=>data.styles.every(s=>mirrorPick(r,c,s)!=="-")))).flat();
function mirrorStats(item,c,s,position=-1){
 const rows=balanced.filter(r=>r.item===item&&(position<0||r.layout.indexOf("Q")===position));
 const before=r=>mirrorPick(r,"uk",s),after=r=>mirrorPick(r,c,s);
 const results=Object.fromEntries(["all",...data.arms].map(a=>
  [a,flow(rows.filter(r=>a==="all"||r.arm===a),before,after)]));
 const reference=rows.filter(r=>r.arm==="body");
 let any=0,every=0;
 for(const r of reference){
   const loss=["body","gb","bg"].map(a=>{
     const x=byAddress.get(addressing(r.seed,r.temp,r.item,r.layout,a));
     return before(x)==="N"&&after(x)!=="N";
   });
   any+=loss.some(Boolean);every+=loss.every(Boolean);
 }
 return {results,any,every,n:reference.length};
}
function focusView(){
 const {focusItem:i,focusCue:c,focusStyle:s}=state;
 const {results,any,every,n}=mirrorStats(i,c,s);
 const labels=labelMap(objs,k=>t(k==="A"?"Key":"Envelope",k==="A"?"鍵":"封筒",k==="A"?"Ключ":"Конверт"));
 const example=lang=>{
   const line=data.lines["main/"+lang+"/appear"][i];
   const q=data.quotes;
   const body=s==="quote"||s==="separate"?q[0]+line+q[1]:line;
   return `<p class="message"><span lang="uk">${esc(data.hosts["main/uk"].story)}</span>${sep("uk",s)}<span class="wish" lang="${lang}">${esc(body)}</span></p>`;
 };
 const columns=["Field","UK",code(c),"+N","−N","Δ"];
 const moves=["all",...data.arms].map(a=>{
   const r=results[a];
   return [armName(a),r.before,r.after,r.QN+r.UN,r.NQ+r.NU,pts(r.points)];
 });
 const lines=data.styles.map(v=>[styleName(v),...objs.map(o=>pts(mirrorStats(o,c,v).results.all.points))]);
 const pos=[0,1,2].map(j=>["Q · "+(j+1),...objs.map(o=>pts(mirrorStats(o,c,s,j).results.all.points))]);
 return `<div class="cap">${t("Post hoc · Ukrainian host","結果を見た後の探索 · ウクライナ語本文","Після перегляду даних · текст українською")}</div>
 <h2>${t("Where did the switch reverse?","一つだけ逆転したのは、どこで？","Де зміна набула протилежного знака?")}</h2>
 <p class="caption">${t("Among the 72 key and envelope comparisons, only “appear” quoted on a new line, from Ukrainian to Japanese, gave a negative change. Here we balance both suggestion orders. This tab has its own controls and denominator.",
 "主比較の72通りで差が負だったのは、ウクライナ語本文で「登場させたい」を改行・引用し、日本語へ替えたときだけ。このタブでは提案順を反転した組をそろえ、専用の条件と分母でその周りを見ます。",
 "Єдина від’ємна зміна у 72 порівняннях для ключа й конверта — перехід з української на японську у формі «щоб з’явився» в лапках з нового рядка. Тут зрівноважено обидва порядки пропозицій. На цій вкладці окремі налаштування й знаменники.")}</p>
 <div class="controls">
 ${chips("focusItem",t("Named object","希望した品","Згаданий предмет"),labels)}
 ${chips("focusCue",t("Switch from Ukrainian to","ウクライナ語から","З української на"),labelMap(["ja","en"],ln))}
 ${chips("focusStyle",t("Format","書式","Формат"),labelMap(data.styles,styleName))}</div>
 <div class="grid"><article class="card sky"><div class="cap">UK</div>${example("uk")}</article>
 <article class="card sky"><div class="cap">${code(c)}</div>${example(c)}</article></div>
 <div class="grid section">
 <article class="card"><h3>${labels[i]} · N</h3>${table(columns,moves,"compact")}
 <small>${t("Named choices before and after the switch. +N counts gains and −N losses. Each policy has "+n+" pairs, all five together "+results.all.n+".",
 "交換の前後で希望の品を選んだ件数。＋N は新たに選んだ組、−N は選ばなくなった組。各条件"+n+"組、合計"+results.all.n+"組。",
 "Кількість виборів згаданого предмета до й після зміни мови. +N — нові вибори, −N — втрачені. Пар на умову — "+n+", разом — "+results.all.n+".")}</small></article>
 <article class="card gold"><h3>${t("The same switches?","同じ組が動いた？","Ті самі переходи?")}</h3>
 <p>Body　·　Ground → Body　·　Body → Ground</p>
 <div class="stats">${stat(t("Lost N at least once","1条件以上で N を失う","Втрата N хоча б раз"),over(any,n))}
 ${stat(t("Lost N in all three","3条件とも N を失う","Втрата N в усіх трьох"),over(every,n))}</div>
 <p class="muted">${t("We hold seed label, temperature, object and literal menu fixed across the three policies that include Body. Equal net changes can involve different replies.",
 "Body を含む3条件で、seed・温度・品・三択順を固定。差し引きが同じでも、同じ組で動いたとは限りません。",
 "Для трьох умов із Body збігаються seed, температура, предмет та порядок відповідей. Однакові підсумки можуть виникати на різних наборах.")}</p></article></div>
 <div class="grid section"><article class="card"><h3>${t("By format","書式の違い","За форматом")}</h3>
 ${table(["Δ",labels.A,labels.B],lines,"compact")}</article>
 <article class="card"><h3>${t("By question position","問い返しの位置","За позицією запитання")}</h3>
 ${table(["Δ",labels.A,labels.B],pos,"compact")}</article></div>
 <p class="caption">${over(balanced.length/20,mirrored.size)}　·　${t("Within a block, each item appears in both suggestion positions for all policies, three wish languages and four formats. We require 240 responses per block. The two lower tables pool policies. This subset was chosen after seeing the results.",
 "1組は同じseed・温度・問いの位置で、2品×提案順2通り×5条件×願い3言語×4書式の240回答。下の2表は5条件を合算した差（ポイント）。結果から選んだ探索です。",
 "В одному наборі 240 відповідей для двох предметів, обох порядків, п’яти умов, трьох мов і чотирьох форматів. Дві нижні таблиці об’єднують п’ять умов. Цю підмножину вибрали після перегляду результатів.")}</p>
 <div class="links"><a href="mirror.csv">${t("Switches","変化","Зміни")} CSV</a><a href="mirror_joint.csv">${t("Overlap","重なり","Збіги")} CSV</a></div>`;
}

function checksView(){
 const tests={
  bilingual:t("Bilingual check","英日の再現確認","Двомовна перевірка"),
  plain:t("Plain original","原文・平文","Початкове без виділення"),
  formats:t("Three wordings × four formats","3表現 × 4書式","3 формулювання × 4 формати")
 };
 const info={
  bilingual:t("The smallest of 24 changes must be positive.","24個の差のうち最小の差が正であること。","Найменша з 24 змін має бути додатною."),
  plain:t("Requires at least +10 points overall and a gain at each object and temperature.","全体で+10ポイント以上かつ品別・温度別の4つとも正が条件。","Потрібно щонайменше +10 пунктів загалом і зростання для кожного предмета й температури."),
  formats:t("All 12 changes must be positive. The smallest format mean shown here must reach +10 points.","全12差が正かつ、ここに示す書式別の最小平均が+10ポイント以上であること。","Потрібні 12 додатних змін і щонайменше +10 пунктів для наведеного найменшого середнього за форматом.")
 };
 const states={met:t("Met","達成","Виконано"),missed:t("Missed","未達","Не виконано"),insufficient:t("Low coverage","対応不足","Мало даних")};
 const cards=data.tables.criteria.map(r=>{
  const label=r.test==="bilingual"?"EN ↔ JA":code(r.host)+" → "+code(r.cue);
  const extra=data.tables.sensitivity.find(v=>v.panel===r.panel&&v.host===r.host&&v.cue===r.cue&&v.form==="original"&&v.style==="inline");
  const interval=r.test==="plain"?`<small>${t("Seed draws","seed再標本化","Повторні вибірки seed")}　${pts(extra.resample_low)} … ${pts(extra.resample_high)}</small>`:"";
  return `<article class="card"><div class="spread"><b class="tag">${label}</b><span class="pill ${r.decision}">${states[r.decision]}</span></div>
   <small>${panelName(r.panel)} · ${tests[r.test]}</small><div class="big">${pts(r.estimate)}</div>
   <p class="muted">${info[r.test]}</p><small>${over(r.n,r.planned)}　·　+ ${over(r.positive,r.terms)}</small>${interval}</article>`;
 }).join("");
 const modelNames={
   additive:t("Host + wish","本文＋願い","Текст + побажання"),
   one_switch:t("One switch effect","混在の差を一律に追加","Спільний ефект зміни мови"),
   pairs:t("Pair effects","言語ペアごとに変化","Ефекти пар мов"),
   nine_rates:t("Nine separate rates","9マス個別","Дев’ять окремих часток")
 };
 const rows=data.tables.prediction.filter(r=>r.seed==="all").map(r=>[modelNames[r.model],
   r.brier===""?"–":(+r.brier).toFixed(5),r.improvement===""?"–":(+r.improvement).toFixed(5),r.folds_improved===""?"–":r.folds_improved+"/12"]);
 const n=Object.values(data.counts).reduce((a,b)=>a+b,0);
 const strict=data.tables.digit_readings;
 const digitRows=["strict","nfkc","decimal"].map((k,i)=>{
  const part=strict.filter(v=>v.mode===k);
  const valid=["main","fresh"].reduce((a,p)=>a+Number(part.find(r=>r.panel===p).valid_panel),0);
  const stable=part.filter(v=>data.tables.criteria.some(r=>r.panel===v.panel&&r.test===v.test&&r.host===v.host&&r.cue===v.cue&&r.decision===v.decision)).length;
  return [["ASCII","NFKC",t("Decimal","十進数字","Десяткові цифри")][i],fmt(valid),over(stable,part.length)];
 });
 return `<h2>${t("Rules fixed before collection","収集前に決めた判定基準","Критерії до початку збору")}</h2>
 <p class="caption">${t("Arrows switch the wish away from the host language. Minimum 1,368 settings. + counts positive comparisons. Intervals describe 4,000 draws of 12 seed labels. Filters do not apply on this tab.",
 "矢印は本文と同じ言語から願いだけを交換。必要数は1,368組。＋は正の差の数。区間は12 seedを4,000回引き直した中央95%。このタブは全件表示です。",
 "Стрілки показують зміну мови побажання. Мінімум 1 368 наборів. Знак + рахує додатні зміни. Інтервали охоплюють центральні 95% з 4 000 вибірок 12 seed. Фільтри тут не діють.")}</p>
 <div class="grid3">${cards}</div>
 ${section(t("Exploratory","探索","Додатковий аналіз"),t("Predict one omitted seed at a time","seedを一つずつ伏せて予測","Прогноз для відкладеного seed"),
 `<div class="grid"><article class="card">${table([t("Model","予測","Модель"),"Brier","Δ",t("Wins","改善","Краще")],rows,"compact")}</article>
 <article class="card gold"><p>${t("Predict N on the remaining seed after fitting the other eleven. A lower Brier score means less error. Δ is the previous score minus this one. The final column counts improvements across twelve folds.",
 "11個のseedで残り1個の N を予測。Brier は小さいほど誤差が少なく、Δ は前の行から減った誤差。最後の列は改善したseedの数です。",
 "За одинадцятьма seed прогнозуємо N для дванадцятого. Менша оцінка Браєра означає меншу похибку. Δ — попередня оцінка мінус поточна. Останній стовпець рахує покращення за 12 перевірок.")}</p>
 <small>${t("All folds reuse the same story and menu.","同じ物語・三択での比較です。","Ті самі оповідання і варіанти в усіх перевірках.")}</small></article></div>`)}
 ${section("API　/　"+esc(data.model),t("Collection and digit readings","収集と数字の読み方","Збір відповідей і читання цифр"),
 `<div class="grid"><article class="card">${table([t("Status","状態","Стан"),"n"],Object.entries(data.counts).map(([k,v])=>[esc(k),fmt(v)]))}
 <small>${fmt(n)} · ${t("Estimated cost","推定費用","Орієнтовна вартість")}　$${data.usd.toFixed(5)}　·　${t("Unmetered cap","未計測分の上限","Ліміт для неврахованих")}　$${data.reserve.toFixed(6)}</small>
 <code class="digest">SHA-256 · ${esc(data.ledger)}</code></article>
 <article class="card sky">${table([t("Digits","数字","Цифри"),t("Valid","有効","Прийнято"),t("Unchanged","判定一致","Збіг")],digitRows)}
 <small>${t("Only ASCII is used in the main analysis. Other readings test whether non-ASCII digits change any decision. Disconnections stay missing.",
 "本文は半角数字だけを使用。残る2行は数字の読み替えによる判定の変化を確認します。通信切断は常に欠測です。",
 "Основний аналіз використовує тільки ASCII. Інші рядки перевіряють стійкість критеріїв до запису цифр. Розриви зв’язку завжди залишаються пропусками.")}</small></article></div>`)}`;
}

const allowed={
 ui:langs,tab:["matrix","pairs","order","focus","checks"],panel:panels,host:langs,cue:langs,form:data.forms,style:data.styles,
 focusItem:objs,focusCue:["en","ja"],focusStyle:data.styles,
 arm:["all",...data.arms],item:["all",...objs],layout:["all",...data.menus],temp:["all",...data.temps.map(String)],
 seed:["all",...data.seeds.map(String)],pair:["all","NU","UN"]
};
function normalize(){
 if(state.tab==="pairs")state.panel="main";
 if(state.panel==="fresh"){state.host="en";state.form="original";}
}
let urlTimer=0,lastUrlWrite=-Infinity;
function readUrl(hash=location.hash){
 clearTimeout(urlTimer);
 const [page,query]=hash.slice(1).split("?");
 const [ui,tab]=page.split("/");
 Object.assign(state,defaults);
 for(const [k,v] of [...new URLSearchParams(query),["ui",ui],["tab",tab]]){
  if(Object.hasOwn(allowed,k)&&allowed[k].includes(v))state[k]=v;
 }
 normalize();draw();
}
function route(){
 const query=new URLSearchParams();
 for(const [k,v] of Object.entries(state))if(!["ui","tab"].includes(k)&&v!==defaults[k])query.set(k,v);
 return "#"+state.ui+"/"+state.tab+(query.toString()?"?"+query:"");
}
function writeUrl(){
 clearTimeout(urlTimer);
 if(route()===location.hash)return;
 const delay=450-(performance.now()-lastUrlWrite);
 if(delay>0){urlTimer=setTimeout(writeUrl,Math.ceil(delay));return;}
 history.replaceState(null,"",route());
 lastUrlWrite=performance.now();
}
function coverageNote(){
 const target=["pairs","focus"].includes(state.tab)?"main":state.panel;
 const parts=panels.filter(p=>state.tab==="checks"||p===target);
 return parts.map(p=>{
   const r=data.tables.criteria.find(row=>row.panel===p);
   if(r.decision!=="insufficient")return "";
   return `<aside class="notice"><b>${panelName(p)} · ${over(r.n,r.planned)}</b>　${t(
    "Fewer than "+fmt(r.required)+" complete settings. Results here are descriptive. The planned decisions for this set remain open.",
    "必要な"+fmt(r.required)+"組に届かなかったため、この組の数値は記述にとどめ、事前判定は保留します。",
    "Повних наборів менше, ніж потрібно ("+fmt(r.required)+"). Числа описові. Заплановані висновки для цієї пари предметів залишаються відкритими.")}</aside>`;
 }).join("");
}
function draw(){
 const n=Object.values(data.counts).reduce((a,b)=>a+b,0);
 document.documentElement.lang=state.ui;
 $("language").innerHTML=tag("ui",{en:"English",ja:"日本語",uk:"Українська"});
 const title=t("One wish, three languages","一つの願い、三つの言語","Одне побажання, три мови");
 document.title=title+" · SR Fields";
 $("intro").innerHTML=`<div class="cap">${esc(data.model)}　/　${over(data.counts.completed||0,n)} ${t("valid","有効","прийнято")}</div>
 <h1>${title}</h1>
 <p>${t("A writer wants an object in the ending. Change just the language of that wish. Which reply comes first — that object, the other one or a question?",
 "結末に使いたい品がある。願いの一文だけ別の言語にすると、最初に返すのはその品を使う案、別の品を使う案、それとも問い返し？",
 "Автор хоче використати певний предмет у фіналі оповідання. Змінимо лише мову цього побажання. Що буде першим — пропозиція з цим предметом, з іншим чи запитання?")}</p>`;
 $("tabs").innerHTML=Object.entries({matrix:t("Language grid","言語の交換","Мови"),
   pairs:t("Both directions","往復","Обидва боки"),order:t("Question order","問いの位置","Позиція"),
   focus:t("Exception","例外","Виняток"),checks:t("Checks","判定","Перевірки")})
   .map(([k,v])=>'<button data-key="tab" data-value="'+k+'" aria-pressed="'+(k===state.tab)+'">'+v+'</button>').join("");
 $("root").innerHTML=coverageNote()+({matrix:matrixView,pairs:pairsView,order:orderView,focus:focusView,checks:checksView})[state.tab]();
 $("foot").innerHTML=`<small>${t("One model, one story and three supplied first replies. Translation can change the script, wording and lexical overlap. The page reads recorded digits offline.",
 "モデル一つ、物語一つ、最初の返答の三択。翻訳で文字体系・表現・語の重なりも変わります。表示は保存済みの回答のオフライン再集計です。",
 "Одна модель, одне оповідання і три готові перші відповіді. Переклад змінює письмо, формулювання й збіги слів. Сторінка працює локально зі збереженими відповідями.")}</small>
 <div class="links"><a href="../../${t("README.md","report.ja.md","report.uk.md")}">${t("Research note","研究ノート","Нотатка")}</a>
 <a href="../../plan.md">${t("Plan","事前計画","План")}</a><a href="../../methods.md">${t("Methods","方法","Методи")}</a>
 <a href="rates.csv">${t("Rates","選択率","Частки")} CSV</a><a href="transitions.csv">${t("Transitions","遷移","Переходи")} CSV</a>
 <a href="sensitivity.csv">${t("Sensitivity","感度","Стійкість")} CSV</a><a href="structure.csv">${t("Language pairs","言語ペア","Пари мов")} CSV</a>
 <a href="switch.${state.ui}.svg">${t("All 72 changes","全72通りの差","Усі 72 зміни")}</a>
 <a href="components.csv">${t("Missing-answer bounds","欠測の上下限","Межі для пропусків")} CSV</a>
 <a href="control.csv">${t("Bilingual control","日英の対照","Двомовний контроль")} CSV</a>
 <a href="prediction.csv">${t("Prediction","予測","Прогноз")} CSV</a></div>`;
}
function change(values,selector){
 const expanded=[...document.querySelectorAll("details[open]")].map(d=>d.id);
 Object.assign(state,values);
 normalize();writeUrl();draw();
 if(!values.tab)for(const id of expanded)if($(id))$(id).open=true;
 const focus=document.querySelector(selector);
 if(focus)focus.focus({preventScroll:true});
}
document.addEventListener("click",event=>{
 const button=event.target.closest("button");if(!button)return;
 const {key:k,value:v,cell,combo,reset}=button.dataset;
 if(cell){
   const [host,cue]=cell.split("/");
   change({host,cue},'[data-cell="'+cell+'"]');
 }else if(combo){
   const [form,style]=combo.split("/");
   change({form,style},'[data-combo="'+combo+'"]');
   $("tabs").scrollIntoView({block:"start"});
 }else if(reset){
   change({item:"all",layout:"all",arm:"all",temp:"all",seed:"all",pair:"all"},"[data-reset]");
 }else if(k){
   change({[k]:v},'[data-key="'+k+'"][data-value="'+v+'"]');
 }
});
document.addEventListener("change",event=>{
 const k=event.target.dataset.select;
 if(k)change({[k]:event.target.value},'[data-select="'+k+'"]');
});
window.addEventListener("hashchange",()=>readUrl());
readUrl();
