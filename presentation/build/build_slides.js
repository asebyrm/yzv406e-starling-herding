// Builds presentation/slides.pptx and presentation/script.md.
//   python presentation/build/draw_slides.py          (all pictures and videos)
//   (cd presentation/build && npm install pptxgenjs jszip && node build_slides.js)
// The look (one evening from golden hour to dusk, see look.py): the sky is one
// step darker on every slide, the title stands on the land of the opening
// photo, and in the corner the run of slide 2 goes on until all 100 are in.
// Grey = the paper, red = looks at seven. One typeface, Futura: its letters are
// made of circles and triangles, as our goal and herders are.
// The text spoken on each slide is the `say` field: it goes into the speaker
// notes and into script.md. The previous design is in presentation/v1/.
const fs = require("fs"), path = require("path");
const pptxgen = require("pptxgenjs");
const animate = require("./animate.js");
const F = f => path.join(__dirname, "figures", f);
const OUT = path.join(__dirname, "..");
const INK = "15161C", RED = "BF1029", PAPER = "4A4652", PALE = "FFF7E2", DIM = "A8A49B";
const W = 13.333, H = 7.5;

const p = new pptxgen();
p.layout = "LAYOUT_WIDE";                       // 13.33 x 7.5 in
p.title = "Herding a Starling-Like Flock";
p.theme = { headFontFace: "Futura", bodyFontFace: "Futura" };
p.defineSlideMaster({ title: "LAND", background: { color: "0C0D10" }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: .6, y: 6.08, w: 10.3, h: .95, fontSize: 28, color: PALE, align: "left", valign: "middle", margin: 0 }, text: "" } } ] });
p.defineSlideMaster({ title: "PHOTO", background: { color: "0C0D10" }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: .6, y: 6.05, w: 10.3, h: .75, fontSize: 44, color: PALE, align: "left", valign: "middle", margin: 0 }, text: "" } } ] });

const WPM = 125;                               // calm speaking speed
const countWords = t => t.replace(/\[click\]/g, "").trim().split(/\s+/).length;
// node build_slides.js --pdf: presentation/slides.pdf, with stills instead of
// videos and everything visible. Printed by Google Chrome from the same calls.
const PDF = process.argv[2] === "--pdf";
const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
let html = "";
const esc = t => t.replace(/&/g, "&amp;").replace(/</g, "&lt;");
function htmlText(text, x, y, w, h, o) {
  const runs = typeof text === "string" ? [{ text, options: {} }] : text;
  let ps = [""], gap = [0];
  runs.forEach(({ text, options: q = {} }) => {
    ps[ps.length - 1] += `<span style="font-size:${q.fontSize || o.fontSize}pt;color:#${q.color || o.color}">${esc(text)}</span>`;
    if (q.breakLine) { gap[gap.length - 1] = q.paraSpaceAfter || 0; ps.push(""); gap.push(0); }
  });
  const v = { top: "flex-start", middle: "center" }[o.valign];
  html += `<div style="left:${x}in;top:${y}in;width:${w}in;height:${h}in;display:flex;flex-direction:column;justify-content:${v};text-align:${o.align || "left"}">` +
    ps.map((t, i) => `<p style="margin:0 0 ${gap[i]}pt;font-size:0">${t}</p>`).join("") + "</div>";
}
const htmlImage = (f, x, y, w, h) => { html += `<img src="file://${encodeURI(f)}" style="left:${x}in;top:${y}in;width:${w}in;height:${h}in">`; };
const deck = [];
let click = 0, steps = 0, serial = 0;           // click 0 = visible from the start
const nm = kind => `${click ? `click${click}` : "base"}|${kind}${++serial}`;
const step = draw => { click = ++steps; draw(); click = 0; };   // shown on the next click
const T = (s, text, x, y, w, h, o = {}) => {
  if (PDF) return htmlText(text, x, y, w, h, { fontSize: 18, color: INK, valign: "top", ...o });
  s.addText(text, { objectName: nm("text"), x, y, w, h, fontSize: 18, color: INK, margin: 0, valign: "top", isTextBox: true, ...o });
};
// a drawing that covers the whole slide, transparent where nothing is drawn
const layer = (s, f, alt) => PDF ? htmlImage(F(f + ".png"), 0, 0, W, H) : s.addImage({ objectName: nm("image"), path: F(f + ".png"), x: 0, y: 0, w: W, h: H, altText: alt });
const dot = (s, x, y, d, color) => { if (PDF) html += `<div style="left:${x}in;top:${y}in;width:${d}in;height:${d}in;border-radius:50%;background:#${color}"></div>`;
  else s.addShape("ellipse", { objectName: nm("shape"), x, y, w: d, h: d, fill: { color } }); };
