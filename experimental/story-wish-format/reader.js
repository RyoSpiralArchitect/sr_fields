"use strict";
const $=id=>document.getElementById(id);
const roles=["N","U","Q"],langs=["en","ja"],objs=["A","B"],panels=["main","fresh"];
const def={ui:"en",tab:"wish",panel:"main",host:"en",form:"original",style:"inline",cue:"en",
 arm:"all",item:"all",layout:"all",temp:"all",seed:"all",pair:"all",mode:"switch"};
const state={...def};
const t=(ja,en)=>state.ui==="ja"?ja:en;
const ln=c=>c==="ja"?t("日本語","JA"):t("英語","EN");
const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const fmt=v=>Number(v).toLocaleString("en-US");
const over=(n,d)=>fmt(n)+"/"+fmt(d);
const pct=(n,d)=>d?(n*100/d).toFixed(1)+"%":"–";
const pts=x=>x===""||x==null?"–":(+x>0?"+":"")+(+x).toFixed(1)+t(" pt"," pp");
const range=(x,y)=>x===""||y===""?"–":pts(x)+" … "+pts(y);
const labels=(arr,fn)=>Object.fromEntries(arr.map((k,i)=>[k,fn(k,i)]));
const panelName=p=>p==="main"?t("鍵と封筒","Key & envelope"):t("銀貨とノート","Coin & notebook");
const armName=p=>({base:t("共通のみ","Baseline"),ground:"Ground",body:"Body",gb:"Ground → Body",bg:"Body → Ground",all:t("全5条件","All five")})[p];
const formName=f=>({original:t("使いたい","I want to use"),like:t("使えたら","I'd like to use"),appear:t("登場させたい","I want … to appear")})[f];
const styleName=i=>({inline:t("平文","Plain"),quote:t("引用","Quoted"),line:t("改行","New line"),separate:t("改行＋引用","Both")})[i];
const roleName=c=>({N:t("既出の品","Named"),U:t("もう一つ","Other"),Q:t("問い返し","Question")})[c];
const all=()=>t("すべて","All");
const noun=(i,c=state.host,p=state.panel)=>data.nouns[p+c][i];
const exItem=()=>state.item==="all"?"A":state.item;
const exMenu=()=>state.layout==="all"?"ABQ":state.layout;
const forms=()=>state.panel==="main"?data.forms:["original"];
const tags=(k,options)=>'<div class="chips">'+Object.entries(options).map(([v,h])=>
 '<button data-key="'+k+'" data-value="'+v+'" aria-pressed="'+(String(state[k])===v)+'">'+esc(h)+'</button>').join("")+'</div>';
const chips=(k,label,options)=>'<fieldset><legend>'+label+'</legend>'+tags(k,options)+'</fieldset>';
const select=(k,text,options)=>'<label>'+text+'<select data-select="'+k+'">'+Object.entries(options).map(([v,h])=>
 '<option value="'+v+'" '+(String(state[k])===v?"selected":"")+'>'+esc(h)+'</option>').join("")+'</select></label>';
const table=(head,rows,cl="")=>'<table class="'+cl+'"><thead><tr>'+head.map(h=>'<th scope="col">'+h+'</th>').join("")+
 '</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join("")+'</tr>').join("")+'</tbody></table>';
