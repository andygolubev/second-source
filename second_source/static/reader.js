"use strict";

const $ = (id) => document.getElementById(id);
const el = (tag, text) =>
  Object.assign(document.createElement(tag), { textContent: text ?? "" });
async function fetchJSON(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}));
    throw new Error(detail.error || "Request failed (" + response.status + ")");
  }
  return response.json();
}

const caseMenu = document.getElementById("case-menu");
const caseLinks = document.getElementById("case-links");
let caseCatalogRequest;

function loadCaseMenu(active) {
  if (!caseCatalogRequest) {
    caseCatalogRequest = fetch("/api/cases", { cache: "no-store" }).then((response) => {
      if (!response.ok) throw new Error("Could not load investigations.");
      return response.json();
    }).catch((error) => {
      caseCatalogRequest = null;
      caseLinks.textContent = "Could not load investigations. Reopen the menu to retry.";
      throw error;
    });
  }
  return caseCatalogRequest.then((catalog) => {
    const groups = new Map();
    for (const item of catalog.cases) {
      if (!groups.has(item.kind)) groups.set(item.kind, []);
      groups.get(item.kind).push(item);
    }
    caseLinks.replaceChildren();
    for (const [kind, items] of groups) {
      const group = document.createElement("section");
      const title = document.createElement("h2");
      title.textContent = kind === "Live" ? "Saved investigations" : kind + " examples";
      group.append(title);
      for (const item of items) {
        const link = document.createElement("a");
        link.href = "/?case=" + encodeURIComponent(item.id);
        link.textContent = item.title;
        if (item.id === active) link.setAttribute("aria-current", "page");
        group.append(link);
      }
      caseLinks.append(group);
    }
    if (!catalog.cases.length) caseLinks.append(el("p", "Your saved investigations will appear here."));
    return catalog;
  });
}

caseMenu.addEventListener("toggle", () => {
  if (caseMenu.open) {
    const active = new URLSearchParams(location.search).get("case");
    loadCaseMenu(active).catch(() => {});
  }
});
document.addEventListener("pointerdown", (event) => {
  if (!caseMenu.contains(event.target)) caseMenu.open = false;
});
caseMenu.addEventListener("focusout", (event) => {
  if (event.relatedTarget && !caseMenu.contains(event.relatedTarget)) caseMenu.open = false;
});
caseMenu.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && caseMenu.open) {
    caseMenu.open = false;
    caseMenu.querySelector("summary").focus();
  }
});

let researchRunning = false;
let requestId;
let researchContext;
const liveEnabled = $("modal").dataset.live === "true";

function openResearch(context = null, question = "") {
  researchRunning = false;
  requestId = Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) =>
    byte.toString(16).padStart(2, "0"),
  ).join("");
  researchContext = context;
  $("dialog-title").textContent = context
    ? "Search for independent evidence"
    : "New investigation";
  $("live-query").value = question;
  $("live-mode").textContent = liveEnabled
    ? "We’ll search the web and check up to five pages, following citations to original sources."
    : "Prepared mode is offline. Configure the two local key files and run make live to search.";
  $("launch").disabled = !liveEnabled;
  $("research-activity").hidden = true;
  $("activity-steps").replaceChildren();
  $("live-status").textContent = "";
  $("modal").showModal();
  $("live-query").focus();
}
function showResearchActivity(steps) {
  const list = $("activity-steps");
  $("research-activity").hidden = !steps.length;
  list.replaceChildren(...steps.map((step) => {
    const row = el("li");
    row.dataset.state = step.state;
    const heading = el("div");
    heading.append(
      el("strong", step.action),
      el("span", { running: "In progress", done: "Done", unresolved: "Unresolved" }[step.state]),
    );
    row.append(heading);
    if (step.detail) row.append(el("small", step.detail));
    if (step.result) row.append(el("small", step.result));
    return row;
  }));
  list.scrollTop = list.scrollHeight;
}
$("new").onclick = () => openResearch();
const readingSearch = $("reading-search");
if (readingSearch) readingSearch.onclick = () => {
  const fields = readingSearch.dataset;
  openResearch(fields.case ? {case: fields.case, claim: fields.claim} : null, fields.question);
};
$("modal").addEventListener("cancel", (event) => {
  if (researchRunning) event.preventDefault();
});
$("live-form").onsubmit = async (e) => {
  e.preventDefault();
  if (researchRunning || !liveEnabled) return;
  researchRunning = true;
  $("launch").disabled = true;
  $("close-research").disabled = true;
  $("live-query").readOnly = true;
  $("live-status").textContent = "Starting investigation…";
  const run = requestId;
  let polling = true;
  let timer;
  let previous = "[]";
  async function pollActivity() {
    try {
      const { activity } = await fetchJSON(`/api/research/${run}/activity`, { cache: "no-store" });
      const snapshot = JSON.stringify(activity);
      if (polling && activity.length && snapshot !== previous) {
        previous = snapshot;
        showResearchActivity(activity);
        const step = activity.at(-1);
        $("live-status").textContent = step.result ? `${step.action} · ${step.result}` : `${step.action}…`;
      }
    } catch {
      // The launch response still supplies the final activity if polling is interrupted.
    } finally {
      if (polling) timer = setTimeout(pollActivity, 650);
    }
  }
  timer = setTimeout(pollActivity, 250);
  try {
    const result = await fetchJSON("/api/research", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        request_id: run,
        question: $("live-query").value,
        ...researchContext,
      }),
    });
    polling = false;
    $("live-status").textContent = "Opening your results…";
    const destination = new URL("/", location.href);
    destination.searchParams.set("case", result.case);
    destination.searchParams.set("claim", result.claim);
    destination.hash = result.status === "Completed" ? "live-map" : "search-history";
    if (destination.search === location.search && destination.pathname === location.pathname) {
      history.replaceState(null, "", destination);
      location.reload();
    } else {
      location.assign(destination);
    }
  } catch (err) {
    $("live-status").textContent = err.message;
  } finally {
    polling = false;
    clearTimeout(timer);
    researchRunning = false;
    $("close-research").disabled = false;
    $("live-query").readOnly = false;
    $("launch").disabled = !liveEnabled;
  }
};

if (new URLSearchParams(location.search).get("new") === "1") {
  const link = new URL(location.href);
  link.searchParams.delete("new");
  history.replaceState(null, "", link);
  openResearch();
}