// a video that starts by itself when the slide opens; the PDF shows the poster
const video = (s, name, x, y, w, h, alt) => PDF ? htmlImage(F(name + "_poster.png"), x, y, w, h)
  : s.addMedia({ type: "video", path: F(name + ".mp4"), x, y, w, h, altText: alt, objectName: nm("video"),
    cover: "data:image/png;base64," + fs.readFileSync(F(name + "_poster.png")).toString("base64") });
// a statement: one large line and what it means
const say = (s, head, body, x, y, w, o = {}) => T(s, [{ text: head, options: { fontSize: o.big || 26, color: o.color || INK, breakLine: true } }, { text: body, options: { fontSize: o.small || 18, color: o.body || INK } }], x, y, w, o.h || 1.3, { align: o.align || "left" });

function slide(meta, draw) {
  if (meta.say) meta.sec = Math.round(countWords(meta.say) / WPM * 60) + 2;   // +2 s to change slides
  deck.push(meta);
  click = steps = 0;
  const n = deck.length, s = p.addSlide({ masterName: meta.photo ? "PHOTO" : "LAND" });
  const sky = F(`bg${String(n).padStart(2, "0")}.jpg`);
  s.background = { path: sky };
  if (PDF) { html += `${n > 1 ? "</section>" : ""}<section>`; htmlImage(sky, 0, 0, W, H); }
  if (meta.film) video(s, meta.film, 0, 0, W, H, meta.filmAlt);
  if (PDF) htmlText(meta.title, .6, meta.photo ? 6.05 : 6.08, 10.3, meta.photo ? .75 : .95, { fontSize: meta.photo ? 44 : 28, color: PALE, valign: "middle" });
  else s.addText(meta.title, { placeholder: "title" });
  if (!meta.photo) T(s, `${n}    ${meta.section}`, .6, 7.06, 8, .26, { fontSize: 12, color: DIM });
  if (meta.say) s.addNotes(`${meta.who} (~${meta.sec} s)\n\n${meta.say}`);
  draw(s);
}

slide({ photo: true, film: "open", filmAlt: "Photo of a starling flock at sunset; one bird after another is joined to its seven nearest", title: "Herding a Starling-Like Flock", section: "Title", who: "Ahmet",
  say: "Hello, I am Ahmet. (Mehmet:) And I am Mehmet. (Ahmet:) We wanted to do a project about starlings. On winter evenings, thousands of them turn together in the sky. This is called a murmuration. No bird leads. We learned that each one reacts to only about seven of its nearest neighbours. So we asked: how can robots use this idea?" },
  s => {
    T(s, [{ text: "Ahmet Selim Bayram, Mehmet Karakuzu", options: { color: PALE } }, { text: "      YZV406E Robotics, Istanbul Technical University", options: { color: DIM } }], .6, 6.82, 10.3, .32, { fontSize: 16 });
    T(s, "Photo: Christoffer A. Rasmussen, public domain, Wikimedia Commons (cropped; red lines added)", .6, 7.2, 10.3, .2, { fontSize: 9, color: "77746D" });
  });

slide({ film: "run", filmAlt: "Video: four herders bring 100 evaders into the goal", title: "How can a few robots move a crowd they cannot control?", section: "Introduction and motivation", who: "Mehmet",
  say: "While looking for an answer, we came across this problem. A few robots, the herders, must bring a large group, the evaders, into a goal. [click] They cannot control the evaders. They can only come close, and the evaders run away. [click] There is no leader and no communication, so every herder decides alone. Such robots could guide animals, or keep them away from sensitive areas." },
  s => {
    T(s, [{ text: "▲ ", options: { color: RED } }, { text: "herder" }], 7.6, .62, 1.4, .35, { fontSize: 16 });
    dot(s, 9.12, .67, .2, PALE);    // drawn, because the sign "●" is tiny in Keynote
    T(s, "goal", 9.42, .62, .8, .35, { fontSize: 16 });
    T(s, "birds: the evaders", 10.4, .62, 2.6, .35, { fontSize: 16 });
    step(() => say(s, "Push, don't steer", "Herders come close; evaders run away.", 7.6, 1.75, 5.1, { big: 32, small: 20 }));
    step(() => say(s, "Everyone decides alone", "No leader, no messages, only what each robot sees.", 7.6, 3.4, 5.1, { big: 32, small: 20 }));
  });

