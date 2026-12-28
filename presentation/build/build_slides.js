// Builds presentation/slides.pptx and presentation/script.md.
//   python presentation/build/make_figures.py
//   python presentation/build/make_wall_stills.py
//   python presentation/build/make_story_clips.py open|close|run|duel|scope
//   (cd presentation/build && npm install pptxgenjs && node build_slides.js)
// The text spoken on each slide is the `say` field: it goes into the speaker
// notes and into script.md.
const fs = require("fs"), path = require("path");
const pptxgen = require("pptxgenjs");
const animate = require("./animate.js");
const F = f => path.join(__dirname, "figures", f);
const OUT = path.join(__dirname, "..");
const INK = "1B2430", DARK = "14404A", SOFT = "EEF3F4", GREEN = "2E8B7A", RED = "C8553D",
      GOLD = "E0A100", PURPLE = "5B4B8A", GREY = "5F6F78", MINT = "9CC7BC", WHITE = "FFFFFF";

const p = new pptxgen();
p.layout = "LAYOUT_WIDE";                       // 13.33 x 7.5 in
p.title = "Herding a Starling-Like Flock";
p.theme = { headFontFace: "Cambria", bodyFontFace: "Calibri" };
p.defineSlideMaster({ title: "PHOTO", background: { color: "0A0F14" }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: .8, y: 4.8, w: 11.7, h: .9, fontSize: 48, bold: true, color: WHITE, align: "left", valign: "middle", margin: 0 }, text: "" } } ] });
p.defineSlideMaster({ title: "CONTENT", background: { color: WHITE },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: .6, y: .62, w: 12.1, h: .8, fontSize: 32, bold: true, color: DARK, align: "left", valign: "top", margin: 0 }, text: "" } },
    { text: { text: "Herding a Starling-Like Flock · YZV406E Robotics", options: { x: .6, y: 7.05, w: 7, h: .3, fontSize: 11, color: GREY, margin: 0 } } } ],
  slideNumber: { x: 12.2, y: 7.05, w: .5, h: .3, fontSize: 11, color: GREY, align: "right" } });

const WPM = 125;                               // calm speaking speed
const countWords = t => t.replace(/\[click\]/g, "").trim().split(/\s+/).length;
// node build_slides.js --static FILE.pptx: stills instead of videos, no
// animation. Export this one to presentation/slides.pdf (Keynote would show
// the first frame of each video).
const STATIC = process.argv[2] === "--static" ? process.argv[3] : null;
const deck = [];
function slide(meta, draw) {
  if (meta.say) meta.sec = Math.round(countWords(meta.say) / WPM * 60) + 2;   // +2 s to change slides
  deck.push(meta);
  click = steps = 0;
  const s = p.addSlide({ masterName: meta.photo ? "PHOTO" : "CONTENT" });
  if (meta.photo) {                              // a slowly zooming photo behind the text
    video(s, F(meta.photo + ".mp4"), meta.photo + "_poster.jpg", 0, 0, 13.333, 7.5, "Photo of a starling flock at sunset");
    T(s, meta.credit, 6.7, 7.12, 6.4, .25, { fontSize: 10, color: "A9B4BA", align: "right" });
  }
  s.addText(meta.title, { placeholder: "title" });
  if (!meta.photo) s.addText(meta.section.toUpperCase(), { x: .6, y: .3, w: 9, h: .28, fontSize: 13, bold: true, color: RED, charSpacing: 1.5, margin: 0, isTextBox: true });
  if (meta.say) s.addNotes(`${meta.who} (~${meta.sec} s)\n\n${meta.say}`);
  draw(s);
}
let click = 0, steps = 0, serial = 0;                       // click 0 = visible from the start
const PAD = "\u00A0\u00A0";                       // Keynote ignores table cell margins
const nm = kind => `${click ? `click${click}` : "base"}|${kind}${++serial}`;
const step = draw => { click = ++steps; draw(); click = 0; };   // shown on the next click
const T = (s, text, x, y, w, h, o = {}) => s.addText(text, { objectName: nm("text"), x, y, w, h, fontSize: 18, color: INK, margin: 0, valign: "top", isTextBox: true, ...o });
const card = (s, x, y, w, h, fill = SOFT) => s.addShape(p.ShapeType.roundRect, { objectName: nm("card"), x, y, w, h, rectRadius: .08, fill: { color: fill }, line: { color: fill } });
const img = (s, f, x, y, w, h, alt) => s.addImage({ objectName: nm("image"), path: F(f), x, y, w, h, sizing: { type: "contain", w, h }, altText: alt });
// a video that starts by itself when the slide opens; the PDF shows the poster
const video = (s, file, poster, x, y, w, h, alt) => STATIC ? img(s, poster, x, y, w, h, alt) : s.addMedia({ type: "video", path: file, x, y, w, h, altText: alt,
  cover: `data:image/${poster.endsWith("jpg") ? "jpeg" : "png"};base64,` + fs.readFileSync(F(poster)).toString("base64"), objectName: nm("video") });
