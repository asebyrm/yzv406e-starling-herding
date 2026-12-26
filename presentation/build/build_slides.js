// Builds presentation/slides.pptx and presentation/script.md.
//   python presentation/build/make_figures.py
//   python presentation/build/make_clips.py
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
p.defineSlideMaster({ title: "DARK", background: { color: DARK }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: .8, y: 2.0, w: 11.7, h: 1.1, fontSize: 48, bold: true, color: WHITE, align: "left", margin: 0 }, text: "" } } ] });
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
  const s = p.addSlide({ masterName: meta.dark ? "DARK" : "CONTENT" });
  s.addText(meta.title, { placeholder: "title" });
  if (!meta.dark) s.addText(meta.section.toUpperCase(), { x: .6, y: .3, w: 9, h: .28, fontSize: 13, bold: true, color: RED, charSpacing: 1.5, margin: 0, isTextBox: true });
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
  cover: "data:image/png;base64," + fs.readFileSync(F(poster)).toString("base64"), objectName: nm("video") });
function item(s, n, head, body, x, y, w, col = RED) {
  s.addText(n, { objectName: nm("dot"), shape: p.ShapeType.ellipse, x, y, w: .55, h: .55, fontSize: 16, bold: true, color: WHITE, fill: { color: col }, align: "center", valign: "middle", margin: 0 });
  T(s, [{ text: head, options: { bold: true, fontSize: 20, breakLine: true } }, { text: body, options: { fontSize: 18 } }], x + .75, y - .02, w - .75, 1.25);
}
function stat(s, big, label, x, y, w, h, col) {
  card(s, x, y, w, h);
  T(s, big, x + .25, y + .15, w - .5, .75, { fontSize: 36, bold: true, color: col, fontFace: "Cambria", valign: "middle" });
  T(s, label, x + .25, y + .92, w - .5, h - 1.0, { fontSize: 17 });
}

slide({ dark: true, title: "Herding a Starling-Like Flock", section: "Title", who: "Ahmet",
  say: "Hello. We study how a few robots can herd a large group when every agent looks only at its nearest neighbours." },
  s => {
    T(s, "Topological neighbourhoods for distributed multi-robot herding", .8, 3.2, 11.5, .6, { fontSize: 24, color: MINT });
    T(s, "Ahmet Selim Bayram · Mehmet Karakuzu", .8, 5.6, 11.5, .45, { fontSize: 20, bold: true, color: WHITE });
    T(s, "YZV406E Robotics · Istanbul Technical University", .8, 6.08, 11.5, .4, { fontSize: 18, color: MINT });
  });

slide({ title: "A few robots must move a large group they cannot control", section: "Introduction and motivation", who: "Mehmet",
  say: "In robotic herding, a few robots, the herders, bring a large group of agents, the evaders, into a goal region. [click] The herders cannot control the evaders. The evaders only run away from them. [click] There is no central controller and no communication, [click] so each herder decides alone. This is useful for guiding animals or simple robots. Our standard task has one hundred evaders and up to five herders." },
  s => {
    step(() => item(s, "1", "Herders push, evaders flee", "Herders cannot steer the evaders directly.", .6, 1.95, 5.3));
    step(() => item(s, "2", "No leader, no messages", "No central controller, no communication.", .6, 3.4, 5.3));
    step(() => item(s, "3", "Local decisions", "Each herder uses only what it senses.", .6, 4.85, 5.3));
    img(s, "scene.png", 6.4, 1.75, 6.3, 3.565, "Start of a run: goal circle, 100 evaders 12 m away and three herders behind them");
    T(s, "Start of a run: 100 evaders, goal radius 5 m", 6.4, 5.6, 6.3, .4, { fontSize: 16, color: GREY, italic: true, align: "center" });
  });

