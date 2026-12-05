"use strict";
const get = (id) => document.getElementById(id);
const map = JSON.parse(get("data").textContent);
const { investigation, nodes, edges, snapshots, traces } = map;
const sources = new Map(nodes.map((node) => [node.id, node]));
const days = Object.keys(snapshots).sort();
const lastDay = days.at(-1);
const types = {
  tweet: "Twitter / X post",
  report: "Newsroom story",
  copy: "Republished story",
};
const buttons = new Map();
const homes = new Map();
const branches = new Map();
const dayLabels = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  timeZone: "UTC",
});
const fullDates = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  year: "numeric",
  timeZone: "UTC",
});
const formatDay = (value, format = dayLabels) =>
  format.format(new Date(value + "T12:00:00Z"));
const make = (tag, text, cls) => {
  const el = document.createElement(tag);
  el.textContent = text;
  if (cls) el.className = cls;
  return el;
};
const url = new URL(location.href);
let day = days.includes(url.searchParams.get("day"))
  ? url.searchParams.get("day")
  : lastDay;
let pinned = url.searchParams.get("source") || investigation.selected;
let grouped = url.searchParams.get("grouped") === "1";
const initiallyExpanded = new Set(url.searchParams.getAll("editions"));
let active;
let newsTimeline;

function stop() {
  newsTimeline?.stop();
}
function remember() {
  const link = new URL(location.href);
  link.searchParams.set("case", investigation.id);
  link.searchParams.set("source", pinned);
  link.searchParams.set("day", day);
  if (grouped) link.searchParams.set("grouped", "1");
  else link.searchParams.delete("grouped");
  link.searchParams.delete("editions");
  if (grouped) for (const [id, branch] of branches) {
    if (branch.details.open && !branch.details.hidden) link.searchParams.append("editions", id);
  }
  history.replaceState(null, "", link);
}
function pin(id, scroll = false) {
  stop();
  pinned = id;
  get("tip").hidden = true;
  inspect(id);
  renderNote();
  remember();
  if (scroll && innerWidth <= 800)
    get("inspector").scrollIntoView({ block: "nearest" });
}
function restore() {
  get("tip").hidden = true;
  if (active !== pinned && buttons.has(pinned)) inspect(pinned);
}
function peek(source, button) {
  inspect(source.id);
  const tip = get("tip");
  tip.textContent = "“" + source.excerpt + "”";
  tip.hidden = false;
  const box = button.getBoundingClientRect();
  const parent = tip.offsetParent;
  if (!parent) {
    tip.hidden = true;
    return;
  }
  const host = parent.getBoundingClientRect();
  tip.style.left =
    Math.max(
      5,
      Math.min(box.left - host.left, host.width - tip.offsetWidth - 5),
    ) + "px";
  tip.style.top =
    (box.top - host.top > tip.offsetHeight + 10
      ? box.top - host.top - tip.offsetHeight - 6
      : box.bottom - host.top + 4) + "px";
}
function sourceButton(source) {
  const copy = source.kind === "copy";
  const button = make("button", copy ? source.pub : "", copy ? "copy" : "node");
  button.type = "button";
  button.setAttribute("aria-label", source.pub + ", " + source.label + ", " + formatDay(source.day, fullDates));
  button.setAttribute("aria-controls", "inspector");
  button.dataset.kind = source.kind;
  button.dataset.source = source.id;
  if (copy) {
    const date = make("small", formatDay(source.day), "edition-date");
    button.append(date);
  }
  if (!copy) {
    button.append(make("span", types[source.kind], "kind"));
    const tweet = source.kind === "tweet";
    button.append(
      make("strong", tweet ? source.label : source.pub),
      make("small", tweet ? source.pub : source.label),
    );
  }
  button.onpointerenter = (event) => {
    if (event.pointerType === "mouse") peek(source, button);
  };
  button.onpointerleave = restore;
  button.onfocus = () => peek(source, button);
  button.onblur = restore;
  button.onkeydown = (event) => {
    if (event.key === "Escape") restore();
  };
  button.onclick = (event) => pin(source.id, event.detail > 0);
  buttons.set(source.id, button);
  return button;
}
function cardsForDay(step) {
  const records = nodes.filter((node) => node.day === step.key);
  const hasEditions = records.some((node) => node.kind === "copy");
  const cards = records.filter((node) => node.kind !== "copy").map((node) => {
    const card = sourceButton(node);
    let item = card;
    if (snapshots[lastDay].groups.some(g => g.report === node.id)) {
      item = make("div", "", "report-branch");
      const details = make("details", "", "credited-editions");
      const summary = make("summary", "");
      const list = make("div", "", "folded-list");
      details.append(summary, list);
      details.open = initiallyExpanded.has(node.id);
      details.hidden = true;
      details.ontoggle = () => { if (grouped) remember(); };
      branches.set(node.id, {details, summary, list});
      item.append(card, details);
    }
    if (hasEditions) item.dataset.side = "above";
    return item;
  });
  for (const group of snapshots[step.key].groups) {
    // The database groups editions by credited story. Split those groups by
    // the edition's own publication day before placing them on the board.
    const editions = group.editions.map((id) => sources.get(id))
      .filter((node) => node.day === step.key)
      .sort((a, b) => a.pub.localeCompare(b.pub));
    if (!editions.length) continue;
    const panel = make("div", "", "edition-group");
    const credit = sources.get(group.report).pub;
    panel.append(make("div", editions.length + (editions.length === 1 ? " site carried " : " sites carried ") + credit + "’s story", "copy-heading"));
    const chips = make("div", "", "chips");
    for (const edition of editions) {
      homes.set(edition.id, chips);
      chips.append(sourceButton(edition));
    }
    panel.append(chips);
    panel.dataset.side = "below";
    cards.push(panel);
  }
  return cards;
}
function render() {
  get("tip").hidden = true;
  const snapshot = snapshots[day];
  const visible = nodes.filter((node) => node.day <= day);
  if (!visible.some((node) => node.id === pinned)) pinned = visible[0].id;
  const group = snapshot.groups.length === 1 ? snapshot.groups[0] : null;
  get("map-guide").textContent = group
    ? `${group.copies} ${group.copies === 1 ? "site carries" : "sites carry"} the same ${sources.get(group.report).pub} story. Select a site to see its source.`
    : "Select a source to read its words, or choose a date to follow the reporting.";
  get("stats").textContent = [
    [snapshot.posts, "post", "posts"],
    [snapshot.reports, "newsroom story", "newsroom stories"],
    [snapshot.copies, "copy", "copies"],
  ]
    .map(([n, one, many]) => n + " " + (n === 1 ? one : many))
    .join(" · ");
  layoutEditions(snapshot);
  inspect(pinned);
  renderNote();
}

