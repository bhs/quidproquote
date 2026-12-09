"""The blind sample a person labels, and the page they label it on.

Nothing in the sheet or the page says which method proposed a pair, what any score is, what the
AI judge read, or how anyone else labelled it. The ids are hashes (people.opaque_id) and the order
is a fixed shuffle. The key to which method proposed what is written to a separate file the
labeler is told not to open until they have exported their labels.
"""

import hashlib
import json
import os

import people
import report as rp

PER_METHOD = int(os.environ.get("SAMPLE_PER_METHOD", "20"))
CONTROLS = int(os.environ.get("SAMPLE_CONTROLS", "20"))


def _order_key(pid, salt):
    return hashlib.md5((salt + "|" + pid).encode("utf-8")).hexdigest()


def build_sample(items, per_method=PER_METHOD, controls=CONTROLS, must_include=()):
    """Items to label: up to `per_method` of each method's proposals, plus `controls` random pairs.

    Only real captions (items with a quote) that are not caption-error twins. Each method's
    proposals are drawn by a fixed hash, all of them when there are fewer. A pair several methods
    proposed is in the sample once. The random pairs are drawn from those no method proposed:
    almost all unrelated, they show whether a person calls an unrelated pair a match.
    """
    usable = [it for it in items if it.get("qi") is not None and it["kind"] not in ("perturbed", "probe")]
    chosen = {}
    for m in rp.METHOD_ORDER:
        pool = sorted((it for it in usable if it["prop"][m]), key=lambda it: _order_key(it["id"], "draw-" + m))
        for it in pool[:per_method]:
            chosen[it["id"]] = it
    wanted = set(must_include)
    for it in usable:
        if it["id"] in wanted:
            chosen[it["id"]] = it
    ctl = sorted((it for it in usable if it["kind"] == "random" and not any(
        v for v in it["prop"].values()) and it["id"] not in chosen), key=lambda it: _order_key(it["id"], "control"))
    for it in ctl[:controls]:
        chosen[it["id"]] = it
    return sorted(chosen.values(), key=lambda it: _order_key(it["id"], "shuffle"))


def sheet_entry(it, quotes, priorities):
    q, pr = quotes[it["qi"]], priorities[it["pi"]]
    return {"id": people.opaque_id(it["id"]),
            "quote": {"meeting": "%s, %s" % (q["meeting_body"], q["meeting_date"]), "stamp": q["start"],
                      "url": q["url"], "text": q["text"]},
            "priority": {"donor": pr["donor"], "section": pr.get("section") or "", "url": pr["url"],
                         "retrieved": pr["retrieved"], "page_date": pr.get("page_date") or "", "text": pr["text"]}}


def build_sheet(sample, quotes, priorities):
    return {"instructions": INSTRUCTIONS, "pairs": [sheet_entry(it, quotes, priorities) for it in sample]}


def build_key(sample):
    """Which methods proposed each sampled pair; kept apart from the sheet."""
    return {people.opaque_id(it["id"]): {
        "pair": it["id"], "kind": it["kind"], "proposed_by": [m for m in rp.METHOD_ORDER if it["prop"][m]]}
        for it in sample}