slide({ title: "Outmost push: always push the evader farthest from the goal", section: "Background and related work", who: "Mehmet",
  say: "Earlier methods use formations, or switch between collecting and driving. We build on outmost push by Zhang and colleagues, from 2024. [click] A herder looks at the evaders within three metres, [click] picks the one farthest from the goal, [click] and moves just behind it. That evader then runs towards the goal. This single rule collects and drives the herd at the same time. The authors released no code, so we reimplemented the method." },
  s => {
    img(s, "outmost.png", .5, 1.75, 6.9, 3.57, "A herder, its sensing range, the outmost evader and the steering point behind it");
    step(() => item(s, "1", "Look", "Find the evaders within 3 m.", 7.8, 1.9, 5));
    step(() => item(s, "2", "Pick", "Take the one farthest from the goal.", 7.8, 3.1, 5));
    step(() => item(s, "3", "Push", "Move 0.4 m behind it, so it flees towards the goal.", 7.8, 4.3, 5));
    T(s, [{ text: "Related: ", options: { bold: true } }, { text: "formations (Lien 2005, Song 2021), collect-and-drive (Strömbom 2014).  " }, { text: "Base method: ", options: { bold: true } }, { text: "Zhang et al., IEEE T-RO 2024; no code released." }], .6, 6.1, 12.1, .7, { fontSize: 16, color: GREY });
  });

slide({ title: "The gap: outmost push with a starling's seven neighbours", section: "Research gap and objectives", who: "Ahmet",
  say: "Here is the gap. In the paper, an evader reacts to one or two neighbours, or to everyone in range. But a starling reacts to about seven nearest neighbours, however dense the flock is. Values in between were not tested. So we ask three things. [click] Does the starling rule work? [click] How much does the sensing range matter? [click] And does a medium number of neighbours help at an obstacle?" },
  s => {
    card(s, .6, 1.75, 4.6, 4.9, DARK);
    T(s, "≈ 7", .95, 2.0, 4, 1.5, { fontSize: 80, bold: true, color: GOLD, fontFace: "Cambria" });
    T(s, "nearest neighbours: what a starling reacts to, however dense the flock (Ballerini et al., 2008)", .95, 3.7, 3.9, 1.3, { fontSize: 19, color: WHITE });
    T(s, "Tested before: 1–2, or everyone in range", .95, 5.5, 3.9, .8, { fontSize: 18, bold: true, color: MINT });
    [["E1", GREEN, "Does the starling rule work?", "For evaders, for herders, and for k = 3, 7, 15"],
     ["E2", PURPLE, "How much does the sensing range matter?", "Success, time and lost evaders"],
     ["E3", RED, "Does a medium k help at a concave obstacle?", "Getting stuck against breaking apart"]].forEach(([n, c, h, b], i) => {
      step(() => {
        card(s, 5.6, 1.75 + i * 1.7, 7.1, 1.5);
        item(s, n, h, b, 5.85, 2.02 + i * 1.7, 6.7, c);
      });
    });
  });

slide({ title: "Our change: same range, but only the k nearest agents", section: "Methodology", who: "Ahmet",
  say: "Our change is small. The sensing range stays the same, but an agent uses only its seven nearest neighbours inside it. [click] A starling-like evader does this when it moves towards the group. [click] A topological herder does it when it picks its target: here it takes a close evader instead of one at the far end. Everything else stays as in the paper. [click] We wrote the simulator in Python with the paper's parameters. The paper gives no weights for its flocking rule, called SAC, so we use equal weights." },
  s => {
    T(s, "Paper: everyone in range", .6, 1.62, 3.4, .35, { fontSize: 17, bold: true, color: GREY, align: "center" });
    T(s, "Ours: the 7 nearest in range", 4.1, 1.62, 3.4, .35, { fontSize: 17, bold: true, color: DARK, align: "center" });
    step(() => {
      img(s, "method_evader.png", .6, 2.02, 6.9, 2.3, "An evader uses all neighbours in range (left) or only the 7 nearest (right)");
      item(s, "E", "Starling-like evader", "Moves towards its 7 nearest neighbours within 2 m.", 7.9, 2.5, 4.9, GREEN);
    });
    step(() => {
      img(s, "method_herder.png", .6, 4.45, 6.9, 2.3, "The same herder picks the outmost evader of all it sees (left) or of the 7 nearest (right)");
      item(s, "H", "Topological herder", "Picks its target (yellow) among the 7 nearest evaders within 3 m.", 7.9, 4.45, 4.9, RED);
    });
    step(() => item(s, "S", "Simulator", "Python/NumPy, the paper's parameters, 28 tests.", 7.9, 5.8, 4.9, PURPLE));
  });