slide({ title: "The paper's answer: push the one farthest from the goal", section: "Background and related work", who: "Mehmet",
  say: "Earlier methods surround the herd, or switch between collecting and driving. In 2024, Zhang and colleagues found something simpler: outmost push. [click] A herder looks around, [click] picks the evader farthest from the goal, [click] and moves just behind it. The evader runs towards the goal." },
  s => {
    layer(s, "s03_base", "The goal, the herd and one herder, from a real run");
    T(s, "goal", .9, 2.65, 2.1, .6, { fontSize: 26, align: "center", valign: "middle" });
    step(() => { layer(s, "s03_look", "The herder's sensing range and the evaders in it"); say(s, "Look", "Which evaders can I see?", 8.6, .5, 4.6, { big: 32 }); });
    step(() => { layer(s, "s03_pick", "The evader farthest from the goal"); say(s, "Pick", "The one farthest from the goal.", 8.6, 1.85, 4.6, { big: 32 }); });
    step(() => { layer(s, "s03_push", "The herder moves just behind it"); say(s, "Push", "Go just behind it. It runs to the goal.", 8.6, 3.2, 4.6, { big: 32 }); });
    T(s, "The paper: Zhang et al., IEEE T-RO 2024. Before it: formations (Lien 2005, Song 2021), collect and drive (Strömbom 2014).", 8.6, 4.75, 4.2, .75, { fontSize: 12.5, color: PAPER });
  });

slide({ title: "Our question: what if they looked at only seven?", section: "Research gap and objectives", who: "Ahmet",
  say: "But who reacts to whom? In the paper, an evader follows one or two neighbours, or everyone it can see. And a herder considers every evader it can see. [click] Starlings are in between: about seven. The paper did not test that. [click] So we asked: what happens when the evaders look at only seven neighbours? And what happens when the herders do?" },
  s => {
    const under = (x, n, a, c) => T(s, [{ text: n, options: { fontSize: 40, color: c, breakLine: true } }, { text: a, options: { fontSize: 17, color: c } }], x - 1.9, 3.1, 3.8, 1.1, { align: "center" });
    layer(s, "s04_two", "A bird joined to its two nearest neighbours"); under(2.35, "1–2", "the paper: one or two", PAPER);
    layer(s, "s04_all", "The same bird joined to everyone in range"); under(11.0, "all", "the paper: everyone in sight", PAPER);
    step(() => { layer(s, "s04_seven", "The same bird joined to its seven nearest neighbours"); under(6.67, "7", "starlings (Ballerini et al., 2008)", RED); });
    step(() => {
      say(s, "Evaders that follow 7", "Does the herd still move well?", 1.6, 4.55, 4.9, { big: 24, h: .95 });
      say(s, "Herders that consider 7", "Do they push better, or worse?", 7.6, 4.55, 4.9, { big: 24, h: .95 });
    });
  });

slide({ title: "Our scope: a flat field, one goal, one hundred evaders", section: "Scope of the problem", who: "Mehmet",
  say: "Here is the scope. [click] We work on a flat, two-dimensional field. [click] One hundred evaders start twelve metres from the centre of a goal that is ten metres wide. [click] Two to five herders must bring in every single one. The field is open, except in one test with an obstacle." },
  s => {
    layer(s, "s05_base", "Start of a run, to scale: goal 10 m wide, 100 evaders 12 m from its centre, five herders");
    step(() => say(s, "Flat field", "Two dimensions.", 9.55, .5, 3.4, { big: 24, small: 16 }));
    step(() => {
      layer(s, "s05_ruler", "A ruler with one dot per metre");
      say(s, "One goal", "10 m wide, for all 100", 1.55, 2.3, 2.8, { big: 28, small: 16, align: "center" });
      T(s, "100 evaders", 6.9, .98, 2.5, .4, { fontSize: 24, align: "center" });
      T(s, "12 m", 5.9, 4.78, 1.3, .4, { fontSize: 22, align: "center" });
    });
    step(() => say(s, "2 to 5 herders", "Only they know the goal.", 9.55, 2.4, 3.4, { big: 24, small: 16, color: RED }));
  });

