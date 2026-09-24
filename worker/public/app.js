const API_BASE="/api";
const $=(id)=>document.getElementById(id);
const input=$("inputText"), output=$("outputText"), status=$("status");

let history=[], historyIndex=-1, lastResult=null;

function wordCount(s){return s.trim()?s.trim().split(/\s+/).length:0}
function updateInputStats(){
  const count=wordCount(input.value);
  $("inputCount").textContent=`${count} ${count===1?"word":"words"}`;
  $("charCount").textContent=`${input.value.length.toLocaleString()} / 5,000`;
}
function setOutput(text, empty=false){
  output.textContent=text;
  output.className=empty?"output empty":"output";
  const count=wordCount(text);
  $("outputCount").textContent=`${count} ${count===1?"word":"words"}`;
}
function setStatus(msg){status.textContent=msg}
function saveHistory(value){
  if(historyIndex<history.length-1) history=history.slice(0,historyIndex+1);
  if(history[history.length-1]!==value) history.push(value);
  historyIndex=history.length-1;
  updateHistoryButtons();
}
function updateHistoryButtons(){$("undoBtn").disabled=historyIndex<=0;$("redoBtn").disabled=historyIndex<0||historyIndex>=history.length-1}
function showHistory(){
  if(historyIndex>=0) setOutput(history[historyIndex]);
  updateHistoryButtons();
}
function escapeHtml(s){return s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",""":"&quot;","'":"&#39;"}[c]))}

input.addEventListener("input",updateInputStats);
$("clearBtn").onclick=()=>{input.value="";setOutput("Your rewritten text will appear here.",true);$("comparePanel").hidden=true;$("changeSummary").hidden=true;lastResult=null;history=[];historyIndex=-1;updateHistoryButtons();setStatus("");updateInputStats();input.focus()};
$("pasteBtn").onclick=async()=>{try{input.value=await navigator.clipboard.readText();updateInputStats();input.focus()}catch{setStatus("Clipboard access is blocked. Paste with Ctrl/Cmd + V.")}};
$("copyBtn").onclick=async()=>{if(output.classList.contains("empty"))return;try{await navigator.clipboard.writeText(output.textContent);setStatus("Copied to clipboard.");setTimeout(()=>setStatus(""),1600)}catch{setStatus("Select the text and copy it manually.")}};
$("downloadBtn").onclick=()=>{if(output.classList.contains("empty"))return;const blob=new Blob([output.textContent],{type:"text/plain"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="paraphrased-text.txt";a.click();URL.revokeObjectURL(a.href)};
$("undoBtn").onclick=()=>{if(historyIndex>0){historyIndex--;showHistory()}};
$("redoBtn").onclick=()=>{if(historyIndex<history.length-1){historyIndex++;showHistory()}};

async function paraphrase(){
  const text=input.value.trim();
  if(!text){setStatus("Paste some text first.");input.focus();return}
  $("paraphraseBtn").disabled=true;$("paraphraseLabel").textContent="Working…";setStatus("Paraphrasing…");
  try{
    const res=await fetch(`${API_BASE}/paraphrase`,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({
      text,style:$("style").value,strength:$("strength").value,
      preserve_citations:$("preserveCitations").checked,
      preserve_quotes:$("preserveQuotes").checked
    })});
    const data=await res.json();
    if(!res.ok) throw new Error(data.detail||"Paraphrasing failed.");
    lastResult=data;setOutput(data.paraphrase);saveHistory(data.paraphrase);renderChanges(data.changes||[]);
    $("comparePanel").hidden=false;$("compareOriginal").textContent=data.original;$("compareParaphrase").textContent=data.paraphrase;
    setStatus(`Done · ${data.sentence_count||1} sentence${(data.sentence_count||1)===1?"":"s"} processed.`);
  }catch(err){setStatus(err.message||"Something went wrong.")}
  finally{$("paraphraseBtn").disabled=false;$("paraphraseLabel").textContent="Paraphrase"}
}
function renderChanges(changes){
  const box=$("changeSummary"),list=$("changesList");
  if(!changes.length){box.hidden=true;return}
  box.hidden=false;$("changeCount").textContent=`· ${changes.length} change${changes.length===1?"":"s"}`;
  list.innerHTML=changes.slice(0,30).map(c=>{
    const from=typeof c.from==="string"?c.from:"";const to=typeof c.to==="string"?c.to:"";
    return `<div class="change-row"><span class="from">${escapeHtml(from)}</span><span class="arrow-small">→</span><span class="to">${escapeHtml(to)}</span></div>`
  }).join("");
}
$("closeCompare").onclick=()=>{$("comparePanel").hidden=true};
$("paraphraseBtn").onclick=paraphrase;
input.addEventListener("keydown",e=>{if((e.metaKey||e.ctrlKey)&&e.key==="Enter")paraphrase()});

document.querySelectorAll(".tab").forEach(tab=>tab.onclick=()=>{
  document.querySelectorAll(".tab").forEach(t=>t.classList.remove("active"));tab.classList.add("active");
  $("paraphraseTab").hidden=tab.dataset.tab!=="paraphrase";$("wordfinderTab").hidden=tab.dataset.tab!=="wordfinder";
});

$("findWordsBtn").onclick=async()=>{
  const word=$("finderWord").value.trim(), context=$("finderContext").value.trim();
  if(!word){$("finderWord").focus();return}
  $("findWordsBtn").disabled=true;$("findWordsBtn").textContent="Finding…";
  try{
    const res=await fetch(`${API_BASE}/word-finder`,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({
      word,style:$("finderStyle").value,context
    })});
    const data=await res.json();if(!res.ok)throw new Error(data.detail||"Word Finder failed.");
    renderFinder(data);$("finderResults").hidden=false;
  }catch(err){$("finderResults").hidden=false;$("finderList").innerHTML=`<div class="finder-card"><strong>${escapeHtml(err.message||"Something went wrong.")}</strong></div>`}
  finally{$("findWordsBtn").disabled=false;$("findWordsBtn").textContent="Find alternatives →"}
};
function renderFinder(data){
  $("finderMeta").textContent=`${data.candidates.length} suggestions`;
  $("finderList").innerHTML=data.candidates.map(item=>`
    <div class="finder-card">
      <div><strong>${escapeHtml(item.word)}</strong><br><small>${escapeHtml(item.source)} · ${escapeHtml(item.pos||"")}</small></div>
      <button type="button" data-word="${escapeHtml(item.word)}">Use</button>
    </div>`).join("");
  $("finderList").querySelectorAll("button").forEach(btn=>btn.onclick=()=>{
    const w=btn.dataset.word;
    if(input.value){input.value=input.value.replace(new RegExp(`\\b${w}\\b`,"i"),w)}
    else{navigator.clipboard?.writeText(w);setStatus(`Copied “${w}”.`)}
  });
}

updateInputStats();