INSTRUCTIONS = (
    "For each pair, read the exact caption and the donor's own words, then say: (1) does the passage speak to the "
    "same specific measure, program, proposal or stated position as the priority (real), only the same broad "
    "subject (loose), or something else (none)? (2) If real or loose, does the passage take the same side as the "
    "priority, the opposite side, neither (it describes or asks), or can you not tell? (3) Who seems to be "
    "speaking? The captions are in capitals, carry no speaker names and contain transcription errors. Do not look "
    "at any method's, judge's or other person's output before or while labelling."
)

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Label pairs: a quote and a donor's priority</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font-family:system-ui,sans-serif;max-width:60rem;margin:1rem auto;padding:0 1rem;line-height:1.45}
.box{border:1px solid #bbb;border-radius:6px;padding:.7rem 1rem;margin:.7rem 0}
.quote{font-family:Georgia,serif;background:#f7f7f2}.cap{font-size:.85rem;color:#444}
button{font-size:1rem;margin:.2rem .2rem .2rem 0;padding:.4rem .8rem;cursor:pointer}
button.on{background:#1f5f99;color:#fff}.row{margin:.5rem 0}.hint{color:#555;font-size:.9rem}
#bar{background:#eee;height:.5rem;border-radius:4px}#fill{background:#1f5f99;height:.5rem;border-radius:4px;width:0}
</style></head><body>
<h1>Label pairs: a quote and a donor's priority</h1>
<p id="instr"></p>
<div class="box" id="start">
 <p><label>Your name or initials: <input id="who" size="16"></label></p>
 <p><label><input type="checkbox" id="blind"> I have not looked at any method's, judge's or other person's output
 for these pairs, and I am a person, not a program.</label></p>
 <p><button id="go">Start</button> <span class="hint">Your answers are kept in this browser as you go. Each pair is timed
 from when it appears to when you press Save; the timer pauses when this tab is hidden or you press Pause.</span></p>
</div>
<div id="work" style="display:none">
 <div id="bar"><div id="fill"></div></div>
 <p><span id="pos"></span> <button id="prev">Back</button> <button id="pause">Pause</button> <span id="clock" class="hint"></span></p>
 <div class="box quote"><div class="cap" id="qcap"></div><div id="qtext"></div></div>
 <div class="box"><div class="cap" id="pcap"></div><div id="ptext"></div></div>
 <div class="row"><b>1. Overlap</b> <span class="hint">(keys 1 2 3)</span><br>
  <button data-f="label" data-v="real">1 real: same specific measure, program, proposal or position</button>
  <button data-f="label" data-v="loose">2 loose: same broad subject only</button>
  <button data-f="label" data-v="none">3 none: something else</button></div>
 <div class="row" id="stancerow"><b>2. Sides</b> <span class="hint">(keys a o n c)</span><br>
  <button data-f="stance" data-v="agrees">a same side</button>
  <button data-f="stance" data-v="opposes">o opposite side</button>
  <button data-f="stance" data-v="neither">n neither takes a side</button>
  <button data-f="stance" data-v="cant_tell">c cannot tell</button></div>
 <div class="row"><b>3. Who seems to be speaking?</b> <span class="hint">(optional)</span><br>
  <button data-f="speaker" data-v="official">an elected official</button>
  <button data-f="speaker" data-v="clerk">a clerk reading a title or agenda</button>
  <button data-f="speaker" data-v="public">a member of the public</button>
  <button data-f="speaker" data-v="staff">staff, an applicant or a presenter</button>
  <button data-f="speaker" data-v="cant_tell">cannot tell</button></div>
 <div class="row"><input id="note" size="70" placeholder="optional one-line note"></div>
 <div class="row"><button id="save"><b>Save and next</b> (Enter)</button>
  <button id="export">Export my labels (JSON)</button> <span id="msg" class="hint"></span></div>
</div>
<script>
var SHEET = __SHEET__;
var KEY = "label-sheet-" + SHEET.pairs.length + "-" + SHEET.pairs[0].id;
var S = JSON.parse(localStorage.getItem(KEY) || '{"who":"","labels":{},"stances":{},"speakers":{},"seconds":{},"notes":{},"i":0}');
var cur = {}, started = 0, spent = 0, paused = false, timer = null;
function $(id){return document.getElementById(id);}
$("instr").textContent = SHEET.instructions;
function persist(){localStorage.setItem(KEY, JSON.stringify(S));}
function tick(){ if(!paused && !document.hidden) spent += 0.25; $("clock").textContent = spent.toFixed(0)+" s" + (paused?" (paused)":""); }
function show(){
  var p = SHEET.pairs[S.i], id = p.id;
  $("pos").textContent = "Pair " + (S.i+1) + " of " + SHEET.pairs.length;
  $("fill").style.width = (100*S.i/SHEET.pairs.length) + "%";
  $("qcap").textContent = p.quote.meeting + ", caption stamp " + p.quote.stamp + " (raw live captions, speaker not shown)";
  $("qtext").textContent = "\\u201C" + p.quote.text + "\\u201D";
  $("pcap").textContent = p.priority.donor + (p.priority.section ? ", " + p.priority.section : "") +
     " (donor's own page, retrieved " + p.priority.retrieved + (p.priority.page_date ? ", page dated " + p.priority.page_date : "") + ")";
  $("ptext").textContent = "\\u201C" + p.priority.text + "\\u201D";
  cur = {label: S.labels[id]||"", stance: S.stances[id]||"", speaker: S.speakers[id]||""};
  $("note").value = S.notes[id]||"";
  spent = S.seconds[id]||0; paused = false; $("pause").textContent = "Pause"; $("msg").textContent = "";
  paint();
}
function paint(){
  [].forEach.call(document.querySelectorAll("button[data-f]"), function(b){
    b.className = (cur[b.dataset.f] === b.dataset.v) ? "on" : "";});
  $("stancerow").style.display = (cur.label === "real" || cur.label === "loose") ? "" : "none";
}
function choose(f, v){ cur[f] = v; if(f==="label" && v==="none"){cur.stance="";} paint(); }
[].forEach.call(document.querySelectorAll("button[data-f]"), function(b){
  b.onclick = function(){choose(b.dataset.f, b.dataset.v);};});
function save(){
  var p = SHEET.pairs[S.i], id = p.id;
  if(!cur.label){$("msg").textContent = "Choose an overlap level first."; return false;}
  if(cur.label !== "none" && !cur.stance){$("msg").textContent = "Choose which side the passage takes."; return false;}
  S.labels[id] = cur.label; S.seconds[id] = Math.round(spent*10)/10; S.notes[id] = $("note").value;
  if(cur.stance && cur.label !== "none") S.stances[id] = cur.stance; else delete S.stances[id];
  if(cur.speaker) S.speakers[id] = cur.speaker; else delete S.speakers[id];
  return true;
}
function go(d){
  if(d>0 && !save()) return;
  S.i = Math.max(0, Math.min(SHEET.pairs.length, S.i + d)); persist();
  if(S.i >= SHEET.pairs.length){ S.i = SHEET.pairs.length-1; persist(); $("msg").textContent = "All pairs done. Export your labels."; return; }
  show();
}
$("save").onclick = function(){go(1);}; $("prev").onclick = function(){go(-1);};
$("pause").onclick = function(){paused = !paused; $("pause").textContent = paused ? "Resume" : "Pause";};
$("export").onclick = function(){
  if(S.labels[SHEET.pairs[S.i].id] === undefined && cur.label){ save(); persist(); }
  var out = {labeler: S.who, blind_attested: true, tool: "labeller.html", exported: new Date().toISOString(),
    labels: S.labels, stances: S.stances, speakers: S.speakers, seconds: S.seconds, notes: S.notes};
  var a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type: "application/json"}));
  a.download = "labels-" + (S.who||"labeler").replace(/[^A-Za-z0-9_-]/g, "_") + ".json"; a.click();
};
$("go").onclick = function(){
  if(!$("who").value.trim()){alert("Enter your name or initials."); return;}
  if(!$("blind").checked){alert("Please confirm you have not seen any method's output."); return;}
  S.who = $("who").value.trim(); persist();
  $("start").style.display = "none"; $("work").style.display = ""; show();
  if(!timer) timer = setInterval(function(){tick();}, 250);
};
if(S.who){$("who").value = S.who;}
document.addEventListener("keydown", function(e){
  if($("work").style.display === "none" || e.target.id === "note") return;
  var k = e.key.toLowerCase();
  if(k==="1")choose("label","real"); else if(k==="2")choose("label","loose"); else if(k==="3")choose("label","none");
  else if(k==="a")choose("stance","agrees"); else if(k==="o")choose("stance","opposes");
  else if(k==="n")choose("stance","neither"); else if(k==="c")choose("stance","cant_tell");
  else if(e.key==="Enter")go(1);
});
</script></body></html>
"""


def build_html(sheet):
    """One self-contained page: the sheet is embedded, so it needs no server and no network."""
    payload = json.dumps(sheet, ensure_ascii=False).replace("</", "<\\/")
    return PAGE.replace("__SHEET__", payload)