const legend=()=>'<div class="legend">'+roles.map(r=>'<span class="'+r.toLowerCase()+'"><i class="'+r+'"></i>'+r+' · '+roleName(r)+'</span>').join("")+'</div>';
const metric=(title,val)=>'<div class="pill"><div class="note">'+title+'</div><b>'+val+'</b></div>';
const bar=r=>'<div class="bar" aria-hidden="true">'+roles.map(k=>'<i class="'+k+'" style="width:'+100*r[k]/(r.n||1)+'%"></i>').join("")+'</div>';
const key=(f,c,i,p=state.panel,h=state.host)=>[p,h,f,c,i].join("/");
const get=(slot,f,c,i)=>data.answers[key(f,c,i)][slot.index];
const hostSpec=()=>data.hosts[state.panel+"/"+state.host];
const phrase=(f,c,i,item=exItem())=>{
 const raw=data.lines[[state.panel,f,c,item].join("/")];
 return i==="quote"||i==="separate"?data.quotes[0]+raw+data.quotes[1]:raw;
};
const separator=i=>i==="line"||i==="separate"?"\n":state.host==="en"?" ":"";
const asRole=(letter,item)=>letter==="Q"?"Q":letter===item?"N":"U";
const addressing=(seed,temp,item,layout,arm)=>[seed,temp,item,layout,arm].join("/");
const slots=[],byAddress=new Map();
for(const seed of data.seeds)for(const temp of data.temps)for(const item of objs)for(const layout of data.menus)for(const arm of data.arms){
 const row={seed:String(seed),temp:String(temp),item,layout,arm,index:slots.length};
 slots.push(row);byAddress.set(addressing(seed,temp,item,layout,arm),row);
}
const accept=(k,v)=>state[k]==="all"||String(v)===state[k];
function activeSlots(){
 const keys=forms().flatMap(f=>langs.flatMap(c=>data.styles.map(i=>key(f,c,i))));
 const raw=slots.filter(r=>["arm","item","layout","temp","seed"].every(k=>accept(k,r[k])));
 const ok=raw.filter(r=>keys.every(k=>data.answers[k][r.index]!=="-"));
 return {raw,ok};
}
function count(rows,read){
 const result={n:rows.length,N:0,U:0,Q:0};
 for(const r of rows)result[read(r)]++;
 return result;
}
const totals=(rows,f,c,i)=>count(rows,r=>get(r,f,c,i));
function flow(rows,first,second){
 const v=Object.fromEntries(roles.flatMap(x=>roles.map(y=>[x+y,0])));
 for(const r of rows)v[first(r)+second(r)]++;
 const before=v.NN+v.NQ+v.NU,after=v.NN+v.QN+v.UN;
 return {...v,before,after,n:rows.length,delta:rows.length?100*(after-before)/rows.length:null};
}
function filters(){
 return '<div class="controls">'+chips("panel",t("品の組","Object set"),labels(panels,panelName))+
  chips("host",t("本文・指示・三択","Host, policy & menu"),labels(state.panel==="main"?langs:["en"],ln))+
  chips("form",t("願いの言い方","Wording"),labels(forms(),formName))+'</div>';
}
function extra(order=false){
 const used=(order?["item","pair","temp","seed"]:["arm","item","layout","temp","seed"]).filter(k=>state[k]!=="all");
 const object=select("item",t("願いに出した品","Named object"),{all:all(),...labels(objs,i=>noun(i))});
 const temp=select("temp",t("温度","Temperature"),{all:all(),...labels(data.temps,n=>n.toFixed(1))});
 const seeds=select("seed","Seed",{all:all(),...labels(data.seeds,n=>n)});
 const primary=order?select("pair",t("提案の順番","Suggestions"),{all:all(),NU:t("既出が先","N first"),UN:t("別案が先","U first")}):
  select("arm","Field",labels(["all",...data.arms],armName));
 const menu=order?"":select("layout",t("三択の順","Menu"),{all:all(),...labels(data.menus,m=>m.split("").join(" · "))});
 return `<details class="more" id="filters" ${used.length?"open":""}><summary>${t("条件を絞る","Filter settings")}　·　${used.length?used.length+t(" 個を指定"," selected"):all()}</summary>
 <div class="filters">${primary+object+menu+temp+seeds}<button data-reset="1">${t("解除","Reset")}</button></div>
 <small>A · ${esc(noun("A"))}　 B · ${esc(noun("B"))}　 Q · ${roleName("Q")}</small></details>`;
}
function coverage(raw,ok){
 return `<p class="note">${t("同じ設定で","Matched")} ${over(ok.length,raw.length)} ${t("組。各組で","settings. Each requires")} ${forms().length*8} ${t("回答がそろったものを使用。","valid replies.")}</p>`;
}
function example(){
 const h=hostSpec(),m=exMenu(),item=exItem(),{cue,form,style,host}=state;
 const first=esc(h.text),tail=esc(phrase(form,cue,style));
 return `<article class="card wash"><div class="spread"><h3>${t("提示した発話","Message as sent")}</h3>
 <span class="badge">${ln(host)} ＋ ${ln(cue)}</span></div>
 <div class="quote" id="stimulus"><span lang="${host}">${first}</span>${separator(style)}<span lang="${cue}">${tail}</span></div>
 <div class="note">${styleName(style)} · ${state.item==="all"?t("2品のうち一例","One of two objects"):esc(noun(item))} · ${state.layout==="all"?t("全6順から一例","Example order"):t("選択中","Selected")} ${m}</div>
 <ol lang="${host}">${[...m].map(k=>'<li class="'+asRole(k,item).toLowerCase()+'">'+esc(h.lines[k])+'</li>').join("")}</ol>
 ${legend()}<details class="split" id="instruction"><summary>${t("回答形式の指示を見る","Show the instruction")}</summary><p lang="${host}">${esc(h.instruction)}</p></details></article>`;
}
function heat(rows,form){
 const body=data.styles.map(i=>{
  const v=langs.map(c=>totals(rows,form,c,i));
  const buttons=v.map((r,j)=>{
   const hue=225-92*(r.N/(r.n||1)),color="hsl(160,34%,"+(97-(225-hue)*.44)+"%)";
   const active=state.cue===langs[j]&&state.style===i;
   return `<button data-tile="${langs[j]}/${i}" style="--tile:${color}" aria-pressed="${active}" aria-label="${ln(langs[j])} ${styleName(i)} ${pct(r.N,r.n)}">${pct(r.N,r.n)}<span>${over(r.N,r.n)}</span></button>`;
  });
  return [styleName(i),...buttons,pts(rows.length?100*(v[1].N-v[0].N)/rows.length:null)];
 });
 return table([t("書式","Format"),t("英語の願い","EN wish"),t("日本語の願い","JA wish"),t("日 − 英","JA − EN")],body,"matrix");
}
function transitions(rows){
 const {cue,form,style}=state;
 const line=style==="line"||style==="separate";
 const quote=style==="quote"||style==="separate";
 const opts={
  switch:[["en",style],["ja",style],t("言語","Language")],
  quote:[[cue,line?"line":"inline"],[cue,line?"separate":"quote"],t("引用符","Quotation")],
  line:[[cue,quote?"quote":"inline"],[cue,quote?"separate":"line"],t("改行","Line break")],
  combined:[["en","separate"],["ja","inline"],t("英語の独立引用と日本語の平文","Both in EN vs plain JA")]
 };
 const [from,to]=opts[state.mode];
 const moves=flow(rows,r=>get(r,form,...from),r=>get(r,form,...to));
 const say=([c,i])=>ln(c)+" · "+styleName(i);
 return `<section class="section"><div class="kicker">02　/　${t("同じ組を追う","Within each setting")}</div>
 <h2>${t("どの答えから、どの答えへ？","Which replies changed?")}</h2>
 <div class="grid"><article class="card">${tags("mode",labels(Object.keys(opts),k=>opts[k][2]))}
 <div class="split"><b>${say(from)} → ${say(to)}</b>
 <div class="callout">${pts(moves.delta)}</div>
 <p class="note">${t("N を選んだ数","Named choices")}　${fmt(moves.before)} → ${fmt(moves.after)} / ${fmt(moves.n)}</p></div>
 <div class="figures">${metric("Q → N",fmt(moves.QN))}${metric("N → Q",fmt(moves.NQ))}${metric("N → N",fmt(moves.NN))}</div></article>
 <article class="card"><h3>${t("行が交換前、列が交換後","Rows before, columns after")}</h3>
 ${table(["↘",...roles],roles.map(u=>['<strong class="'+u.toLowerCase()+'">'+u+'</strong>',...roles.map(v=>fmt(moves[u+v]))]))}
 ${legend()}<p class="note split">${t("二つの別々の呼び出しを対応づけました。選択肢の順、品、温度、seed、Field 条件は変わりません。","Two independent calls share menu order, object, temperature, seed and policy.")}</p></article></div></section>`;
}
function wishView(){
 const {raw,ok}=activeSlots();
 const current=totals(ok,state.form,state.cue,state.style);
 return `${filters()}${extra()}
 <div class="grid"><article class="card"><div class="kicker">01　/　${t("一文を交換する","Switch the wish")}</div>
 <h2>${t("その品を使う案を選ぶ？","Does the reply use the object?")}</h2>
 <p class="note">${t("マスを選ぶと、発話の例と下の比較が変わります。数値は希望した品を選ぶ割合。","Select a cell to update the example and paired comparison. Each cell shows the named choice rate.")}</p>
 ${heat(ok,state.form)}<div class="split">${coverage(raw,ok)}
 ${bar(current)}<div class="legend">${roles.map(k=>'<span class="'+k.toLowerCase()+'">'+k+'　'+fmt(current[k])+'</span>').join("")}</div></div></article>
 ${example()}</div>${transitions(ok)}${digits()}${reciprocalView(raw)}`;
}

