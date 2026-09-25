const API_BASE="/api";
const $=id=>document.getElementById(id);
const input=$("inputText"), output=$("outputText"), status=$("status");
let lastResult=null;

function wordCount(s){return s.trim()?s.trim().split(/\s+/).length:0}
function setInputStats(){
  const n=wordCount(input.value);
  $("inputCount").textContent=`${n} ${n===1?"Word":"Words"}`;
  $("charCount").textContent=`${input.value.length.toLocaleString()} / 5,000 characters`;
}
function setOutput(text,empty=false){
  output.textContent=text;
  output.className=empty?"output empty":"output";
  const n=wordCount(text);
  $("outputCount").textContent=`${n} ${n===1?"Word":"Words"}`;
}
function setStatus(msg,error=false){
  status.textContent=msg;
  status.style.color=error?"#c64a4a":"";
}
function escapeHtml(s){
  return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]));
}

input.addEventListener("input",setInputStats);

$("clearBtn").onclick=()=>{
  input.value=""; lastResult=null; setInputStats();
  setOutput("Your paraphrased text will appear here.",true);
  $("comparePanel").hidden=true; $("changePanel").hidden=true; setStatus(""); input.focus();
};

$("pasteBtn").onclick=async()=>{
  try{
    const text=await navigator.clipboard.readText();
    if(text){input.value=text;setInputStats();input.focus();setStatus("Pasted from your clipboard.");}
  }catch{setStatus("Clipboard access is blocked. Use Ctrl/Cmd + V instead.",true);}
};

$("copyBtn").onclick=async()=>{
  if(output.classList.contains("empty"))return;
  try{await navigator.clipboard.writeText(output.textContent);setStatus("Copied to clipboard.");}
  catch{setStatus("Copy was blocked by the browser.",true);}
};

$("downloadBtn").onclick=()=>{
  if(output.classList.contains("empty"))return;
  const blob=new Blob([output.textContent],{type:"text/plain"});
  const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="paraphrased-text.txt";a.click();
  URL.revokeObjectURL(a.href);
};

$("compareBtn").onclick=()=>{
  if(!lastResult)return;
  $("comparePanel").hidden=false;
  $("compareOriginal").textContent=lastResult.original||input.value;
  $("compareParaphrase").textContent=lastResult.paraphrase||"";
  $("comparePanel").scrollIntoView({behavior:"smooth",block:"center"});
};
$("closeCompare").onclick=()=>{$("comparePanel").hidden=true};

function renderChanges(changes){
  const panel=$("changePanel"), list=$("changesList");
  if(!Array.isArray(changes)||!changes.length){panel.hidden=true;return;}
  panel.hidden=false;
  $("changeCount").textContent=`${changes.length} change${changes.length===1?"":"s"}`;
  list.innerHTML=changes.slice(0,40).map(c=>{
    const from=typeof c.from==="string"?c.from:"";
    const to=typeof c.to==="string"?c.to:"";
    return `<div class="change-row"><span class="from">${escapeHtml(from)}</span><span class="arrow">→</span><span class="to">${escapeHtml(to)}</span></div>`;
  }).join("");
}

async function paraphrase(){
  const text=input.value.trim();
  if(!text){setStatus("Paste or type some text first.",true);input.focus();return;}
  const btn=$("paraphraseBtn");
  btn.disabled=true;$("paraphraseLabel").textContent="Working…";setStatus("Paraphrasing…");
  try{
    const res=await fetch(`${API_BASE}/paraphrase`,{
      method:"POST",headers:{"content-type":"application/json"},
      body:JSON.stringify({
        text,
        style:$("style").value,
        strength:$("strength").value,
        preserve_citations:$("preserveCitations").checked,
        preserve_quotes:$("preserveQuotes").checked
      })
    });
    let data={}; try{data=await res.json()}catch{}
    if(!res.ok)throw new Error(data.detail||"Paraphrasing failed.");
    if(!data.paraphrase)throw new Error("The NLP engine returned no paraphrase.");
    lastResult=data;
    setOutput(data.paraphrase);
    renderChanges(data.changes||[]);
    $("comparePanel").hidden=false;
    $("compareOriginal").textContent=data.original||text;
    $("compareParaphrase").textContent=data.paraphrase;
    setStatus(`Done · ${data.sentence_count||1} sentence${(data.sentence_count||1)===1?"":"s"} processed.`);
    $("outputPanel").scrollIntoView({behavior:"smooth",block:"center"});
  }catch(err){setStatus(err.message||"Something went wrong.",true);}
  finally{btn.disabled=false;$("paraphraseLabel").textContent="Paraphrase";}
}
$("paraphraseBtn").onclick=paraphrase;
input.addEventListener("keydown",e=>{if((e.metaKey||e.ctrlKey)&&e.key==="Enter")paraphrase();});