slide({ title: "Three experiments, 2950 simulation runs, and a robot test", section: "Experimental setup", who: "Mehmet",
  say: "We ran three experiments with fifty random starts per setting, and we fixed the seeds in advance. The baseline is the paper's method. A run succeeds when all evaders are in the goal within one thousand seconds. A failed run counts as one thousand seconds. We also tested the sensing range in Gazebo, with two-wheeled robots that must turn before they drive." },
  s => {
    const h = t => ({ text: PAD + t, options: { bold: true, color: WHITE, fill: { color: DARK } } });
    const c = (t, o = {}) => ({ text: PAD + t, options: o });
    s.addTable([
      [h(""), h("What we vary"), h("Herders"), h("Runs")],
      [c("E1", { bold: true, color: GREEN }), c("Metric or topological evaders and herders; k = 3, 7, 15"), c("2–5"), c("950")],
      [c("E2", { bold: true, color: PURPLE }), c("Evader range 1.5–4 m; herder range 2–3 m"), c("4"), c("600")],
      [c("E3", { bold: true, color: RED }), c("7 evader rules, with and without the obstacle"), c("3, 5"), c("1400")],
      [c("Gazebo", { bold: true }), c("Best, paper's and worst range; 20 evaders, two-wheeled robots"), c("5"), c("60")],
    ], { x: .6, y: 1.8, w: 12.1, colW: [1.4, 7.9, 1.4, 1.4], rowH: .58, fontSize: 19, color: INK, valign: "middle", border: { type: "solid", pt: 1, color: "DDE4E6" }, margin: [0, .02, 0, .02] });
    [["Success rate", "All 100 evaders in the goal within 1000 s"], ["Completion time", "A failed run counts as 1000 s"], ["Fair comparison", "50 starts per setting, seeds fixed in advance, 95% intervals"]].forEach(([a, b], i) => {
      card(s, .6 + i * 4.1, 5.15, 3.9, 1.5);
      T(s, [{ text: a, options: { bold: true, fontSize: 19, breakLine: true } }, { text: b, options: { fontSize: 17 } }], .85 + i * 4.1, 5.32, 3.45, 1.25);
    });
  });

slide({ title: "Topological herders double the success with three herders", section: "Results · E1", who: "Ahmet",
  say: "First, we reproduce the paper's trend: more herders give more success, although with four and five herders we stay below the paper. Our main result is the red line. When herders look only at their seven nearest evaders, [click] success with three herders doubles, from 36 to 72 percent. [click] With four herders, the time falls by half. For evaders, the same rule does not help. [click] In green, their herd is looser, and herding takes longer. Three neighbours are the slowest; seven and fifteen are similar." },
  s => {
    img(s, "e1.png", .5, 1.6, 8.5, 3.973 * 1.0, "Success rate and completion time against the number of herders for the four variants");
    T(s, "50 runs per point; bars are 95% intervals", .5, 5.75, 8.5, .35, { fontSize: 15, color: GREY, italic: true, align: "center" });
    step(() => stat(s, "0.36 → 0.72", "success with 3 herders when the herders are topological", 9.3, 1.65, 3.5, 1.65, RED));
    step(() => stat(s, "473 → 231 s", "time with 4 herders when the herders are topological", 9.3, 3.45, 3.5, 1.65, RED));
    step(() => stat(s, "473 → 615 s", "slower with starling-like evaders (4 herders)", 9.3, 5.25, 3.5, 1.55, GREEN));
    click = 3;
    card(s, .6, 6.2, 8.4, .6);
    T(s, [{ text: "Evaders with k = 3, 7, 15: ", options: { bold: true, color: GREEN } }, { text: "848, 615, 692 s. Only k = 3 is clearly slower." }], .85, 6.2, 8.0, .6, { fontSize: 18, valign: "middle" });
  });

slide({ title: "Same starts, both herders: usually better, not always", section: "Results · E1 demo", who: "Ahmet",
  say: "Here are four starts with three herders. We fixed these seeds before looking at results. The paper's herder is on top, ours is below. In seeds zero and two both finish, and ours is faster. In seed one only ours finishes, and in seed three only the paper's. [click] So ours is better on average, but not in every run." },
  s => {
    video(s, path.join(OUT, "demo_seeds0-3.mp4"), "demo_end.png", .6, 1.4, 12.1, 4.916, "Demo video: four seeds, metric herders above, topological herders below");
    click++;
    T(s, "All 50 starts:", .6, 6.42, 1.8, .5, { fontSize: 18, bold: true, valign: "middle" });
    [["both finish", "13"], ["only topological", "23"], ["only metric", "5"], ["neither", "9"]].forEach(([a, b], i) => {
      T(s, [{ text: b + "  ", options: { fontSize: 26, bold: true, color: i == 1 ? RED : DARK, fontFace: "Cambria" } }, { text: a, options: { fontSize: 18 } }], 2.6 + i * 2.6, 6.42, 2.5, .5, { valign: "middle" });
    });
  });