function item(s, n, head, body, x, y, w, col = RED) {
  s.addText(n, { objectName: nm("dot"), shape: p.ShapeType.ellipse, x, y, w: .55, h: .55, fontSize: 16, bold: true, color: WHITE, fill: { color: col }, align: "center", valign: "middle", margin: 0 });
  T(s, [{ text: head, options: { bold: true, fontSize: 20, breakLine: true } }, { text: body, options: { fontSize: 18 } }], x + .75, y - .02, w - .75, 1.25);
}
function stat(s, big, label, x, y, w, h, col) {
  card(s, x, y, w, h);
  T(s, big, x + .25, y + .15, w - .5, .75, { fontSize: 36, bold: true, color: col, fontFace: "Cambria", valign: "middle" });
  T(s, label, x + .25, y + .92, w - .5, h - 1.0, { fontSize: 17 });
}

slide({ photo: "starlings_open", credit: "Photo: Tanya Hart, CC BY-SA 2.0, Wikimedia Commons (cropped, darkened)", title: "Herding a Starling-Like Flock", section: "Title", who: "Ahmet",
  say: "Hello, I am Ahmet. (Mehmet:) And I am Mehmet. (Ahmet:) We wanted to do a project about starlings. On winter evenings, thousands of them turn together in the sky. This is called a murmuration. No bird leads. We learned that each one reacts to only about seven of its nearest neighbours. So we asked: how can robots use this idea?" },
  s => {
    T(s, [{ text: "Ahmet Selim Bayram · Mehmet Karakuzu", options: { bold: true, color: WHITE } }, { text: "     YZV406E Robotics · Istanbul Technical University", options: { color: MINT } }], .8, 5.85, 11.5, .4, { fontSize: 18 });
  });

slide({ title: "How can a few robots move a crowd they cannot control?", section: "Introduction and motivation", who: "Mehmet",
  say: "While looking for an answer, we came across this problem. A few robots, the herders, must bring a large group, the evaders, into a goal. [click] They cannot control the evaders. They can only come close, and the evaders run away. [click] There is no leader and no communication, so every herder decides alone. Such robots could guide animals, or keep them away from sensitive areas." },
  s => {
    video(s, F("herding_run.mp4"), "herding_run_poster.png", .5, 1.55, 6.9, 5.175, "Video: four herders bring 100 evaders into the goal");
    T(s, "One real run, sped up", .5, 6.66, 6.9, .3, { fontSize: 14, color: GREY, italic: true, align: "center" });
    T(s, [{ text: "▲ ", options: { color: RED } }, { text: "herders     " }, { text: "● ", options: { color: INK } }, { text: "evaders     " }, { text: "● ", options: { color: MINT } }, { text: "goal" }], 7.9, 1.85, 4.9, .45, { fontSize: 20 });
    step(() => item(s, "1", "Push, don't steer", "Herders come close; evaders run away.", 7.9, 2.85, 4.9));
    step(() => item(s, "2", "Everyone decides alone", "No leader, no messages, only what each robot sees.", 7.9, 4.35, 4.9));
  });

slide({ title: "The paper's answer: push the one farthest from the goal", section: "Background and related work", who: "Mehmet",
  say: "Earlier methods surround the herd, or switch between collecting and driving. In 2024, Zhang and colleagues found something simpler: outmost push. [click] A herder looks around, [click] picks the evader farthest from the goal, [click] and moves just behind it. The evader runs towards the goal." },
  s => {
    img(s, "outmost.png", .5, 1.75, 6.9, 3.57, "A herder, its sensing range, the outmost evader and the steering point behind it");
    step(() => item(s, "1", "Look", "Which evaders can I see?", 7.9, 1.95, 4.9));
    step(() => item(s, "2", "Pick", "The one farthest from the goal.", 7.9, 3.15, 4.9));
    step(() => item(s, "3", "Push", "Go just behind it. It runs to the goal.", 7.9, 4.35, 4.9));
    T(s, [{ text: "The paper: ", options: { bold: true } }, { text: "Zhang et al., IEEE T-RO 2024.  " }, { text: "Before it: ", options: { bold: true } }, { text: "formations (Lien 2005, Song 2021), collect and drive (Strömbom 2014)." }], .6, 6.2, 12.1, .4, { fontSize: 16, color: GREY });
  });

