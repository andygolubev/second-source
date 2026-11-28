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
const groups = new Map();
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
let active;
let timer;

function stop() {
  clearInterval(timer);
  timer = null;
  get("play").textContent = "▶ Replay";
}
function remember() {
  const link = new URL(location.href);
  link.searchParams.set("case", investigation.id);
  link.searchParams.set("source", pinned);
  link.searchParams.set("day", day);
  history.replaceState(null, "", link);
}
function pin(id, scroll = false) {
  stop();
  pinned = id;
  get("tip").hidden = true;
  inspect(id);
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
  const host = get("chart").getBoundingClientRect();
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
  button.setAttribute("aria-label", source.pub + ", " + source.label);
  button.setAttribute("aria-controls", "inspector");
  if (!copy) {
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
function render() {
  buttons.clear();
  groups.clear();
  get("tip").hidden = true;
  const snapshot = snapshots[day];
  const visible = nodes.filter((node) => node.day <= day);
  if (!visible.some((node) => node.id === pinned)) pinned = visible[0].id;
  const reports = visible.filter((node) => node.kind === "report");
  reports.sort(
    (a, b) =>
      Number(b.id === investigation.lead) - Number(a.id === investigation.lead),
  );
  get("tweets").replaceChildren(
    ...visible.filter((node) => node.kind === "tweet").map(sourceButton),
  );
  get("reports").replaceChildren(...reports.map(sourceButton));
  const editions = get("editions");
  editions.replaceChildren();
  for (const group of snapshot.groups) {
    const panel = make("div", "", "edition-group");
    const report = sources.get(group.report);
    panel.append(
      make(
        "div",
        group.copies +
          (group.copies === 1 ? " site carries" : " sites carry") +
          " one " +
          report.pub +
          " story",
        "copy-heading",
      ),
    );
    const chips = make("div", "", "chips");
    const records = group.editions
      .map((id) => sources.get(id))
      .sort((a, b) => a.pub.localeCompare(b.pub));
    chips.append(...records.map(sourceButton));
    panel.append(chips);
    editions.append(panel);
    groups.set(group.report, panel);
  }
  editions.hidden = !snapshot.groups.length;
  get("waiting").hidden = !editions.hidden;
  get("waiting").textContent =
    "No copies in this sample by " + formatDay(day) + ".";
  get("stats").textContent = [
    [snapshot.posts, "post", "posts"],
    [snapshot.reports, "newsroom story", "newsroom stories"],
    [snapshot.copies, "copy", "copies"],
  ]
    .map(([n, one, many]) => n + " " + (n === 1 ? one : many))
    .join(" · ");
  get("status").textContent =
    snapshot.total + " of " + snapshots[lastDay].total + " sources";
  for (const button of get("days").children)
    button.setAttribute("aria-pressed", String(button.dataset.day === day));
  inspect(pinned);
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
  draw();
}
function draw() {
  const host = get("chart").getBoundingClientRect();
  const lines = get("lines");
  lines.replaceChildren();
  const vertical = innerWidth <= 560;
  const trail = new Set(traces[active].flat());
  function connect(from, to, selected) {
    const a = from.getBoundingClientRect(),
      b = to.getBoundingClientRect();
    const x1 = (vertical ? a.left + a.width / 2 : a.right) - host.left;
    const y1 = (vertical ? a.bottom : a.top + a.height / 2) - host.top;
    const x2 = (vertical ? b.left + b.width / 2 : b.left) - host.left;
    const y2 = (vertical ? b.top : b.top + b.height / 2) - host.top;
    const mx = (x1 + x2) / 2,
      my = (y1 + y2) / 2;
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute(
      "d",
      vertical
        ? `M ${x1} ${y1} C ${x1} ${my} ${x2} ${my} ${x2} ${y2}`
        : `M ${x1} ${y1} C ${mx} ${y1} ${mx} ${y2} ${x2} ${y2}`,
    );
    path.setAttribute("fill", "none");
    path.setAttribute("stroke", selected ? "#8a3157" : "#799180");
    path.setAttribute("stroke-width", selected ? "2.8" : "1.3");
    lines.append(path);
  }
  const links = edges.filter(
    (e) =>
      e.kind === "CITES_POST" && buttons.has(e.child) && buttons.has(e.parent),
  );
  links.sort((a, b) => Number(trail.has(a.child)) - Number(trail.has(b.child)));
  for (const e of links)
    connect(
      buttons.get(e.parent),
      buttons.get(e.child),
      trail.has(e.parent) && trail.has(e.child),
    );
  for (const [report, group] of groups)
    connect(
      buttons.get(report),
      group,
      sources.get(active).kind === "copy" && trail.has(report),
    );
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
for (const d of days) {
  const button = make("button", formatDay(d), "day");
  button.dataset.day = d;
  button.onclick = () => {
    stop();
    showDay(d);
  };
  get("days").append(button);
}
get("play").onclick = () => {
  if (timer) {
    stop();
    return;
  }
  let index = 0;
  showDay(days[index++]);
  if (index === days.length) return;
  get("play").textContent = "Ⅱ Pause";
  timer = setInterval(() => {
    showDay(days[index++]);
    if (index === days.length) stop();
  }, 1200);
};
render();
new ResizeObserver(draw).observe(get("chart"));