slide({ title: "Our change: same eyes, but only the seven nearest count", section: "Methodology", who: "Ahmet",
  say: "Left is the paper, right is ours. Everyone sees as far as before, but only the seven nearest count. [click] For an evader, this decides whom it follows. [click] For a herder, whom it pushes. The paper's herder goes to the far end of the herd; ours takes an evader close by. [click] The rest stays as in the paper, in our own Python simulator. The paper gives no weights for its flocking rule, so ours are equal." },
  s => {
    const pair = (x1, x2) => {
      T(s, "paper: everyone in range", x1 - 1.45, 3.42, 2.9, .3, { fontSize: 15, color: PAPER, align: "center" });
      T(s, "ours: the 7 nearest", x2 - 1.45, 3.42, 2.9, .3, { fontSize: 15, color: RED, align: "center" });
    };
    step(() => { layer(s, "s06_evader", "An evader follows all neighbours in range (left) or only the seven nearest (right)"); pair(2.0, 5.05);
      T(s, "An evader: whom it follows", .55, 3.9, 5.95, .42, { fontSize: 24, align: "center" }); });
    step(() => { layer(s, "s06_herder", "The same herder picks its target among all it sees (left) or among the seven nearest (right)"); pair(8.3, 11.35);
      T(s, "A herder: whom it pushes", 6.85, 3.9, 5.95, .42, { fontSize: 24, align: "center" }); });
    step(() => T(s, "Everything else stays as in the paper, in our own Python simulator.", .6, 4.88, 12.1, .4, { fontSize: 18, align: "center" }));
  });

slide({ title: "Three questions, and a check with robots", section: "Experimental setup", who: "Mehmet",
  say: "We asked three questions. [click] Does the starling rule work? [click] How far must everyone see? [click] And can a wall in front of the goal trap the herd? [click] Then we checked the second one with wheeled robots in Gazebo. The task is the same as in the paper: every evader must be inside the goal in time. Both rules get the same fifty random starts." },
  s => {
    [["Does the starling rule work?", "Paper against ours, with 2 to 5 herders", "Seven links"], ["How far must they see?", "Short, normal and long sensing ranges", "Four sensing ranges"],
     ["Can a wall trap the herd?", "A V-shaped wall in front of the goal", "A herd in a V-shaped wall"], ["Does it hold for robots?", "Two-wheeled robots in Gazebo", "A two-wheeled robot from above"]].forEach(([h, b, alt], i) => step(() => {
      const x = [1.75, 4.95, 8.1, 11.25][i];
      layer(s, `s07_${i + 1}`, alt);
      say(s, h, b, x - 1.38, 2.95, 2.76, { big: 22, small: 15, align: "center", h: 1.5 });
    }));
    [["Same 50 starts", "for the paper's rule and ours"], ["2950 runs", "in our simulator, plus 120 in Gazebo"], ["Same task as the paper", "all 100 inside within 1000 s"]].forEach(([a, b], i) =>
      T(s, [{ text: a, options: { fontSize: 17, breakLine: true } }, { text: b, options: { fontSize: 14, color: PAPER } }], .6 + i * 4.15, 4.83, 3.85, .65, { align: "center" }));
  });

slide({ film: "duel", filmAlt: "Video: the same start with the paper's herders (left) and with ours (right)", title: "Watch: same start, two ways to choose a target", section: "Results, side by side", who: "Ahmet",
  say: "Let us watch one start, twice, with three herders. This is the hard case: in the paper, too, only about one run in four succeeds. On the left is the paper. The herders run around the herd until the time is up. On the right is ours, and all one hundred are in. [click] This is the most common outcome. Over fifty starts, only ours finishes 23 times, and only the paper's 5 times." },
  s => {
    T(s, "Paper: all in range", .6, .42, 3.4, .4, { fontSize: 18, color: PAPER, valign: "middle" });
    T(s, "Ours: the 7 nearest", 7.15, .42, 3.2, .4, { fontSize: 18, color: RED, valign: "middle" });
    step(() => {
      layer(s, "s08_fifty", "All 50 starts, one bird each, grouped by outcome");
      [["23", "only ours finishes", RED, .55, 4.6], ["13", "both finish", INK, 5.52, 2.6], ["9", "neither finishes", PAPER, 8.59, 2.2], ["5", "only the paper's", PAPER, 10.9, 2.2]].forEach(([n, l, c, x, w]) =>
        T(s, [{ text: n + " ", options: { fontSize: 22 } }, { text: l, options: { fontSize: 15 } }], x, 5.05, w, .4, { color: c, valign: "middle" }));
    });
  });