slide({ title: "Our question: what if they looked at only seven?", section: "Research gap and objectives", who: "Ahmet",
  say: "But who reacts to whom? In the paper, an evader follows one or two neighbours, or everyone it can see. And a herder considers every evader it can see. [click] Starlings are in between: about seven. The paper did not test that. [click] So we asked: what happens when the evaders look at only seven neighbours? And what happens when the herders do?" },
  s => {
    s.addShape(p.ShapeType.line, { objectName: nm("line"), x: 2.2, y: 2.85, w: 8.9, h: 0, line: { color: "C9D3D7", width: 3 } });
    const node = (x, d, big, col, size) => s.addText(big, { objectName: nm("dot"), shape: p.ShapeType.ellipse, x: x - d / 2, y: 2.85 - d / 2, w: d, h: d, fontSize: size, bold: true, color: WHITE, fill: { color: col }, align: "center", valign: "middle", margin: 0, fontFace: "Cambria" });
    const under = (x, a, b, col) => T(s, [{ text: a, options: { bold: true, fontSize: 20, color: col, breakLine: true } }, { text: b, options: { fontSize: 18 } }], x - 1.9, 3.95, 3.8, .85, { align: "center" });
    node(2.2, 1.4, "1–2", GREY, 28); under(2.2, "The paper", "one or two neighbours", GREY);
    node(11.1, 1.4, "all", GREY, 28); under(11.1, "The paper", "everyone in sight", GREY);
    step(() => { node(6.65, 1.9, "≈ 7", GOLD, 44); under(6.65, "Starlings", "Ballerini et al., 2008", "9A6E00"); });
    step(() => {
      [["E", GREEN, "Evaders that follow 7", "Does the herd still move well?"], ["H", RED, "Herders that consider 7", "Do they push better, or worse?"]].forEach(([n, c, h, b], i) => {
        card(s, .6 + i * 6.2, 5.25, 5.9, 1.35);
        item(s, n, h, b, .9 + i * 6.2, 5.55, 5.4, c);
      });
    });
  });

slide({ title: "Our scope: a flat field, one goal, one hundred evaders", section: "Scope of the problem", who: "Mehmet",
  say: "Here is the scope. [click] We work on a flat, two-dimensional field. [click] One hundred evaders start twelve metres from the centre of a goal that is ten metres wide. [click] Two to five herders must bring in every single one. The field is open, except in one test with an obstacle." },
  s => {
    img(s, "scope.png", .5, 1.6, 7.4, 4.9, "Start of a run: goal 10 m wide, 100 evaders 12 m from its centre, two to five herders");
    step(() => item(s, "1", "Two dimensions", "Herders and evaders move on a plane.", 8.2, 1.8, 4.6, GREEN));
    step(() => item(s, "2", "One herd, one goal", "100 evaders; only the herders know the goal.", 8.2, 3.0, 4.6, GREEN));
    step(() => {
      item(s, "3", "Few herders, all evaders", "Success means that all 100 are in.", 8.2, 4.3, 4.6, GREEN);
      T(s, "Open field; one test adds an obstacle, one uses wheeled robots in Gazebo", 8.2, 5.65, 4.6, .8, { fontSize: 16, color: GREY, italic: true });
    });
  });