function reciprocal(raw){
 const {form,style}=state;
 const required=Object.keys(data.answers).filter(k=>k.startsWith("main/")).map(k=>data.answers[k]);
 const rows=raw.filter(r=>required.every(seq=>seq[r.index]!=="-"));
 function switchWish(h,c){
  const same=data.answers[key(form,h,style,"main",h)];
  const mixed=data.answers[key(form,c,style,"main",h)];
  return flow(rows,r=>same[r.index],r=>mixed[r.index]);
 }
 const en=switchWish("en","ja"),ja=switchWish("ja","en");
 const gains=(r,h,c)=>Number(data.answers[key(form,c,style,"main",h)][r.index]==="N")-
                       Number(data.answers[key(form,h,style,"main",h)][r.index]==="N");
 const joint=value=>rows.filter(r=>gains(r,"en","ja")===value&&gains(r,"ja","en")===value).length;
 return {n:rows.length,en,ja,both_gain:joint(1),both_loss:joint(-1),
         mixed:rows.length?(en.delta+ja.delta)/2:null,
         language:rows.length?(en.delta-ja.delta)/2:null};
}
function reciprocalView(raw){
 if(state.panel!=="main")return "";
 const {en,ja,n,mixed,language,both_gain,both_loss}=reciprocal(raw);
 const row=(h,a)=>[ln(h),over(a.before,n),over(a.after,n),pts(a.delta)];
 return `<section class="section"><div class="kicker">03　/　${t("探索　／　混在","Exploratory　/　Mixing")}</div>
 <h2>${t("逆向きに言語を替えたら？","What if the language switch runs the other way?")}</h2>
 <div class="grid"><article class="card"><h3>${formName(state.form)}　·　${styleName(state.style)}</h3>
 <p>${t("上の言語指定にかかわらず、本文と同じ言語から、願いだけを別の言語にします。ほかの絞り込みは共通です。","Both hosts are shown. Start in the host language and switch only the wish. The other filters still apply.")}</p>
 ${table([t("本文","Host"),t("同じ言語","Same"),t("混在","Mixed"),t("差","Change")],[row("en",en),row("ja",ja)],"small-table")}
 <small>${over(n,raw.length)}　·　${t("各組で48回答が必要。数は N の選択。","48 replies per setting. Counts show N.")}</small></article>
 <article class="card wash"><h3>${t("二つの読み方","Two ways to average")}</h3>
 <div class="figures">${metric(t("混在 − 同じ言語","Mixed − same"),pts(mixed))}${metric(t("願いの日 − 英","JA − EN wish"),pts(language))}</div>
 <p>${t("一つ目は両方向への入れ替えを平均。二つ目はどちらの本文でも願いを英語から日本語へ替えた差の平均です。片方向だけの変化でも平均は動きます。","The first averages switches in both directions. The second averages switching the wish from English to Japanese across hosts. A single direction can drive an average.")}</p></article></div>
 <p class="note split">${t("結果を見た後の集計。日英どちらの本文でも、混在のときだけ N を選んだ組","Post hoc. In both hosts, only mixed prompts selected N in")}
 <b>${over(both_gain,n)}</b>　·　${t("同じ言語のときだけ N を選んだ組","Only same-language prompts in")} <b>${over(both_loss,n)}</b></p></section>`;
}

