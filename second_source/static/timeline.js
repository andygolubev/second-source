"use strict";

const timelineDay = new Intl.DateTimeFormat("en-US", {
  month: "short", day: "numeric", year: "numeric", timeZone: "UTC",
});
function timelineDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (!Number.isFinite(date.valueOf())) return "";
  return date.toISOString().slice(0, 10);
}

// Each item enters the map at one stop. The optional final overview includes
// undated records without placing them on a made-up date.
function timelineGroups(items, when, unit) {
  const groups = new Map();
  for (const item of items) {
    const key = timelineDate(when(item));
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(item);
  }
  const keys = [...groups.keys()].filter(Boolean).sort();
  if (groups.has("")) keys.push("");
  return keys.map((key) => {
    const items = groups.get(key);
    return {
      key, items, label: key ? timelineDay.format(new Date(key)) : "Date unknown",
      caption: key ? items.length + " " + unit + (items.length === 1 ? "" : "s") : items.length + " undated",
    };
  });
}

// Arrow keys move between stops without scrolling the surrounding page.
function mountTimeline(prefix, { steps, initial = steps.length - 1, title, status, cardsForStep, onSelect }) {
  const section = document.getElementById(prefix + "-timeline");
  const track = section.querySelector(".timeline-track");
  const play = section.querySelector(".timeline-play");
  const output = section.querySelector(".timeline-status");
  if (title) section.querySelector("h3").textContent = title;
  let index = initial;
  let timer;
  const buttons = [];
  const contents = [];
  const columns = steps.map((step, i) => {
    const column = document.createElement("section");
    column.className = "timeline-column";
    column.dataset.date = step.key;
    const shade = Math.round(54 + 147 * i / Math.max(1, steps.length - 1));
    column.style.setProperty("--segment", `rgb(${shade} ${shade} ${shade + 2})`);
    column.style.setProperty("--segment-ink", shade < 115 ? "white" : "#222225");
    const above = document.createElement("div");
    const below = document.createElement("div");
    above.className = "time-cards above";
    below.className = "time-cards below";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "timeline-stop";
    btn.id = prefix + "-date-" + i;
    column.setAttribute("aria-labelledby", btn.id);
    btn.append(step.label);
    if (step.caption) {
      const caption = document.createElement("small");
      caption.textContent = step.caption;
      btn.append(caption);
    }
    btn.onclick = () => { stop(); select(i); };
    btn.onkeydown = (event) => {
      const target = { ArrowRight: i + 1, ArrowLeft: i - 1, ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: steps.length - 1 }[event.key];
      if (target === undefined) return;
      event.preventDefault();
      stop();
      select(Math.max(0, Math.min(steps.length - 1, target)));
      buttons[index].focus({ preventScroll: true });
    };
    cardsForStep(step).forEach((card, n) => {
      const side = card.dataset.side || ((i + n) % 2 === 0 ? "above" : "below");
      (side === "above" ? above : below).append(card);
    });
    column.append(btn, above, below);
    buttons.push(btn);
    contents.push([above, below]);
    return column;
  });
  track.replaceChildren(...columns);
  track.style.setProperty("--date-count", Math.max(1, columns.length));
  track.style.setProperty("--date-columns", steps.map((step) => `minmax(var(--min-column), ${step.weight || 1}fr)`).join(" "));
  const viewport = track.parentElement;
  viewport.scrollLeft = 0;
  play.disabled = steps.length < 2;
  function stop() {
    clearInterval(timer);
    timer = null;
    play.textContent = "Replay";
  }
  function select(i, scroll = true) {
    index = i;
    buttons.forEach((btn, j) => {
      btn.setAttribute("aria-pressed", String(j === i));
      btn.classList.toggle("elapsed", j < i);
      for (const lane of contents[j]) lane.hidden = j > i;
    });
    const selected = buttons[i];
    if (scroll && selected && viewport.scrollWidth > viewport.clientWidth) {
      const box = selected.getBoundingClientRect();
      const bounds = viewport.getBoundingClientRect();
      if (box.left < bounds.left) viewport.scrollLeft += box.left - bounds.left;
      else if (box.right > bounds.right) viewport.scrollLeft += box.right - bounds.right;
    }
    output.textContent = status(i);
    onSelect(i);
  }
  play.onclick = () => {
    if (timer) return stop();
    select(0);
    play.textContent = "Pause";
    timer = setInterval(() => {
      select(index + 1);
      if (index === steps.length - 1) stop();
    }, 1200);
  };
  stop();
  select(initial, false);
  return { stop, select, last: steps.length - 1, get index() { return index; } };
}