document.querySelectorAll(".tab").forEach(tab=>tab.onclick=()=>{
  document.querySelectorAll(".tab").forEach(t=>t.classList.remove("active"));
  tab.classList.add("active");
  $("paraphraseTab").hidden=tab.dataset.tab!=="paraphrase";
  $("wordfinderTab").hidden=tab.dataset.tab!=="wordfinder";
});

$("findWordsBtn").onclick=async()=>{
  const word=$("finderWord").value.trim(), context=$("finderContext").value.trim();
  if(!word){setStatus("Enter a word first.",true);$("finderWord").focus();return;}
  const btn=$("findWordsBtn");btn.disabled=true;btn.textContent="Finding…";
  try{
    const res=await fetch(`${API_BASE}/word-finder`,{
      method:"POST",headers:{"content-type":"application/json"},
      body:JSON.stringify({word,style:$("finderStyle").value,context})
    });
    let data={};try{data=await res.json()}catch{}
    if(!res.ok)throw new Error(data.detail||"Word Finder failed.");
    renderFinder(data);
    $("finderResults").hidden=false;
  }catch(err){
    $("finderResults").hidden=false;
    $("finderList").innerHTML=`<div class="finder-card"><strong>${escapeHtml(err.message||"Something went wrong.")}</strong></div>`;
  }finally{btn.disabled=false;btn.innerHTML="Find alternatives <b>→</b>";}
};

function renderFinder(data){
  const candidates=Array.isArray(data.candidates)?data.candidates:[];
  $("finderMeta").textContent=`${candidates.length} suggestions`;
  $("finderList").innerHTML=candidates.length?candidates.map(item=>`
    <div class="finder-card">
      <div><strong>${escapeHtml(item.word||"")}</strong><br><small>${escapeHtml(item.source||"")} · ${escapeHtml(item.pos||"")}</small></div>
      <button type="button" data-word="${escapeHtml(item.word||"")}">Use</button>
    </div>`).join(""):`<div class="finder-card"><strong>No alternatives were returned.</strong></div>`;
  $("finderList").querySelectorAll("button").forEach(btn=>btn.onclick=()=>{
    const w=btn.dataset.word;
    const escaped=w.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");
    if(input.value){
      input.value=input.value.replace(new RegExp(`\\b${escaped}\\b`,"i"),w);
      setInputStats();$("paraphraserTab").hidden=false;$("wordfinderTab").hidden=true;
      document.querySelector('[data-tab="paraphrase"]').click();
    }else{
      navigator.clipboard?.writeText(w);setStatus(`Copied “${w}”.`);
    }
  });
}

const menuBtn=$("menuBtn"), menuDrawer=$("menuDrawer"), menuBackdrop=$("menuBackdrop"), menuClose=$("menuClose");
function toggleMenu(open){
  menuDrawer.classList.toggle("open",open);
  menuDrawer.setAttribute("aria-hidden",String(!open));
  menuBtn.setAttribute("aria-expanded",String(open));
  menuBackdrop.hidden=!open;
  document.body.classList.toggle("menu-open",open);
}
menuBtn.onclick=()=>toggleMenu(true);
menuClose.onclick=()=>toggleMenu(false);
menuBackdrop.onclick=()=>toggleMenu(false);
document.addEventListener("keydown",e=>{if(e.key==="Escape")toggleMenu(false);});
menuDrawer.querySelectorAll("a").forEach(a=>a.addEventListener("click",()=>toggleMenu(false)));

$("clearFinderBtn").onclick=()=>{
  $("finderWord").value="";
  $("finderContext").value="";
  $("finderResults").hidden=true;
  $("finderList").innerHTML="";
  $("finderMeta").textContent="";
  $("finderWord").focus();
};
$("finderWord").addEventListener("keydown",e=>{if(e.key==="Enter")$("findWordsBtn").click();});
$("finderContext").addEventListener("keydown",e=>{if((e.metaKey||e.ctrlKey)&&e.key==="Enter")$("findWordsBtn").click();});
setInputStats();