slide({ title: "Same idea, two outcomes", section: "Results, experiment 1", who: "Ahmet",
  say: "This is our main result. Grey is the paper, red is ours. [click] With three herders, success doubles, from 36 to 72 percent. With four, the work takes half the time. [click] But there is a twist. When the evaders use the same rule, their herd gets looser, and herding takes longer. Three or fifteen neighbours were no better. So the same idea helps those who push, and slows down those who are pushed." },
  s => {
    T(s, "3 herders: runs that succeed, of 50", .6, .3, 6.2, .35, { fontSize: 17 });
    T(s, "4 herders: mean time to finish", 7.7, .3, 5.2, .35, { fontSize: 17 });
    layer(s, "s09_base", "Paper: 18 of 50 runs succeed with 3 herders; 473 s with 4 herders");
    const share = (x, n, l, c) => T(s, [{ text: n, options: { fontSize: 40, breakLine: true } }, { text: l, options: { fontSize: 16 } }], x - 1.5, 4.2, 3.0, .98, { align: "center", color: c });
    const time = (y, e, l, n, c) => { T(s, l, 7.7, y - .55, 5.2, .32, { fontSize: 16, color: c }); T(s, n, e + .25, y - .24, 1.6, .48, { fontSize: 26, color: c, valign: "middle" }); };
    share(2.0, "36%", "the paper", PAPER);
    time(1.62, 10.85, "the paper", "473 s", PAPER);
    T(s, "Brackets: 95% intervals; for the shares 24–50% and 58–83%. Success with 4 herders 86% and 96%, with 5 herders 86% and 90%, with 2 none.", 7.7, 4.92, 5.0, .5, { fontSize: 12, color: PAPER });
    step(() => {
      layer(s, "s09_herders", "Herders that look at seven: 36 of 50 runs succeed with 3 herders; 231 s with 4 herders");
      share(5.4, "72%", "herders look at 7", RED);
      time(2.92, 9.32, "herders look at 7", "231 s", RED);
    });
    step(() => {
      layer(s, "s09_evaders", "Evaders that look at seven: 615 s with 4 herders");
      time(4.22, 11.62, "evaders look at 7: looser, 30% longer", "615 s", RED);
    });
  });

slide({ title: "How far they see matters most", section: "Results, experiment 2 and Gazebo", who: "Mehmet",
  say: "Next: how far must they see? [click] If evaders see only one and a half metres, the herd falls apart and no run succeeds. From three metres on, every run does. The paper's evaders then pack tight and need eight seconds; starling-like ones stay loose and need minutes. [click] For herders, farther is not always better: a shorter range was faster. That fits our idea of fewer, closer targets. [click] In Gazebo, wheeled robots show the same trend. At first, herders got stuck at the goal; we fixed that." },
  s => {
    T(s, "Evaders see", .6, .42, 1.2, .3, { fontSize: 13, color: PAPER });
    T(s, "Mean time to bring the herd in", 2.0, .4, 4.4, .32, { fontSize: 17 });
    layer(s, "s10_chart", "Mean time against the evader range: at 2 m 473 and 615 s, at 3 m 8 and 322 s, at 4 m 8 and 219 s; nobody finishes at 1.5 m");
    ["1.5 m", "2 m", "3 m", "4 m"].forEach((t, i) => T(s, t, .6, 1.12 + i * .86, .95, .42, { fontSize: 20, valign: "middle" }));
    T(s, "nobody finishes", 2.0, 1.12, 3, .42, { fontSize: 18, valign: "middle" });
    [[2.01, 4.63, "473 s  paper's evaders", PAPER], [2.36, 5.43, "615 s  starling-like", RED], [2.87, 2.05, "8 s", PAPER], [3.22, 3.79, "322 s", RED], [3.73, 2.05, "8 s", PAPER], [4.08, 3.22, "219 s", RED]].forEach(([y, x, t, c]) =>
      T(s, t, x + .02, y - .16, 2.4, .32, { fontSize: 14, color: c, valign: "middle" }));
    step(() => T(s, "Too short: the herd falls apart. Enough: all finish.", .6, 4.55, 6.4, .35, { fontSize: 18 }));
    video(s, "gazebo", 7.35, .42, 5.38, 3.026, "Gazebo video: evaders that see 4 m, 2 m and 1.5 m");
    T(s, "Gazebo: 5 herders (red), 20 evaders (green), fixed herder rule", 7.35, 3.55, 5.4, .28, { fontSize: 12.5, color: PAPER });
    step(() => T(s, "Herders: farther is not always better.", .6, 5.02, 6.4, .35, { fontSize: 18 }));
    step(() => say(s, "Robots show the same trend", "75% succeed at 1.5 m, 100% at 2 and 4 m", 7.35, 4.3, 5.4, { big: 24, small: 18, h: 1 }));
  });