slide({ title: "Our change: same eyes, but only the seven nearest count", section: "Methodology", who: "Ahmet",
  say: "Left is the paper, right is ours. Everyone sees as far as before, but only the seven nearest count. [click] For an evader, this decides whom it follows. [click] For a herder, whom it pushes. The paper's herder goes to the far end of the herd; ours takes an evader close by. [click] The rest stays as in the paper, in our own Python simulator. The paper gives no weights for its flocking rule, so ours are equal." },
  s => {
    T(s, "Paper: everyone in range", .6, 1.62, 3.4, .35, { fontSize: 17, bold: true, color: GREY, align: "center" });
    T(s, "Ours: the 7 nearest in range", 4.1, 1.62, 3.4, .35, { fontSize: 17, bold: true, color: RED, align: "center" });
    step(() => {
      img(s, "method_evader.png", .6, 2.02, 6.9, 2.3, "An evader uses all neighbours in range (left) or only the 7 nearest (right)");
      item(s, "E", "Starling-like evader", "Follows its 7 nearest neighbours.", 7.9, 2.55, 4.9, GREEN);
    });
    step(() => {
      img(s, "method_herder.png", .6, 4.45, 6.9, 2.3, "The same herder picks the outmost evader of all it sees (left) or of the 7 nearest (right)");
      item(s, "H", "Topological herder", "Picks its target (yellow) among the 7 nearest evaders.", 7.9, 4.45, 4.9, RED);
    });
    step(() => item(s, "=", "Everything else", "As in the paper; our simulator in Python.", 7.9, 5.85, 4.9, GREY));
  });

slide({ title: "Three questions, and a check with robots", section: "Experimental setup", who: "Mehmet",
  say: "We asked three questions. [click] Does the starling rule work? [click] How far must everyone see? [click] And can a wall in front of the goal trap the herd? [click] Then we checked the second one with wheeled robots in Gazebo. The task is the same as in the paper: every evader must be inside the goal in time. Both rules get the same fifty random starts." },
  s => {
    [["E1", GREEN, "Does the starling rule work?", "Paper against ours, with 2 to 5 herders"], ["E2", PURPLE, "How far must they see?", "Short, normal and long sensing ranges"],
     ["E3", RED, "Can a wall trap the herd?", "A V-shaped wall in front of the goal"], ["R", GOLD, "Does it hold for robots?", "Two-wheeled robots in Gazebo"]].forEach(([n, c, h, b], i) => step(() => {
      const x = .6 + (i % 2) * 6.2, y = 1.8 + (i >> 1) * 1.75;
      card(s, x, y, 5.9, 1.5);
      item(s, n, h, b, x + .3, y + .38, 5.4, c);
    }));
    [["same 50 starts", "for the paper's rule and ours"], ["2950 runs", "in our simulator, plus 120 in Gazebo"], ["same task as the paper", "all 100 inside the goal within 1000 s"]].forEach(([a, b], i) =>
      T(s, [{ text: a, options: { bold: true, fontSize: 20, color: DARK, breakLine: true } }, { text: b, options: { fontSize: 16, color: GREY } }], .6 + i * 4.1, 5.7, 3.9, .9, { align: "center" }));
  });

slide({ title: "Watch: same start, two ways to choose a target", section: "Results · side by side", who: "Ahmet",
  say: "Let us watch one start, twice, with three herders. This is the hard case: in the paper, too, only about one run in four succeeds. On the left is the paper. The herders run around the herd until the time is up. On the right is ours, and all one hundred are in. [click] This is the most common outcome. Over fifty starts, only ours finishes 23 times, and only the paper's 5 times." },
  s => {
    video(s, F("duel.mp4"), "duel_poster.png", .6, 1.4, 12.1, 4.302, "Demo video: the same start with the paper's herders and with ours");
    step(() => {
      [["23", "only ours finishes", RED], ["13", "both finish", GREEN], ["9", "neither finishes", GREY], ["5", "only the paper's finishes", GREY]].forEach(([n, l, c], i) =>
        T(s, [{ text: n + "  ", options: { bold: true, fontSize: 28, color: c, fontFace: "Cambria" } }, { text: l, options: { fontSize: 17 } }], .6 + i * 3.03, 5.85, 3.0, .5, { align: "center", valign: "middle" }));
      T(s, "All 50 starts with 3 herders. The video shows the first start of the most common outcome.\n3 herders is the hard case: about 1 run in 4 succeeds in the paper too (read from its Fig. 9). With 4 or 5 it works well.", .6, 6.36, 12.1, .55, { fontSize: 14, italic: true, color: GREY, align: "center" });
    });
  });