function digits(){
 const {form}=state;
 const arm=state.arm==="all"?"base":state.arm,seed=state.seed==="all"?data.seeds[0]:state.seed;
 const temp=state.temp==="all"?data.temps[0]:Number(state.temp);
 const row=byAddress.get(addressing(seed,temp,exItem(),exMenu(),arm));
 const position=exMenu().split("").map(k=>asRole(k,exItem()));
 const text=(c,i)=>{
  const y=get(row,form,c,i);
  return y==="-"?t("欠測","Missing"):'<b class="'+y.toLowerCase()+'">'+y+'</b> · '+(position.indexOf(y)+1);
 };
 return `<details class="section card" id="digits"><summary>${t("表示中の三択で、実際に選んだ番号を見る","Inspect the digits for the displayed menu")}</summary>
 <p>${armName(arm)}　·　Seed ${seed}　·　T ${temp.toFixed(1)}　·　${exMenu()}　·　${esc(noun(exItem()))}</p>
 <p class="note">${t("上で指定しなかった条件は共通のみ、最初の seed、温度0.4、順番 ABQ、品 A を使います。組全体で欠測があっても、この表には得られた番号を残します。","Unset filters use baseline, first seed, temperature 0.4, menu ABQ and item A. Available replies remain visible here even for an incomplete block.")}</p>
 ${table([t("書式","Format"),t("英語の願い","EN wish"),t("日本語の願い","JA wish")],data.styles.map(i=>[styleName(i),...langs.map(c=>text(c,i))]))}</details>`;
}