function layoutEditions(snapshot) {
  get("group-editions").disabled = !snapshots[lastDay]?.copies;
  get("group-editions").setAttribute("aria-pressed", String(grouped));
  for (const [id, home] of homes) {
    const button = buttons.get(id);
    if (button.parentNode !== home) home.append(button);
    home.parentElement.hidden = grouped;
  }
  for (const branch of branches.values()) branch.details.hidden = true;
  if (grouped) {
    for (const group of snapshot.groups) {
      const branch = branches.get(group.report);
      branch.details.hidden = false;
      branch.summary.textContent = group.copies + (group.copies === 1 ? " credited edition" : " credited editions");
      const editions = group.editions.map(id => sources.get(id))
        .sort((a, b) => a.day.localeCompare(b.day) || a.pub.localeCompare(b.pub));
      branch.list.append(...editions.map(s => buttons.get(s.id)));
    }
  }
  get("edition-status").textContent = grouped
    ? (snapshot.copies ? "Editions are folded under their credited reports." : "No credited editions published by this date.")
    : "Each edition appears on its publication date.";
}

get("group-editions").onclick = () => {
  stop();
  const motion = !grouped && !matchMedia("(prefers-reduced-motion: reduce)").matches;
  const flights = [];
  if (motion) {
    for (const group of snapshots[day].groups) {
      for (const id of group.editions) {
        const chip = buttons.get(id);
        const box = chip.getBoundingClientRect();
        if (box.width && box.bottom > 0 && box.top < innerHeight && box.right > 0 && box.left < innerWidth)
          flights.push({box, target: buttons.get(group.report), label: sources.get(id).pub});
      }
    }
  }
  grouped = !grouped;
  layoutEditions(snapshots[day]);
  remember();
  for (const {box, target, label} of flights.slice(0, 8)) {
    const end = target.getBoundingClientRect();
    const ghost = make("span", label, "edition-flight");
    ghost.setAttribute("aria-hidden", "true");
    Object.assign(ghost.style, {left: box.left + "px", top: box.top + "px"});
    document.body.append(ghost);
    const animation = ghost.animate([
      {transform: "translate(0, 0)", opacity: .8},
      {transform: `translate(${end.left - box.left}px,${end.top - box.top}px) scale(.4)`, opacity: 0},
    ], {duration: 340, easing: "ease-in"});
    animation.onfinish = animation.oncancel = () => ghost.remove();
  }
};

