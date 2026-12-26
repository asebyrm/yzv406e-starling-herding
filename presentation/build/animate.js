// Adds what pptxgenjs cannot write: a fade between slides, items that fade in
// on a click, and videos that start by themselves. Reads the build step from
// the shape names given in build_slides.js ("click2|text7", "base|video3").
const fs = require("fs"), JSZip = require("jszip");

const target = id => `<p:tgtEl><p:spTgt spid="${id}"/></p:tgtEl>`;
const start = d => `<p:stCondLst><p:cond delay="${d}"/></p:stCondLst>`;

function timing(clicks, videos) {
  let n = 2;
  const id = () => ++n;
  const fade = (sid, text, first) =>
    `<p:par><p:cTn id="${id()}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold"${text ? ' grpId="0"' : ""} nodeType="${first ? "clickEffect" : "withEffect"}">${start(0)}<p:childTnLst>` +
    `<p:set><p:cBhvr><p:cTn id="${id()}" dur="1" fill="hold">${start(0)}</p:cTn>${target(sid)}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>` +
    `<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="${id()}" dur="500"/>${target(sid)}</p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>`;
  const group = (cond, inner) =>
    `<p:par><p:cTn id="${id()}" fill="hold"><p:stCondLst>${cond}</p:stCondLst><p:childTnLst><p:par><p:cTn id="${id()}" fill="hold">${start(0)}<p:childTnLst>${inner()}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>`;
  const wait = '<p:cond delay="indefinite"/>';
  let seq = videos.map(v => group(wait + '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>', () =>
    `<p:par><p:cTn id="${id()}" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="afterEffect">${start(0)}<p:childTnLst>` +
    `<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="${id()}" dur="1" fill="hold"/>${target(v)}</p:cBhvr></p:cmd></p:childTnLst></p:cTn></p:par>`)).join("");
  seq += clicks.map(shapes => group(wait, () => shapes.map((s, i) => fade(s.id, s.text, i === 0)).join(""))).join("");
  const edge = (tag, evt) => `<p:${tag}><p:cond evt="${evt}" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:${tag}>`;
  const media = videos.map(v => `<p:video><p:cMediaNode vol="80000"><p:cTn id="${id()}" fill="hold" display="0">${start("indefinite")}</p:cTn>${target(v)}</p:cMediaNode></p:video>`).join("");
  const bld = clicks.flat().filter(s => s.text).map(s => `<p:bldP spid="${s.id}" grpId="0"${s.filled ? ' animBg="1"' : ""}/>`).join("");
  return `<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>` +
    `<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>${seq}</p:childTnLst></p:cTn>${edge("prevCondLst", "onPrev")}${edge("nextCondLst", "onNext")}</p:seq>${media}` +
    `</p:childTnLst></p:cTn></p:par></p:tnLst>${bld ? `<p:bldLst>${bld}</p:bldLst>` : ""}</p:timing>`;
}

module.exports = async function animate(file) {
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  const counts = [];
  const slides = Object.keys(zip.files).filter(f => /^ppt\/slides\/slide\d+\.xml$/.test(f))
    .sort((a, b) => a.match(/\d+/)[0] - b.match(/\d+/)[0]);
  for (const f of slides) {
    let xml = await zip.file(f).async("string"), next = 1;
    xml = xml.replace(/<p:cNvPr id="\d+"/g, () => `<p:cNvPr id="${next++}"`);   // unique ids, also for videos
    const clicks = [], videos = [];
    for (const m of xml.matchAll(/<p:(sp|pic|graphicFrame)>[\s\S]*?<\/p:\1>/g)) {
      const [, id, name] = m[0].match(/<p:cNvPr id="(\d+)" name="([^"]*)"/);
      if (/\|video/.test(name)) videos.push(id);
      const c = name.match(/^click(\d+)\|/);
      if (c) (clicks[c[1] - 1] ||= []).push({ id, text: m[1] === "sp", filled: /\|(card|dot)/.test(name) });
    }
    const add = `<p:transition spd="med"><p:fade/></p:transition>` + (clicks.length || videos.length ? timing(clicks, videos) : "");
    zip.file(f, xml.replace("</p:sld>", add + "</p:sld>"));
    counts.push(clicks.length);
  }
  const out = new JSZip();                       // copy the files only: folder entries upset some readers
  for (const f of Object.values(zip.files)) if (!f.dir) out.file(f.name, await f.async("nodebuffer"), { createFolders: false });
  fs.writeFileSync(file, await out.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  return counts;
};