function wordingView(){
 const {raw,ok}=activeSlots(),{cue,style,form}=state;
 const cards=forms().map(f=>{
  const c=totals(ok,f,cue,style);
  const x=flow(ok,r=>get(r,"original",cue,style),r=>get(r,f,cue,style));
  return `<article class="card ${f===form?"wash":""}"><div class="spread">
   <h3 lang="${cue}" class="example">${esc(phrase(f,cue,style))}</h3>
   <div><b>${pct(c.N,c.n)}</b>　<small>${over(c.N,c.n)}</small></div></div>
   ${bar(c)}
   <small>${f==="original"?t("原文","Original wording"):
    t("原文との差","Change from original")+"　"+pts(x.delta)+"　·　Q → N　"+fmt(x.QN)+"　　N → Q　"+fmt(x.NQ)}</small></article>`;
 }).join("");
 const selected=ok.filter(r=>get(r,form,"ja","inline")==="N"&&get(r,form,"en","inline")!=="N");
 const transformed=data.styles.slice(1).map(i=>[styleName(i),selected.filter(r=>get(r,form,"en",i)==="N").length]);
 const never=selected.filter(r=>data.styles.every(i=>get(r,form,"en",i)!=="N")).length;
 function always(r,c1,c2){
  return data.styles.every(i=>get(r,form,c1,i)==="N"&&get(r,form,c2,i)!=="N");
 }
 const strict=ok.filter(r=>always(r,"ja","en")).length,reverse=ok.filter(r=>always(r,"en","ja")).length;
 return `${filters()}${extra()}
 <div class="spread">${chips("cue",t("願いの言語","Wish language"),labels(langs,ln))}${chips("style",t("書式","Format"),labels(data.styles,styleName))}</div>
 <section class="section"><div class="kicker">${t("探索　／　言い換え","Exploratory　/　Rewording")}</div>
 <h2>${state.panel==="main"?t("言い方を替えると","What changes with the wording?"):t("別の2品で原文を確認","Original wish with two new objects")}</h2>
 <p class="note">${t("例文の品","Example object")}　${esc(noun(exItem(),cue))}　·　${t("率は絞り込み条件に該当する全件です。","Rates pool all selected settings.")}</p>
 <div class="rows">${cards}</div>${legend()}${coverage(raw,ok)}
 </section>
 <section class="section"><div class="kicker">${formName(form)}　·　${t("両言語・全書式","Both wish languages, all formats")}</div>
 <h2>${t("同じ組が動いた？","Were they the same settings?")}</h2>
 <div class="grid"><article class="card"><h3>${t("平文で日本語だけが N だった組","Only plain Japanese chose N")}</h3>
 <div class="callout">${over(selected.length,ok.length)}</div><p>${t("この組の英語に書式を加えると、何組が N を選ぶか。","How many also chose N when the English line was marked?")}</p>
 ${table([t("英語の書式","English format"),"N","%"],[...transformed,[t("3通りのいずれか","Any of the three"),selected.length-never]].map(([i,n])=>[i,fmt(n),pct(n,selected.length)]))}
 <p class="note split">${t("各行は同じ組を含みます。いずれかの行は、1組につき3回の機会があります。","The rows overlap. The last row allows three opportunities per setting.")}</p></article>
 <article class="card wash"><h3>${t("4書式すべてで片方だけが N","One language alone in all four formats")}</h3>
 <p>${t("同じ設定で一方の言語は4回とも N、もう一方は4回とも N 以外になった組を数えます。","Count settings with four named choices in one language and zero named choices in the other.")}</p>
 <div class="figures">${metric(t("日本語だけ","JA only"),over(strict,ok.length))}${metric(t("英語だけ","EN only"),over(reverse,ok.length))}</div>
 <p class="note split">${t("今回の標本での観察です。語の重なりや引用に伴う話者の読み方も変わります。","These are observed patterns. Switching languages or quoting can change word overlap or who appears to be speaking.")}</p></article></div></section>
 ${trackView()}`;
}
function trackView(){
 const {panel,form,host}=state;
 const raw=slots.filter(r=>r.item==="A"&&["arm","temp","layout","seed"].every(k=>accept(k,r[k])));
 const pairs=raw.map(r=>[r,byAddress.get(addressing(r.seed,r.temp,"B",r.layout,r.arm))])
  .filter(pair=>pair.every(r=>langs.every(c=>data.styles.every(i=>get(r,form,c,i)!=="-"))));
 const values=data.styles.map(i=>{
  let en=0,ja=0,both=0;
  for(const pair of pairs){
   const [x,y]=langs.map(c=>pair.every(r=>get(r,form,c,i)==="N"));
   en+=x;ja+=y;both+=x&&y;
  }
  return [styleName(i),over(en,pairs.length),over(ja,pairs.length),en-both,ja-both];
 });
 return `<section class="section"><h2>${t("品を替えても、両方ついてくる？","Did the suggestion follow both objects?")}</h2>
 <div class="card split"><p>${t("三択の並びを固定し、Aを伝えればA、Bを伝えればBを選んだ組。品のフィルターはここだけ解除します。","With the same three lines in the same order, count choosing A for A and B for B. This comparison always uses both items.")}</p>
 ${table([t("書式","Format"),t("英語","EN"),t("日本語","JA"),t("英だけ","EN only"),t("日だけ","JA only")],values,"small-table")}
 <small>${t("16回答を照合","16 replies per match")}　·　${over(pairs.length,raw.length)}　·　A ${esc(noun("A"))}　 B ${esc(noun("B"))}</small></div></section>`;
}
function questionData(){
 const {form}=state;
 const raw=[],good=[];
 for(const seed of data.seeds)for(const temp of data.temps)for(const item of objs)for(const order of ["NU","UN"]){
  if(!accept("seed",seed)||!accept("temp",temp)||!accept("item",item)||!accept("pair",order))continue;
  const pair=order.split("").map(x=>x==="N"?item:item==="A"?"B":"A").join("");
  const menus=[0,1,2].map(j=>pair.slice(0,j)+"Q"+pair.slice(j));
  const group=menus.map(m=>["gb","bg"].map(a=>byAddress.get(addressing(seed,temp,item,m,a))));
  raw.push(group);
  if(group.every(arms=>arms.every(r=>langs.every(c=>data.styles.every(i=>get(r,form,c,i)!=="-")))))good.push(group);
 }
 return {raw,good};
}
function orderChanges(blocks,c){
 const {form,style}=state;
 const change=(x,j)=>Number(get(x[j][1],form,c,style)==="N")-Number(get(x[j][0],form,c,style)==="N");
 const sameBlock=v=>blocks.filter(x=>change(x,0)===v&&change(x,2)===-v).length;
 return {n:blocks.length,gain_loss:sameBlock(1),loss_gain:sameBlock(-1)};
}
function questionView(){
 const {raw,good}=questionData();
 const {form,style}=state;
 const names=[t("先頭","First"),t("中央","Middle"),t("末尾","Last")];
 const cards=langs.map(c=>{
  const rows=names.map((_,j)=>flow(good,x=>get(x[j][0],form,c,style),x=>get(x[j][1],form,c,style)));
  const joint=orderChanges(good,c);
  const plot=rows.map((r,j)=>{
   const a=100*r.before/(r.n||1),b=100*r.after/(r.n||1);
   return `<div class="plot"><span>${names[j]}</span><div class="rail" aria-hidden="true">${r.n?'<i style="left:'+Math.min(a,b)+'%;width:'+Math.abs(b-a)+'%"></i><b style="left:'+a+'%"></b><b style="left:'+b+'%"></b>':""}</div><span>${pts(r.delta)}</span></div>`;
  }).join("");
  return `<article class="card"><h3>${ln(state.host)} ＋ ${ln(c)}</h3>
  <p class="example" lang="${c}">${esc(phrase(form,c,style))}</p>
  <div class="plots">${plot}</div>
  ${table([t("問い","Question"),"G → B","B → G","Q→N","N→Q"],rows.map((r,j)=>[names[j],over(r.before,r.n),over(r.after,r.n),r.QN,r.NQ]),"small-table")}
  <div class="split"><small>${t("先頭の差 − 末尾の差","First gap minus last gap")}</small><div class="callout">${pts(good.length?rows[0].delta-rows[2].delta:null)}</div></div>
  <p class="note split">${t("事後集計　同じ組で先頭は N に変わり、末尾は N から離れた","Post hoc · The same block gained N with Q first and lost N with Q last")}
   <b>${over(joint.gain_loss,joint.n)}</b>　·　${t("逆方向","Reverse")} <b>${over(joint.loss_gain,joint.n)}</b></p></article>`;
 }).join("");
 return `${filters()}${extra(true)}${chips("style",t("書式","Format"),labels(data.styles,styleName))}
 <section class="section"><div class="kicker">${t("問い返しの位置　／　Field の順","Question position　/　Field order")}</div>
 <h2>${t("問いを移すと、差は反転する？","Does moving the question reverse the gap?")}</h2>
 <p>${t("提案どうしの順を保って問い返しを移動。差は、既出の品を選ぶ割合が Ground → Body から Body → Ground へ何ポイント変わったか。","Keep the suggestions in order and move the question. Each gap is the change in named choices from Ground → Body to Body → Ground.")}</p>
 <div class="legend"><span class="q">● Ground → Body</span><span class="n">■ Body → Ground</span><span class="note">0–100%　·　${over(good.length,raw.length)} ${t("組","matched")}</span></div>
 <div class="grid">${cards}</div>
 <p class="note split">${t("1組は問いの3位置、Field の両順、願いの2言語、4書式の計48回答。提案の番号も動きます。Q→N と N→Q は各方向の組数です。","Each setting matches all 48 replies across three positions, two Field orders, both wish languages and four formats. Moving Q also moves suggestions. Q→N and N→Q count the two directions.")}</p>
 ${legend()}</section>`;
}