slide({ title: "Same idea, two outcomes", section: "Results · E1", who: "Ahmet",
  say: "This is our main result. Grey is the paper, red is ours. [click] With three herders, success doubles, from 36 to 72 percent. With four, the work takes half the time. [click] But there is a twist. When the evaders use the same rule, their herd gets looser, and herding takes longer. Three or fifteen neighbours were no better. So the same idea helps those who push, and slows down those who are pushed." },
  s => {
    img(s, "e1_story.png", .5, 1.65, 6.6, 4.6, "Success rate with two to five herders: the paper's herder against ours");
    T(s, "50 runs per bar; lines show 95% intervals", .5, 6.3, 6.6, .35, { fontSize: 14, color: GREY, italic: true, align: "center" });
    step(() => {
      card(s, 7.5, 1.65, 5.2, 2.5);
      T(s, "Herders look at 7: better", 7.8, 1.82, 4.7, .4, { fontSize: 20, bold: true, color: RED });
      T(s, [{ text: "36%", options: { color: GREY } }, { text: " → ", options: { color: GREY } }, { text: "72%", options: { color: RED } }], 7.8, 2.25, 4.7, .95, { fontSize: 50, bold: true, fontFace: "Cambria", valign: "middle" });
      T(s, "success with 3 herders; half the time with 4", 7.8, 3.35, 4.7, .6, { fontSize: 18 });
    });
    step(() => {
      card(s, 7.5, 4.4, 5.2, 2.2);
      T(s, "Evaders look at 7: slower", 7.8, 4.57, 4.7, .4, { fontSize: 20, bold: true, color: GREEN });
      T(s, "A looser herd", 7.8, 5.0, 4.7, .7, { fontSize: 34, bold: true, color: GREEN, fontFace: "Cambria", valign: "middle" });
      T(s, "takes about 30% longer with 4 herders", 7.8, 5.85, 4.7, .5, { fontSize: 18 });
    });
  });

slide({ title: "How far they see matters most", section: "Results · E2 and Gazebo", who: "Mehmet",
  say: "Next: how far must they see? [click] If evaders see only one and a half metres, the herd falls apart and no run succeeds. From three metres on, every run does. The paper's evaders then pack tight and need eight seconds; starling-like ones stay loose and need minutes. [click] For herders, farther is not always better: a shorter range was faster. That fits our idea of fewer, closer targets. [click] In Gazebo, wheeled robots show the same trend. At first, herders got stuck at the goal; we fixed that." },
  s => {
    img(s, "e2_story.png", .5, 1.6, 5.3, 3.975, "Time to finish against the evader range for both kinds of evaders");
    step(() => T(s, [{ text: "Too short: ", options: { bold: true, color: RED } }, { text: "herd falls apart. " }, { text: " Enough: ", options: { bold: true, color: GREEN } }, { text: "all finish." }], .6, 5.8, 5.6, .4, { fontSize: 18 }));
    video(s, path.join(OUT, "gazebo_best_paper_worst_seed0.mp4"), "gazebo_poster.png", 6.3, 1.65, 6.4, 3.6, "Gazebo video: best, paper's and worst range");
    T(s, "Gazebo: 5 herders (red), 20 evaders (green), fixed herder rule", 6.3, 5.3, 6.4, .3, { fontSize: 14, color: GREY, italic: true, align: "center" });
    step(() => T(s, [{ text: "Herders: ", options: { bold: true, color: RED } }, { text: "farther is not always better." }], .6, 6.3, 5.6, .4, { fontSize: 18 }));
    step(() => {
      card(s, 6.3, 5.75, 6.4, .95);
      T(s, [{ text: "Robots succeed: ", options: { bold: true } }, { text: "75% at 1.5 m, 100% at 2 m and at 4 m" }], 6.55, 5.75, 5.95, .95, { fontSize: 19, valign: "middle" });
    });
  });

slide({ title: "Can a wall trap the herd?", section: "Results · E3", who: "Ahmet",
  say: "Last question: can a wall trap the herd? [click] Tight herds, where evaders stay close together, were trapped in every run. [click] Loose herds, where they keep a distance, flow around the wall and were never trapped. [click] But the wall still slows them down: fewer runs finish in time, 36 percent instead of 86." },
  s => {
    const half = (x, f, h, col, big, alt) => step(() => {
      card(s, x, 1.6, 5.9, 3.95);
      img(s, f, x + .15, 1.7, 3.3, 3.75, alt);
      T(s, h, x + 3.6, 2.55, 2.2, .45, { fontSize: 22, bold: true, color: col });
      T(s, big, x + 3.6, 3.05, 2.2, .6, { fontSize: 30, bold: true, color: col, fontFace: "Cambria" });
      T(s, "trapped", x + 3.6, 3.65, 2.2, .45, { fontSize: 20 });
    });
    half(.6, "wall_tight.png", "Tight herd", RED, "100 of 100", "A run after 100 s: the tight herd is held inside the V-shaped wall");
    half(6.8, "wall_loose.png", "Loose herd", GREEN, "0 of 250", "The same start after 100 s: the loose herd goes round the wall to the goal");
    step(() => {
      card(s, .6, 5.75, 12.1, .85);
      T(s, [{ text: "But slower: ", options: { bold: true, color: PURPLE } }, { text: "loose herds that finish in time fall from 86% to 36%" }], .9, 5.75, 11.5, .85, { fontSize: 22, align: "center", valign: "middle" });
    });
    T(s, "Two runs from the same start after 100 s, 5 herders (seed 47, chosen for clarity)", .6, 6.68, 12.1, .28, { fontSize: 14, color: GREY, italic: true, align: "center" });
  });