slide({ title: "The sensing range matters more than the neighbour rule", section: "Results · E2 and Gazebo", who: "Mehmet",
  say: "Next, the sensing range. If evaders see only one and a half metres, no run succeeds, and two thirds of them are lost: no herder sees them any more. From three metres on, every run succeeds. [click] For herders, the paper proves a minimum range of 2.35 metres. Below it, success falls to 42 percent. But seeing farther is not faster. [click] In Gazebo, the trend is the same. The robot alone outside the goal is a lost evader." },
  s => {
    img(s, "e2.png", .5, 1.55, 7.3, 3.472, "Success rate and time against the evader range for metric and starling-like evaders");
    T(s, "4 herders, 50 runs per point; bars are 95% intervals", .5, 5.1, 7.3, .35, { fontSize: 15, color: GREY, italic: true, align: "center" });
    click++;
    card(s, .6, 5.6, 7.1, 1.15);
    T(s, [{ text: "Herder range: ", options: { bold: true } }, { text: "success 0.42 at 2 m, 0.86 at 2.35 m (the paper's proven minimum). 3 m is not faster: 473 s against 272 s." }], .85, 5.72, 6.65, .95, { fontSize: 18 });
    click = 0;
    video(s, path.join(OUT, "gazebo_best_paper_worst_seed0.mp4"), "gazebo_poster.png", 8.2, 1.45, 4.5, 2.531, "Gazebo video: best, paper's and worst range");
    T(s, "Gazebo: 5 herders (red), 20 evaders (green)", 8.2, 4.05, 4.5, .35, { fontSize: 15, color: GREY, italic: true, align: "center" });
    click = 2;
    const hh = t => ({ text: PAD + t, options: { bold: true, color: WHITE, fill: { color: DARK } } });
    s.addTable([[hh("Evader range"), hh("Points"), hh("Robots")], ...[["1.5 m", "0.35", "0.45"], ["2 m (paper)", "1.00", "1.00"], ["4 m", "1.00", "1.00"]].map(q => q.map(v => PAD + v))],
      { objectName: nm("table"), x: 8.2, y: 4.55, w: 4.5, colW: [2.1, 1.2, 1.2], rowH: .46, fontSize: 17, color: INK, valign: "middle", border: { type: "solid", pt: 1, color: "DDE4E6" }, margin: [0, .02, 0, .02] });
    T(s, "Success rate, 5 herders and 20 evaders", 8.2, 6.45, 4.5, .35, { fontSize: 15, color: GREY, italic: true, align: "center" });
  });

slide({ title: "At an obstacle, our flock flows around instead of getting stuck", section: "Results · E3", who: "Ahmet",
  say: "The third experiment adds the paper's V-shaped obstacle. In the paper, compact herds get stuck in it. We hoped a medium number of neighbours would avoid this. [click] But our SAC flock almost never gets stuck, whatever the number, so a medium number has no advantage. [click] More compact rules do get stuck, in 47 of 200 runs. [click] The reason is separation. Without it, 29 evaders instead of 4 sit inside the V after ten seconds." },
  s => {
    video(s, F("obstacle.mp4"), "obstacle_poster.png", .5, 1.6, 7.7, 4.377, "Video: the SAC herd flows around the V, the more compact NLA herd is held in it");
    T(s, "Same start (seed 0), 5 herders, twice real time", .5, 6.05, 7.7, .35, { fontSize: 15, color: GREY, italic: true, align: "center" });
    step(() => stat(s, "2 of 500", "runs stuck with loose rules (SAC and HA, any k)", 8.5, 1.65, 4.2, 1.55, GREEN));
    step(() => stat(s, "47 of 200", "runs stuck with compact rules (LCH and NLA)", 8.5, 3.35, 4.2, 1.55, RED));
    step(() => stat(s, "4 → 29", "evaders inside the V after 10 s without the separation term", 8.5, 5.05, 4.2, 1.65, PURPLE));
  });