function renderNote() {
  const s = sources.get(pinned);
  const snapshot = snapshots[day];
  const credit = snapshot.groups.find(g => g.editions.includes(pinned));
  let sentence = s.note;
  if (credit) sentence = s.pub + " carries the story credited to " + sources.get(credit.report).pub + ".";
  const units = (n, one, many = one + "s") => n + " " + (n === 1 ? one : many);
  showEvidenceNote(get("result-note"), {
    claim: investigation.title, sentence, selection: "Published through " + formatDay(day, fullDates),
    citation: {id: s.id, quote: s.excerpt, source: s.pub, url: s.url},
    coverage: [units(snapshot.total, "source record"), units(snapshot.posts, "original post"),
      units(snapshot.reporters, "reporting source"), units(snapshot.copies, "credited edition")].join(" · ") + ".",
    limitation: "This map traces the publications and credits in this sample. It does not establish independent measurements or total reach.",
  }, id => {
    pin(id);
    get("inspector").focus({preventScroll:true});
    get("inspector").scrollIntoView({block:"nearest"});
  });
}
function inspect(id) {
  active = id;
  const source = sources.get(id);
  const route = new Set(traces[id].flat());
  for (const [nodeId, button] of buttons) {
    button.classList.toggle("on", nodeId === id);
    button.classList.toggle("traced", nodeId !== id && route.has(nodeId));
    button.setAttribute("aria-pressed", String(nodeId === pinned));
  }
  get("pill").textContent = types[source.kind];
  get("name").textContent = source.pub;
  get("date").textContent = formatDay(source.day, fullDates);
  get("quote").textContent = "“" + source.excerpt + "”";
  get("note").textContent = source.note;
  get("source").href = source.url;
  get("source").textContent =
    source.kind === "tweet" ? "Open post on X" : "Read on " + source.pub;
  get("basis").textContent = source.proof;
  const parents = get("parents");
  parents.replaceChildren();
  for (const edge of edges.filter((edge) => edge.child === id)) {
    const parent = sources.get(edge.parent);
    const button = make(
      "button",
      source.kind === "copy" ? "Inspect " + parent.pub : parent.label,
      "back",
    );
    button.onclick = () => {
      pin(parent.id);
      buttons.get(parent.id).focus({ preventScroll: true });
      get("tip").hidden = true;
    };
    parents.append(button);
    if (edge.proof !== source.proof)
      parents.append(make("div", edge.proof, "edge-evidence"));
  }
}
function showDay(value) {
  day = value;
  pinned =
    day === lastDay
      ? investigation.selected
      : nodes.find((n) => n.day === day).id;
  render();
  remember();
}
newsTimeline = mountTimeline("news", {
  steps: days.map((d) => ({
    key: d, label: formatDay(d), caption: d.slice(0, 4),
    weight: nodes.some((node) => node.day === d && node.kind === "copy") ? 1.8 : 1,
  })),
  cardsForStep: cardsForDay,
  initial: days.indexOf(day),
  status: (i) => i < 0 ? "No sources published yet" : snapshots[days[i]].total + " of " + snapshots[lastDay].total + " sources published",
  onSelect: (i) => {
    if (i < 0) {
      get("inspector").hidden = true;
      get("group-editions").disabled = true;
      showEvidenceNote(get("result-note"), {claim:investigation.title, sentence:"No sources have been recorded in this map.",
        coverage:"0 reporting sources.", limitation:"No verified origin found in this investigation."});
      return;
    }
    if (newsTimeline) showDay(days[i]);
    else render(); // Preserve the pinned source when opening a shared URL.
  },
});