slide({ title: "Why does looking at fewer help?", section: "Discussion", who: "Ahmet",
  say: "So why does looking at fewer help? [click] Our herders cross to the other side of the herd less often. But the difference is small, so this question is still open. [click] There are limits, too. Our herders were not tested on robots. And there is no sensor noise." },
  s => {
    [["What we think", GREEN, ["Closer targets, fewer trips to the other side of the herd (16% fewer)", "This explains only a part", "The rest is an open question"]],
     ["What we cannot claim", RED, ["Our herders were not tested in Gazebo", "No sensor noise", "With 4–5 herders our baseline is below the paper's: it gives no flocking weights"]]].forEach(([h, c, b], i) => step(() => {
      card(s, .6 + i * 6.2, 1.75, 5.9, 4.75);
      T(s, h, .95 + i * 6.2, 2.0, 5.2, .45, { fontSize: 24, bold: true, color: c });
      T(s, b.map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < b.length - 1, paraSpaceAfter: 12 } })), .95 + i * 6.2, 2.75, 5.2, 3.6, { fontSize: 23 });
    }));
  });

slide({ photo: "starlings_close", credit: "Photo: Christoffer A. Rasmussen, public domain, Wikimedia Commons (cropped, darkened)", title: "Look at fewer, herd better", section: "Conclusion", who: "Mehmet",
  say: "To sum up. [click] The paper showed robots a simple rule: push the farthest one. [click] We asked them to look at only seven. [click] With three robots, that doubled the success. Next, we want to try it on wheeled robots. Sometimes, seeing less is enough. Thank you for watching." },
  s => {
    [["The paper", "Push the farthest one."], ["Our idea", "Look at only the seven nearest."], ["What came out", "Success doubled with 3 robots."]].forEach(([a, b], i) => step(() =>
      T(s, [{ text: a, options: { bold: true, fontSize: 18, color: GOLD, breakLine: true } }, { text: b, options: { fontSize: 20, color: WHITE } }], .8 + i * 4.05, 5.85, 3.9, .85)));
  });

slide({ title: "References", section: "Sources" }, s => {
  T(s, ["S. Zhang, X. Lei, M. Duan, X. Peng, J. Pan, “A distributed outmost push approach for multirobot herding,” IEEE T-RO, vol. 40, pp. 1706–1723, 2024.",
    "M. Ballerini et al., “Interaction ruling animal collective behavior depends on topological rather than metric distance,” PNAS, vol. 105, no. 4, pp. 1232–1237, 2008.",
    "C. W. Reynolds, “Flocks, herds and schools: A distributed behavioral model,” SIGGRAPH Comput. Graph., vol. 21, no. 4, pp. 25–34, 1987.",
    "D. Strömbom et al., “Solving the shepherding problem,” J. R. Soc. Interface, vol. 11, no. 100, 2014.",
    "J.-M. Lien et al., “Shepherding behaviors with multiple shepherds,” IEEE ICRA, pp. 3402–3407, 2005.",
    "H. Song et al., “Herding by caging,” Auton. Robots, vol. 45, pp. 613–631, 2021.",
    "Photos (Wikimedia Commons): “Studland starlings”, Tanya Hart, CC BY-SA 2.0; “Sort sol ved Ørnsø 2007”, C. A. Rasmussen, public domain."].map((t, i, a) => ({ text: `[${i + 1}]  ${t}`, options: { breakLine: i < a.length - 1, paraSpaceAfter: 12 } })), .6, 1.8, 12.1, 4.8, { fontSize: 18 });
});

if (STATIC) p.writeFile({ fileName: STATIC });
else p.writeFile({ fileName: path.join(OUT, "slides.pptx") }).then(f => animate(f)).then(n => {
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