slide({ title: "Can a wall trap the herd?", section: "Results, experiment 3", who: "Ahmet",
  say: "Last question: can a wall trap the herd? [click] Tight herds, where evaders stay close together, were trapped in every run. [click] Loose herds, where they keep a distance, flow around the wall and were never trapped. [click] But the wall still slows them down: fewer runs finish in time, 36 percent instead of 86." },
  s => {
    const half = (f, x, h, n, c, alt) => step(() => {
      layer(s, f, alt);
      T(s, [{ text: h, options: { fontSize: 20, breakLine: true } }, { text: n, options: { fontSize: 34, color: c, breakLine: true } }, { text: "trapped", options: { fontSize: 20 } }], x, 1.65, 2.6, 1.7);
    });
    half("s11_tight", 4.05, "Tight herd", "100 of 100", INK, "A run after 100 s: the tight herd is held inside the V-shaped wall");
    half("s11_loose", 10.85, "Loose herd", "0 of 250", INK, "The same start after 100 s: the loose herd goes round the wall to the goal");
    step(() => T(s, "But slower: loose herds that finish in time fall from 86% to 36%", .6, 4.78, 12.1, .45, { fontSize: 24, align: "center" }));
  });

slide({ title: "Why does looking at fewer help?", section: "Discussion", who: "Ahmet",
  say: "So why does looking at fewer help? [click] Our herders cross to the other side of the herd less often. But the difference is small, so this question is still open. [click] There are limits, too. Our herders were not tested on robots. And there is no sensor noise." },
  s => {
    step(() => {
      layer(s, "s12_trip", "A herder goes round to the other side of the herd");
      say(s, "16% fewer trips", "to the other side of the herd: the targets are closer", 4.3, 1.0, 3.2, { big: 26, small: 18, h: 2 });
      T(s, "This explains a part. The rest is an open question.", .75, 4.15, 6.4, .8, { fontSize: 20 });
    });
    step(() => {
      T(s, "What we cannot claim", 7.75, .75, 5.1, .5, { fontSize: 28 });
      T(s, ["Our herders were not tested in Gazebo.", "There is no sensor noise.", "With 4 or 5 herders our baseline is below the paper's: it gives no flocking weights."].map((t, i) => ({ text: t, options: { breakLine: i < 2, paraSpaceAfter: 14 } })), 7.75, 1.55, 5.0, 3.4, { fontSize: 20 });
    });
  });

slide({ photo: true, title: "Look at fewer, herd better", section: "Conclusion", who: "Mehmet",
  say: "To sum up. [click] The paper showed robots a simple rule: push the farthest one. [click] We asked them to look at only seven. [click] With three robots, that doubled the success. Next, we want to try it on wheeled robots. Sometimes, seeing less is enough. Thank you for watching." },
  s => {
    [["The paper", "Push the farthest one."], ["Our idea", "Look at only the seven nearest."], ["What came out", "Success doubled with 3 robots."]].forEach(([a, b], i) => step(() =>
      say(s, a, b, 8.35, .55 + i * 1.15, 4.75, { big: 16, small: 20, color: "DCE4F2", body: "FFFFFF", h: 1 })));
    T(s, "Photo: Tanya Hart, CC BY-SA 2.0, Wikimedia Commons (cropped)", .6, 7.2, 10.3, .2, { fontSize: 9, color: "77746D" });
  });