function earlierView(){
 const old=data.prior;
 const samples=[old];
 for(const panel of panels){
  const scope=panel==="main"?data.forms:["original"];
  const sequences=scope.flatMap(f=>langs.flatMap(c=>data.styles.map(i=>data.answers[key(f,c,i,panel,"en")])));
  const valid=slots.filter(r=>sequences.every(seq=>seq[r.index]!=="-"));
  const pair=slots.filter(r=>r.item==="A").map(r=>[r,byAddress.get(addressing(r.seed,r.temp,"B",r.layout,r.arm))])
   .filter(v=>v.every(r=>sequences.slice(0,8).every(seq=>seq[r.index]!=="-")));
  const hits=(c,r)=>data.answers[key("original",c,"inline",panel,"en")][r.index]==="N";
  const named=c=>valid.filter(r=>hits(c,r)).length;
  const both=c=>pair.filter(v=>v.every(r=>hits(c,r))).length;
  const gap=contrast=>data.sensitivity.find(s=>s.panel===panel&&s.contrast===contrast).estimate;
  samples.push({n:valid.length,en:named("en"),ja:named("ja"),paired:pair.length,follow_en:both("en"),
                follow_ja:both("ja"),first:gap("en_q_first"),last:gap("en_q_last")});
 }
 const rows=[
  [t("英語の願い","EN wish"),...samples.map(v=>over(v.en,v.n))],
  [t("日本語の願い","JA wish"),...samples.map(v=>over(v.ja,v.n))],
  [t("日 − 英","JA − EN"),...samples.map(v=>pts(v.n?100*(v.ja-v.en)/v.n:null))],
  [t("両方追随・英","Follow both · EN"),...samples.map(v=>over(v.follow_en,v.paired))],
  [t("両方追随・日","Follow both · JA"),...samples.map(v=>over(v.follow_ja,v.paired))],
  [t("問いが先頭","Q first"),...samples.map(v=>pts(v.first))],
  [t("問いが末尾","Q last"),...samples.map(v=>pts(v.last))]
 ];
 return `<section class="section"><h2>${t("前回の観察は戻った？","Did the earlier pattern return?")}</h2>
 <p>${t("英語の本文と原文の平文に限定。前回と今回の品は鍵と封筒、別の品は銀貨とノートです。","English host and plain original wording. Earlier and repeat use the key and envelope. New items are the coin and notebook.")}</p>
 <div class="card split">${table([t("比較","Measure"),t("前回","Earlier"),t("今回","Repeat"),t("別の品","New items")],rows,"small-table")}
 <small>${t("上3行は N の選択、続く2行は同じ三択で両方の品に追随した組、末尾2行は英語の願いでの B → G と G → B の差。前回と今回は別の seed。分母は各実験で必要な回答をそろえています。","The first three rows compare N, then both noun mentions at the same menu, then B → G minus G → B for English wishes. The two studies use disjoint seeds and their respective matched denominators.")}</small></div></section>`;
}
function checksView(){
 const labels={
  plain_repeat:t("平文での再現","Plain repeat"),
  consistent:t("3表現 × 4書式","Three wordings × four formats"),
  combined_gap:t("平文の日 − 独立引用の英","Plain JA minus marked EN"),
  reversal:t("Field 順の反転","Field-order reversal")
 };
 const notes={
  plain_repeat:t("原文を英語から日本語に替え、10ポイント以上増加。両方の品と温度で個別に正。","Switch the original English wish to Japanese. Require at least +10 points and gains for both objects and temperatures separately."),
  consistent:t("言語による差が全12通りで正、書式ごとの平均がすべて10ポイント以上。表示は最小の平均。","Require all 12 language differences above zero and all four format means at least +10 points. The smallest mean is shown."),
  combined_gap:t("3表現の平均。差が10ポイント以上残ったか、逆転したか、10ポイント未満かを区別。","Average equally across three wordings. Report a gap of at least ten points in either direction, or a gap inside that band."),
  reversal:t("原文を英語のまま、Field 順の差が問いの先頭で正、末尾で負、差の開きが10ポイント以上。","With the original English wish, require a positive gap for Q first and a negative one for Q last, at least ten points apart.")
 };
 const states={
  met:t("基準を通過","Met"),missed:t("届かず","Missed"),insufficient:t("対応不足","Insufficient"),
  remaining:t("差が残る","Gap remains"),opposite:t("逆方向","Opposite"),within_10:t("10 pt 未満","Inside 10 pp")
 };
 const cards=[...data.criteria].sort((a,b)=>a.panel===b.panel?Object.keys(labels).indexOf(a.test)-Object.keys(labels).indexOf(b.test):a.panel==="main"?-1:1)
 .map(r=>{
  const id=r.test==="reversal"?"en_first_minus_last":r.test;
  const s=data.sensitivity.find(x=>x.panel===r.panel&&x.contrast===id);
  return `<article class="card"><div class="spread"><small>${panelName(r.panel)}</small><span class="badge ${r.decision}">${states[r.decision]}</span></div>
  <h3>${labels[r.test]}</h3><div class="callout">${pts(r.estimate)}</div>
  <p>${notes[r.test]}</p><p class="note">${over(r.n,r.planned)}　·　${t("必要数","Minimum")} ${fmt(r.required)}</p>
  ${s?'<p class="note">'+t("seed 再標本化の中央95%","Middle 95% of seed draws")+'　'+range(s.resample_low,s.resample_high)+'</p>':""}</article>`;
 }).join("");
 const n=Object.values(data.counts).reduce((a,b)=>a+b,0);
 return `<section><div class="kicker">${t("英語の本文　／　全設定","English host　/　All settings")}</div>
 <h2>${t("実行前に決めた判定","Decisions set before collection")}</h2>
 <p>${t("前のタブの絞り込みは適用しません。各比較は95%以上の対応が必要です。","Filters on other tabs do not apply. Each comparison requires at least 95% matched support.")}</p>
 <div class="statuses">${cards}</div>
 <p class="note split">${t("seed ラベル12個を単位に4,000回引き直した範囲です。別の作品やモデルに対する保証はありません。未指定の比較は探索として扱います。","Resampling uses 4,000 draws of 12 seed labels. These ranges cannot address new stories or models. Unplanned comparisons are exploratory.")}</p>
 </section>${earlierView()}<div class="section grid">
 <article class="card"><h3>${t("収集記録","Collection")}</h3>
 ${table([t("状態","Status"),"n"],Object.entries(data.counts).map(([k,v])=>[esc(k),fmt(v)]))}
 <small>${fmt(n)} ${t("件、再試行なし。推定費用","attempts, no retries. Estimate")} $${data.usd.toFixed(5)}　·　${t("未計測分の上限","Unmetered cap")} $${data.reserve.toFixed(6)}</small></article>
 <article class="card wash"><h3>${t("この観測でわかる範囲","What was measured")}</h3>
 <p>${t("一つのモデルが三択の最初の返答を選びました。引用で誰の発話かという読み方も、翻訳で語の重なりも変わります。自由作文、注意の強さ、他の物語への広がりは測っていません。","One model chose the first reply from a fixed menu. A quote can change speaker attribution. Translation can alter verbal overlap. The study does not measure free writing, attention or generalization to other stories.")}</p></article></div>`;
}
const allowed={
 ui:langs,tab:["wish","words","order","checks"],panel:panels,host:langs,form:data.forms,style:data.styles,cue:langs,
 arm:["all",...data.arms],item:["all",...objs],layout:["all",...data.menus],temp:["all",...data.temps.map(String)],
 seed:["all",...data.seeds.map(String)],pair:["all","NU","UN"],mode:["switch","quote","line","combined"]
};
function normalize(){
 if(state.panel==="fresh"){state.host="en";state.form="original";}
}
let urlTimer=0,lastUrlWrite=-Infinity;
function readUrl(hash=location.hash){
 clearTimeout(urlTimer);
 const [page,query]=hash.slice(1).split("?");
 const [ui,tab]=page.split("/");
 Object.assign(state,def);
 for(const [k,v] of [...new URLSearchParams(query),["ui",ui],["tab",tab]]){
  if(Object.hasOwn(allowed,k)&&allowed[k].includes(v))state[k]=v;
 }
 normalize();draw();
}
function route(){
 const query=new URLSearchParams();
 for(const [k,v] of Object.entries(state))if(!["ui","tab"].includes(k)&&v!==def[k])query.set(k,v);
 return "#"+state.ui+"/"+state.tab+(query.toString()?"?"+query:"");
}
function writeUrl(){
 clearTimeout(urlTimer);
 if(route()===location.hash)return;
 const delay=400-(performance.now()-lastUrlWrite);
 if(delay>0){urlTimer=setTimeout(writeUrl,Math.ceil(delay));return;}
 history.replaceState(null,"",route());
 lastUrlWrite=performance.now();
}
function draw(){
 const n=Object.values(data.counts).reduce((a,b)=>a+b,0);
 document.documentElement.lang=state.ui;
 $("locale").innerHTML=tags("ui",{en:"English",ja:"日本語"});
 document.title=t("願いの一文を、改行したら。","Does the wish need its own line?")+" · SR Fields";
 $("intro").innerHTML=`<div class="kicker">${esc(data.model)}　/　${over(data.counts.completed||0,n)} ${t("有効","valid")}</div>
 <h1>${t("願いの一文を、改行したら。","Does the wish need its own line?")}</h1>
 <p>${t("物語の結末に使いたい品がある。言い方、引用符、改行、言語を入れ替えて、最初の返答を追う。","A writer wants an object in the ending. Vary the wording, quotation marks, line break and language. Follow the first reply.")}</p>`;
 $("tabs").innerHTML=Object.entries({wish:t("一文の交換","Wish"),words:t("言い換え","Wording"),order:t("問いの位置","Position"),checks:t("判定","Checks")})
 .map(([k,v])=>'<button data-key="tab" data-value="'+k+'" aria-pressed="'+(k===state.tab)+'">'+v+'</button>').join("");
 $("root").innerHTML=({wish:wishView,words:wordingView,order:questionView,checks:checksView})[state.tab]();
 $("foot").innerHTML=`<small>${t("番号による三択。すべてオフラインの再集計です。","One digit from three supplied replies. Everything here runs offline.")}</small>
 <div class="tags"><a href="../../${state.ui==="ja"?"report.ja.md":"README.md"}">${t("研究ノート","Research note")}</a>
 <a href="../../plan.md">${t("事前計画","Plan")}</a><a href="../../methods.md">${t("方法","Methods")}</a>
 <a href="rates.csv">${t("比較表","Matched rates")} CSV</a><a href="sensitivity.csv">${t("感度分析","Sensitivity")} CSV</a>
 <a href="positions.csv">${t("問いの位置","Positions")} CSV</a></div>`;
}
function change(values,selector){
 const opened=[...document.querySelectorAll("details[open]")].map(d=>d.id);
 Object.assign(state,values);
 normalize();writeUrl();draw();
 if(!values.tab&&!values.reset)for(const id of opened)if($(id))$(id).open=true;
 const focus=document.querySelector(selector);
 if(focus)focus.focus({preventScroll:true});
}
document.addEventListener("click",event=>{
 const button=event.target.closest("button");if(!button)return;
 const {key:k,value:v,tile,reset}=button.dataset;
 if(tile){
  const [cue,style]=tile.split("/");
  change({cue,style},'[data-tile="'+tile+'"]');
 }else if(reset){
  change({item:"all",layout:"all",arm:"all",temp:"all",seed:"all",pair:"all"},'[data-reset]');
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
