"use strict";

const timelineDay = new Intl.DateTimeFormat("en-US", {
  month: "short", day: "numeric", year: "numeric", timeZone: "UTC",
});
const timelineClock = new Intl.DateTimeFormat("en-GB", {
  hour: "2-digit", minute: "2-digit", second: "2-digit", timeZone: "UTC",
});

function timelineDate(value, instant = false) {
  if (!value) return "";
  const date = new Date(value);
  if (!Number.isFinite(date.valueOf())) return "";
  const utc = date.toISOString();
  return instant ? utc : utc.slice(0, 10);
}

// Each item enters the map at one stop. The optional final overview includes
// undated records without placing them on a made-up date.
function timelineGroups(items, when, unit, { instant = false, caption } = {}) {
  const groups = new Map();
  for (const item of items) {
    const key = timelineDate(when(item), instant);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(item);
  }
  const keys = [...groups.keys()].filter(Boolean).sort();
  if (groups.has("")) keys.push("");
  return keys.map((key) => {
    const items = groups.get(key);
    let label = keys.length === 1 ? "Date unknown" : "All " + unit + "s";
    if (key) {
      label = timelineDay.format(new Date(key));
      if (instant) label += " · " + timelineClock.format(new Date(key));
    }
    return {
      key, items, label,
      caption: !key ? items.length + " undated" : caption ? caption(items) : items.length + " " + unit + (items.length === 1 ? "" : "s"),
    };
  });
}

// Arrow keys move between stops without scrolling the surrounding page.
function mountTimeline(prefix, { steps, initial = steps.length - 1, title, status, onSelect }) {
  const section = document.getElementById(prefix + "-timeline");
  const track = section.querySelector(".timeline-track");
  const play = section.querySelector(".timeline-play");
  const output = section.querySelector(".timeline-status");
  if (title) section.querySelector("h3").textContent = title;
  let index = initial;
  let timer;
  const buttons = steps.map((step, i) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "timeline-stop";
    btn.append(step.label);
    if (step.caption) {
      const caption = document.createElement("small");
      caption.textContent = step.caption;
      btn.append(caption);
    }
    btn.onclick = () => { stop(); select(i); };
    btn.onkeydown = (event) => {
      const target = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: steps.length - 1 }[event.key];
      if (target === undefined) return;
      event.preventDefault();
      stop();
      select(Math.max(0, Math.min(steps.length - 1, target)));
      buttons[index].focus({ preventScroll: true });
    };
    return btn;
  });
  track.replaceChildren(...buttons);
  play.disabled = steps.length < 2;
  function stop() {
    clearInterval(timer);
    timer = null;
    play.textContent = "Replay";
  }
  function select(i) {
    index = i;
    buttons.forEach((btn, j) => {
      btn.setAttribute("aria-pressed", String(j === i));
      btn.classList.toggle("elapsed", j < i);
    });
    const selected = buttons[i];
    if (selected && track.clientWidth) {
      if (selected.offsetLeft < track.scrollLeft) track.scrollLeft = selected.offsetLeft;
      else if (selected.offsetLeft + selected.offsetWidth > track.scrollLeft + track.clientWidth)
        track.scrollLeft = selected.offsetLeft + selected.offsetWidth - track.clientWidth;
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
  select(initial);
  return { stop, select, get index() { return index; } };
}