slide({ title: "References", section: "Sources" }, s => {
  T(s, ["S. Zhang, X. Lei, M. Duan, X. Peng, J. Pan, “A distributed outmost push approach for multirobot herding,” IEEE T-RO, vol. 40, pp. 1706–1723, 2024.",
    "M. Ballerini et al., “Interaction ruling animal collective behavior depends on topological rather than metric distance,” PNAS, vol. 105, no. 4, pp. 1232–1237, 2008.",
    "C. W. Reynolds, “Flocks, herds and schools: A distributed behavioral model,” SIGGRAPH Comput. Graph., vol. 21, no. 4, pp. 25–34, 1987.",
    "D. Strömbom et al., “Solving the shepherding problem,” J. R. Soc. Interface, vol. 11, no. 100, 2014.",
    "J.-M. Lien et al., “Shepherding behaviors with multiple shepherds,” IEEE ICRA, pp. 3402–3407, 2005.",
    "H. Song et al., “Herding by caging,” Auton. Robots, vol. 45, pp. 613–631, 2021.",
    "Photos (Wikimedia Commons): “Studland starlings”, Tanya Hart, CC BY-SA 2.0; “Sort sol ved Ørnsø 2007”, C. A. Rasmussen, public domain."].map((t, i, a) => ({ text: `[${i + 1}]  ${t}`, options: { breakLine: i < a.length - 1, paraSpaceAfter: 9 } })), .6, .5, 12.1, 5.0, { fontSize: 14, color: PALE });
});

if (PDF) {
  const os = require("os"), dir = fs.mkdtempSync(path.join(os.tmpdir(), "slides-")), page = path.join(dir, "slides.html");
  fs.writeFileSync(page, `<!doctype html><meta charset="utf-8"><title>Herding a Starling-Like Flock</title><style>@page{size:${W}in ${H}in;margin:0}body{margin:0;font-family:Futura}p{white-space:pre-wrap}` +
    `section{position:relative;width:${W}in;height:${H - .005}in;overflow:hidden;break-after:page}section>*{position:absolute}</style>${html}</section>`);
  require("child_process").execFileSync(CHROME, ["--headless", "--disable-gpu", `--user-data-dir=${dir}/profile`, "--no-first-run", "--allow-file-access-from-files", "--no-pdf-header-footer", `--print-to-pdf=${path.join(OUT, "slides.pdf")}`, page], { stdio: "ignore", timeout: 60000 });
  fs.rmSync(dir, { recursive: true, force: true });
} else p.writeFile({ fileName: path.join(OUT, "slides.pptx") }).then(f => animate(f)).then(n => {
  console.log("clicks per slide:", n.join(" "));
  deck.filter(d => d.say).forEach((d, i) => { const c = (d.say.match(/\[click\]/g) || []).length; if (c !== n[i]) throw new Error(`slide ${i + 1}: ${c} cues in the text, ${n[i]} clicks`); });
  let md = "# Video script (max 7 min)\n\nGenerated by `build/build_slides.js`; the same text is in the speaker notes. **[click]** = press the key for the next item; videos start by themselves.\n";
  let total = 0, words = 0; const by = {};
  deck.filter(d => d.say).forEach((d, i) => {
    const n = countWords(d.say); total += d.sec; words += n; by[d.who] = (by[d.who] || 0) + d.sec;
    md += `\n## ${i + 1}. ${d.title}\n\n**${d.who}** · about ${d.sec} s · ${n} words\n\n${d.say.replace(/\[click\]/g, "**[click]**")}\n`;
    console.log(String(i + 1).padStart(2), d.who.padEnd(7), d.sec, "s", n, "words");
  });
  const mmss = t => `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
  md = md.replace("\n## 1.", `\nPlanned length: **${mmss(total)}**, ${words} words. ${Object.entries(by).map(([k, v]) => `${k} ${mmss(v)}`).join(", ")}.\n\n## 1.`);
  fs.writeFileSync(path.join(OUT, "script.md"), md);
  console.log("total", mmss(total), words, "words", by);
});