slide({ title: "Why it helps, and what we cannot claim yet", section: "Discussion", who: "Ahmet",
  say: "Why do topological herders work better? [click] They cross to the other side of the herd sixteen percent less often. That fits our idea, but it is too small to explain the whole gain, so this question stays open. [click] There are also limits. We tested topological herders only with point agents, not in Gazebo. Our SAC weights may differ from the paper's. And there is no sensor noise." },
  s => {
    click++;
    card(s, .6, 1.75, 5.9, 4.75);
    T(s, "What we know", .95, 2.0, 5.2, .45, { fontSize: 22, bold: true, color: GREEN });
    T(s, [{ text: "Fewer, closer targets are better for a herder: E1 (7 nearest) and E2 (shorter range) agree.", options: { bullet: true, breakLine: true, paraSpaceAfter: 10 } },
          { text: "Topological herders cross the herd 16% less often.", options: { bullet: true, breakLine: true, paraSpaceAfter: 10 } },
          { text: "That explains only part of the gain.", options: { bullet: true } }], .95, 2.65, 5.2, 3.7, { fontSize: 23 });
    click++;
    card(s, 6.8, 1.75, 5.9, 4.75);
    T(s, "Limitations", 7.15, 2.0, 5.2, .45, { fontSize: 22, bold: true, color: RED });
    T(s, [{ text: "Topological herders were tested only with point agents, not in Gazebo.", options: { bullet: true, breakLine: true, paraSpaceAfter: 10 } },
          { text: "The paper gives no SAC weights; ours are equal.", options: { bullet: true, breakLine: true, paraSpaceAfter: 10 } },
          { text: "No sensor noise; the model is chaotic, so single runs say little.", options: { bullet: true } }], 7.15, 2.65, 5.2, 3.7, { fontSize: 23 });
  });

slide({ dark: true, title: "Look at fewer evaders, herd better", section: "Conclusion", who: "Mehmet",
  say: "To conclude: [click] a herder that looks only at its seven nearest evaders uses less information and herds better. [click] For evaders the same rule slows things down, and the sensing range matters most. [click] Next, we want to test topological herders on robots. Thank you for watching." },
  s => {
    [["Herders", "7 nearest evaders: success doubles with 3 herders"], ["Evaders", "7 nearest neighbours: looser herd, slower"], ["Range", "Matters most: 0 to 100% success from 1.5 to 3 m"], ["Next", "Topological herders in Gazebo; other values of k"]].forEach(([a, b], i) => {
      click = [1, 2, 2, 3][i];
      T(s, a, .8, 3.45 + i * .68, 1.9, .5, { fontSize: 22, bold: true, color: GOLD });
      T(s, b, 2.7, 3.45 + i * .68, 9.8, .5, { fontSize: 22, color: WHITE });
    });
  });

slide({ title: "References", section: "Sources" }, s => {
  T(s, ["S. Zhang, X. Lei, M. Duan, X. Peng, J. Pan, “A distributed outmost push approach for multirobot herding,” IEEE T-RO, vol. 40, pp. 1706–1723, 2024.",
    "M. Ballerini et al., “Interaction ruling animal collective behavior depends on topological rather than metric distance,” PNAS, vol. 105, no. 4, pp. 1232–1237, 2008.",
    "C. W. Reynolds, “Flocks, herds and schools: A distributed behavioral model,” SIGGRAPH Comput. Graph., vol. 21, no. 4, pp. 25–34, 1987.",
    "D. Strömbom et al., “Solving the shepherding problem,” J. R. Soc. Interface, vol. 11, no. 100, 2014.",
    "J.-M. Lien et al., “Shepherding behaviors with multiple shepherds,” IEEE ICRA, pp. 3402–3407, 2005.",
    "H. Song et al., “Herding by caging,” Auton. Robots, vol. 45, pp. 613–631, 2021."].map((t, i, a) => ({ text: `[${i + 1}]  ${t}`, options: { breakLine: i < a.length - 1, paraSpaceAfter: 12 } })), .6, 1.8, 12.1, 4.8, { fontSize: 18 });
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
