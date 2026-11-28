"use strict";
const $ = (id) => document.getElementById(id);
const el = (tag, text) =>
  Object.assign(document.createElement(tag), { textContent: text ?? "" });
const option = (value, text) => new Option(text, value);
const button = (text, fn) => {
  const b = el("button", text);
  b.onclick = fn;
  return b;
};
const state = {
  case: new URLSearchParams(location.search).get("case") || "metr",
  claim: "",
  exclude: "",
  selected: "",
  live: false,
  version: 0,
};
let data, byId, researchFromCase, requestId, reviewCandidate;
let researchRunning = false;
async function fetchJSON(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}));
    throw new Error(detail.error || "Request failed (" + response.status + ")");
  }
  return response.json();
}
function report(error) {
  $("notice").textContent = error.message;
  $("notice").hidden = false;
}
const api = (path) => "/api/" + encodeURIComponent(state.case) + "/" + path;
function mark(id) {
  state.selected = id;
  drawMap();
  inspect(id);
}
function group(select, name, choices, key) {
  const g = el("optgroup");
  g.label = name;
  for (const [value, title] of choices)
    g.append(option(JSON.stringify([key, value]), title));
  select.append(g);
}
async function loadCases() {
  const result = await fetchJSON("/api/cases");
  state.live = result.live;
  state.newsCases = new Set(result.cases.filter((c) => c.reader === "news").map((c) => c.id));
  if (!result.cases.some((item) => item.id === state.case)) state.case = "metr";
  $("case").replaceChildren(
    ...result.cases.map((c) => option(c.id, c.kind + " · " + c.title)),
  );
  $("case").value = state.case;
}
async function refresh() {
  const version = ++state.version;
  const params = new URLSearchParams();
  if (state.claim) params.set("claim", state.claim);
  if (state.exclude) {
    const [key, value] = JSON.parse(state.exclude);
    params.set(key, value);
  }
  const next = await fetchJSON(api("view?" + params));
  if (version !== state.version) return;
  data = next;
  state.claim = data.claim.id;
  byId = new Map(data.passages.map((r) => [r.passage.id, r]));
  const liveCase = data.investigation.kind === "Live";
  const plainHeading = liveCase || data.wording.length > 0;
  $("headline").closest(".case-poster").classList.toggle("live-case", plainHeading);
  $("social-example").hidden = state.case === "social";
  $("edition").textContent = data.investigation.kind + " investigation";
  $("case-title").textContent = liveCase ? "" : data.investigation.title;
  $("case-title").hidden = liveCase;
  const uniqueKinds =
    new Set(data.claims.map((c) => c.kind)).size === data.claims.length;
  $("claim").replaceChildren(
    ...data.claims.map((c) => option(c.id, uniqueKinds ? c.kind : c.title)),
  );
  $("claim").value = state.claim;
  const heading = $("headline");
  if (plainHeading) {
    heading.textContent = data.claim.title;
  } else {
    heading.replaceChildren(...data.claim.title.split(/(\d+(?:\.\d+)?%)/g).map((part) =>
      part.endsWith("%") ? el("em", part) : document.createTextNode(part),
    ));
  }
  $("scope").textContent = data.claim.scope;
  $("scope").hidden = liveCase && data.claim.title === data.claim.scope;
  $("metrics").replaceChildren(
    ...[
      ["documents", liveCase ? "Reviewed reporting documents" : "Reporting documents"],
      ["measurements", "Distinct measurements"],
      ["origins", "Verified origins"],
    ].map(([key, title]) => {
      const cell = el("div");
      cell.className = "metric";
      const description = el("div", title);
      if (state.exclude)
        description.append(el("small", "Baseline " + data.before[key]));
      cell.append(el("strong", data.after[key]), description);
      return cell;
    }),
  );
  const ex = $("exclude");
  ex.replaceChildren(option("", "Nothing excluded"));
  group(
    ex,
    "Publisher",
    [...new Set(data.passages.map((r) => r.source.publisher))].map((p) => [
      p,
      p,
    ]),
    "publishers",
  );
  group(
    ex,
    "Document",
    Array.from(
      new Map(
        data.passages.map((r) => [
          r.source.id,
          r.source.publisher + " · " + r.source.title,
        ]),
      ).entries(),
    ),
    "documents",
  );
  group(
    ex,
    "Study",
    data.studies.map((r) => [r.id, r.title]),
    "studies",
  );
  ex.value = state.exclude;
  ex.disabled = false;
  $("restore").hidden = !state.exclude;
  $("export").href = api("export");
  $("path-count").textContent =
    data.paths.length +
    (data.paths.length === 1 ? " path shown" : " paths shown") +
    " / limit 10";
  $("map-note").textContent =
    data.after.origins === 0
      ? "No verified origin found in this investigation."
      : data.frontier.length
        ? "Attribution continues beyond six hops. Counts cover the bounded search."
        : "Select a passage to inspect its wording and attribution.";
  if (data.frontier.length && !data.after.origins)
    $("map-note").textContent += " The six-hop traversal bound was reached.";
  if (liveCase && !data.paths.length && data.candidates.length)
    $("map-note").textContent += " Open Sources to review matched passages.";
  const list = $("path-list");
  list.replaceChildren();
  for (const path of data.paths) {
    const li = el("li");
    for (const id of path.passages)
      li.append(
        button(byId.get(id)?.source.publisher || id, () => mark(id)),
        " → ",
      );
    li.append(path.result + " → " + (path.collection || "Unknown origin"));
    list.append(li);
  }
  if (!byId.has(state.selected))
    state.selected = data.paths[0]?.passages[0] || byId.keys().next().value;
  drawMap();
  inspect(state.selected);
  $("all-passages").replaceChildren(
    ...data.passages.map((r) =>
      button(r.source.publisher, () => mark(r.passage.id)),
    ),
  );
  const issues = $("unresolved");
  issues.replaceChildren();
  if (data.unresolved_paths.length) issues.append(el("h3", "Unresolved evidence paths"));
  for (const path of data.unresolved_paths)
    issues.append(el("p", path.reason + " · " + path.passages.join(" → ")));
  renderSources(liveCase);
  renderWording();
  for (const s of data.related)
    issues.append(el("p", "Related study with different scope · " + s.title));
  $("reason").textContent = data.gap[0]?.reason || "Explore another collection";
  $("question").textContent = data.gap[0]?.search || data.claim.scope;
  const dep = $("dependency");
  dep.replaceChildren();
  group(
    dep,
    "Study",
    data.studies.map((s) => [s.id, s.title]),
    "Study",
  );
  group(
    dep,
    "Evidence origin",
    data.origins.map((s) => [s.id, s.title]),
    "Origin",
  );
  await dependencies();
}
function renderWording() {
  const edges = data.wording;
  $("wording").hidden = !edges.length;
  if (!edges.length) return;
  const branch = $("quote-branches");
  const comparison = $("quote-comparison");
  function show(edge) {
    for (const item of branch.children)
      item.setAttribute("aria-pressed", String(item.dataset.url === edge.repost_url));
    const cards = el("div");
    cards.className = "quote-cards";
    for (const [label, author, url, date, text, phrase, context] of [
      ["Quoted post", edge.author, edge.original_url, edge.original_date, edge.before, edge.before_phrase, edge.context],
      ["Quote-post", edge.writer, edge.repost_url, edge.published.slice(0, 10), edge.after, edge.after_phrase],
    ]) {
      const card = el("div");
      card.append(el("small", label + " · " + date));
      if (context) card.append(el("p", "Earlier in the post: “" + context + "”"));
      const quote = el("blockquote");
      const start = text.indexOf(phrase);
      quote.append("“" + text.slice(0, start), el("mark", phrase), text.slice(start + phrase.length) + "”");
      card.append(quote, sourceLink(url, author + " ↗"));
      cards.append(card);
    }
    comparison.replaceChildren(cards, el("strong", edge.change), el("p", edge.note));
  }
  branch.replaceChildren(...edges.map((edge) => {
    const item = button(edge.author + " → " + edge.writer, () => {
      show(edge);
      if (state.claim !== edge.claim) {
        state.claim = edge.claim;
        state.exclude = "";
        refresh().catch(report);
      }
    });
    item.dataset.url = edge.repost_url;
    return item;
  }));
  show(edges.find((edge) => edge.claim === state.claim) || edges[0]);
}
function renderSources(liveCase) {
  $("sources").hidden = !liveCase;
  const jump = $("source-jump");
  jump.hidden = !liveCase;
  if (!liveCase) return;

  const list = $("source-list");
  const runs = data.runs || [];
  const count = data.leads.length;
  const pending = data.candidates.length;
  jump.textContent = `${count} ${count === 1 ? "source" : "sources"} found` +
    (pending ? ` · ${pending} ${pending === 1 ? "passage" : "passages"} to review` : "") + " ↓";
  $("source-count").textContent = `${count} ${count === 1 ? "page" : "pages"} found`;
  $("source-note").textContent = count
    ? "Open a source to read the page, or expand its matched passages to review the attribution."
    : runs.length
      ? "No source pages are available. See search history for the outcome."
      : "Run a search to discover source pages.";
  $("search-history").hidden = !runs.length;
  $("search-history").open = !count;
  $("search-runs").replaceChildren(...runs.map((run) => el("li", `${run.status} · ${run.question}`)));

  const editions = new Map();
  for (const { doc } of data.leads) {
    if (doc.content_group) editions.set(doc.content_group, (editions.get(doc.content_group) || 0) + 1);
  }
  list.replaceChildren(...data.leads.map(({ doc }) => {
    const row = el("li");
    const title = el("h3");
    title.append(sourceLink(doc.url, `${doc.title} ↗`));
    const status = el("span", doc.status);
    status.className = "source-status";
    const meta = el("div");
    meta.className = "source-meta";
    meta.append(el("span", doc.publisher), status);
    row.append(title, meta);
    if (editions.get(doc.content_group) > 1) row.append(el("small", "Retrieved text matches another source"));
    const candidates = data.candidates.filter(({ passage }) => passage.document === doc.id);
    if (candidates.length) {
      const details = el("details");
      details.append(el("summary", `${candidates.length} matched ${candidates.length === 1 ? "passage" : "passages"}`));
      for (const { passage: p } of candidates) {
        const block = el("article");
        block.append(
          el("h4", p.proposed_claim),
          el("blockquote", `“${p.text}”`),
          el("p", `${p.kind} · ${p.scope} · ${p.why}`),
        );
        if (state.live) block.append(button("Review attribution", () => openReview(p)));
        details.append(block);
      }
      row.append(details);
    }
    return row;
  }));
}
function sourceLink(url, title) {
  const a = el("a", title);
  if (/^https?:\/\//i.test(url)) {
    a.href = url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
  }
  return a;
}
function inspect(id) {
  $("inspection-kind").textContent = "Passage inspector";
  const area = $("inspection");
  area.replaceChildren();
  const r = byId.get(id);
  if (!r) {
    area.append(el("p", "Choose a reporting passage when one is available."));
    return;
  }
  area.append(
    el("h2", r.source.publisher),
    el("small", r.source.date || ""),
    el("blockquote", "“" + r.passage.text + "”"),
    el("p", r.passage.why),
    sourceLink(r.source.url, r.source.title + " ↗"),
    el("br"),
    button("Set aside this document", () => setAside("documents", r.source.id)),
  );
}
function setAside(key, value) {
  state.exclude = JSON.stringify([key, value]);
  refresh().catch(report);
}
function svg(tag, attrs, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, v] of Object.entries(attrs)) node.setAttribute(key, v);
  if (text != null) node.textContent = text;
  return node;
}
function drawMap() {
  const graph = $("network");
  graph.replaceChildren();
  if (!data.paths.length) {
    graph.style.minWidth = "0";
    graph.setAttribute("viewBox", "0 0 600 85");
    graph.append(
      svg("text", { x: 24, y: 45, class: "coltitle" }, "NO SURVIVING PATHS"),
    );
    return;
  }
  const longest = Math.max(...data.paths.map((p) => p.passages.length));
  const layers = Array.from({ length: longest + 2 }, () => new Map()),
    edges = new Map();
  for (const p of data.paths) {
    const nodes = p.passages.map((id, i) => ({
      id: "p:" + id,
      label: byId.get(id)?.source.publisher || id,
      layer: longest - p.passages.length + i,
      fn: () => mark(id),
      selected: id === state.selected,
    }));
    nodes.push(
      {
        id: "m:" + p.measurement,
        label: p.result,
        layer: longest,
        fn: () => detail(p.result, p.study, "Measurement"),
      },
      {
        id: "o:" + p.origin,
        label: p.collection || "Unknown origin",
        layer: longest + 1,
        fn: () =>
          detail(
            p.collection || "Unknown origin",
            data.origins.find((o) => o.id === p.origin)?.detail ||
              "Collection supporting this result.",
            "Evidence origin",
          ),
      },
    );
    nodes.forEach((n, i) => {
      n.key = n.layer + "/" + n.id;
      layers[n.layer].set(n.key, n);
      if (i)
        edges.set(nodes[i - 1].key + "|" + n.key, [nodes[i - 1].key, n.key]);
    });
  }
  const width = 182,
    height = Math.max(166, ...layers.map((l) => l.size * 56 + 46));
  graph.setAttribute("viewBox", "0 0 " + layers.length * width + " " + height);
  graph.style.minWidth = layers.length * 155 + "px";
  const coords = new Map();
  layers.forEach((layer, col) => {
    graph.append(
      svg(
        "text",
        { x: col * width + 15, y: 22, class: "coltitle" },
        col === longest + 1
          ? "ORIGIN"
          : col === longest
            ? "MEASUREMENT"
            : col === 0
              ? "REPORTING"
              : "ATTRIBUTION",
      ),
    );
    [...layer.values()].forEach((n, i) =>
      coords.set(n.key, {
        x: col * width + 10,
        y: 31 + ((i + 0.5) * (height - 34)) / layer.size,
        n,
      }),
    );
  });
  for (const [a, b] of edges.values()) {
    const from = coords.get(a),
      to = coords.get(b),
      x = from.x + 151;
    graph.append(
      svg("path", {
        class: "edge",
        d:
          "M " +
          x +
          " " +
          from.y +
          " C " +
          (x + 19) +
          " " +
          from.y +
          " " +
          (to.x - 19) +
          " " +
          to.y +
          " " +
          to.x +
          " " +
          to.y,
      }),
    );
  }
  for (const { x, y, n } of coords.values()) {
    const g = svg("g", {
      class:
        "graphnode" +
        (n.selected ? " selected" : "") +
        (n.layer > longest
          ? " terminal"
          : n.layer === longest
            ? " measurement"
            : ""),
      tabindex: 0,
      role: "button",
      "aria-label": n.label,
    });
    g.append(
      svg("title", {}, n.label),
      svg("rect", { x, y: y - 19, width: 151, height: 38, rx: 1 }),
    );
    const words = n.label.split(" ");
    let first = "";
    while (words.length && (first + " " + words[0]).trim().length <= 21)
      first = (first + " " + words.shift()).trim();
    const rest = words.join(" ");
    g.append(svg("text", { x: x + 8, y: y + (rest ? -2 : 4) }, first));
    if (rest)
      g.append(
        svg(
          "text",
          { x: x + 8, y: y + 12 },
          rest.length > 22 ? rest.slice(0, 21) + "…" : rest,
        ),
      );
    g.dataset.key = n.key;
    g.setAttribute("aria-pressed", String(Boolean(n.selected)));
    g.onclick = () => {
      n.fn();
      for (const item of graph.querySelectorAll(".graphnode")) {
        const active = item.dataset.key === n.key;
        item.classList.toggle("selected", active);
        item.setAttribute("aria-pressed", String(active));
      }
    };
    g.onkeydown = (e) => {
      if (["Enter", " "].includes(e.key)) {
        e.preventDefault();
        g.onclick();
        Array.from(graph.querySelectorAll("[role=button]"))
          .find((item) => item.dataset.key === n.key)
          ?.focus({ preventScroll: true });
      }
    };
    graph.append(g);
  }
}
function detail(title, body, kind = "Passage inspector") {
  $("inspection-kind").textContent = kind;
  $("inspection").replaceChildren(el("h2", title), el("p", body));
}
async function dependencies() {
  const selected = $("dependency").value,
    version = state.version;
  $("affected").replaceChildren();
  if (!selected) return;
  const [label, target] = JSON.parse(selected);
  const result = await fetchJSON(
    api("dependencies?" + new URLSearchParams({ label, target })),
  );
  if (version !== state.version || selected !== $("dependency").value) return;
  $("affected").replaceChildren(
    ...result.map((r) =>
      el(
        "li",
        r.title +
          " " +
          r.before +
          " → " +
          r.after +
          " verified origins. " +
          (r.after ? "Retains support." : "Loses all verified support."),
      ),
    ),
  );
}
async function chooseCase(id) {
  if (state.newsCases.has(id)) {
    location.assign("/?case=" + encodeURIComponent(id));
    return;
  }
  state.case = id;
  history.replaceState(null, "", "?case=" + encodeURIComponent(id));
  state.claim = "";
  state.exclude = "";
  state.selected = "";
  $("matches").replaceChildren();
  return refresh();
}
$("case").onchange = (e) => chooseCase(e.target.value).catch(report);
$("claim").onchange = (e) => {
  state.claim = e.target.value;
  state.exclude = "";
  refresh().catch(report);
};
$("exclude").onchange = (e) => {
  state.exclude = e.target.value;
  refresh().catch(report);
};
$("restore").onclick = () => {
  state.exclude = "";
  refresh().catch(report);
};
$("dependency").onchange = () => dependencies().catch(report);
$("lookup").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const matches = await fetchJSON(
      api("search?" + new URLSearchParams({ q: $("term").value })),
    );
    $("matches").replaceChildren(
      ...matches.map((m) => {
        const li = el("li");
        li.append(
          button(m.publisher + " · " + m.text, async () => {
            state.claim = m.claim;
            state.selected = m.id;
            await refresh();
            if (!byId.has(m.id)) detail("Candidate passage", m.text);
            $("inspector").scrollIntoView({ block: "center" });
          }),
        );
        return li;
      }),
    );
    if (!matches.length) $("matches").append(el("li", "No matching passages."));
  } catch (err) {
    report(err);
  }
};
function openResearch(extend) {
  researchRunning = false;
  requestId = Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) =>
    byte.toString(16).padStart(2, "0"),
  ).join("");
  researchFromCase = extend;
  $("dialog-title").textContent = extend
    ? "Search for independent evidence"
    : "Start a live investigation";
  $("live-query").value = extend ? $("question").textContent : "";
  $("live-mode").textContent = state.live
    ? "Launch uses Tavily and Nebius. Each matched quotation enters review."
    : "Prepared mode is offline. Configure the two local key files and run make live to search.";
  $("launch").disabled = !state.live;
  $("live-form").hidden = false;
  $("research-activity").hidden = true;
  $("activity-steps").replaceChildren();
  $("view-investigation").hidden = true;
  $("live-status").textContent = "";
  $("modal").showModal();
}
function showResearchActivity(steps) {
  const list = $("activity-steps");
  $("research-activity").hidden = !steps.length;
  list.replaceChildren(...steps.map((step) => {
    const row = el("li");
    row.dataset.state = step.state;
    const heading = el("div");
    heading.append(
      el("strong", `${step.service} · ${step.action}`),
      el("span", { running: "In progress", done: "Done", unresolved: "Unresolved" }[step.state]),
    );
    row.append(heading);
    if (step.detail) row.append(el("small", step.detail));
    if (step.result) row.append(el("small", step.result));
    return row;
  }));
  list.scrollTop = list.scrollHeight;
}
$("research").onclick = () => openResearch(true);
$("new").onclick = () => openResearch(false);
$("modal").addEventListener("cancel", (event) => {
  if (researchRunning) event.preventDefault();
});
$("view-investigation").onclick = () => {
  $("modal").close();
  $("headline").focus();
};
$("live-form").onsubmit = async (e) => {
  e.preventDefault();
  if (researchRunning || !state.live) return;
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
        const label = `${step.service} · ${step.action}`;
        $("live-status").textContent = step.result ? `${label} · ${step.result}` : `${label}…`;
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
        ...(researchFromCase ? { case: state.case, claim: state.claim } : {}),
      }),
    });
    polling = false;
    showResearchActivity(result.activity);
    $("live-status").textContent = result.status;
    state.case = result.case;
    history.replaceState(null, "", "?case=" + encodeURIComponent(result.case));
    await loadCases();
    state.claim = result.claim;
    state.exclude = "";
    state.selected = "";
    await refresh();
    $("live-form").hidden = true;
    $("view-investigation").hidden = false;
    $("view-investigation").focus();
  } catch (err) {
    $("live-status").textContent = err.message;
  } finally {
    polling = false;
    clearTimeout(timer);
    researchRunning = false;
    $("close-research").disabled = false;
    $("live-query").readOnly = false;
    $("launch").disabled = !state.live;
  }
};
function openReview(p) {
  reviewCandidate = p;
  $("review-form").reset();
  $("review-context").textContent =
    data.claim.title +
    " " +
    data.claim.scope +
    " · " +
    p.publisher +
    " · “" +
    p.text +
    "”";
  $("review-mode").replaceChildren(
    ...data.passages.map((r) =>
      option(
        "via:" + r.passage.id,
        "Attributed to " + r.source.publisher + " · " + r.passage.text,
      ),
    ),
    ...data.measurements.map((m) => option(m.id, m.title)),
    option("", "Identify an analysis and its collection"),
  );
  $("study-names").replaceChildren(
    ...data.studies.map((s) => option(s.title, s.title)),
  );
  $("collection-names").replaceChildren(
    ...data.origins.map((s) => option(s.title, s.title)),
  );
  $("analysis-fields").hidden = Boolean($("review-mode").value);
  $("review-status").textContent = "";
  $("review-dialog").showModal();
}
$("review-mode").onchange = () => {
  $("analysis-fields").hidden = Boolean($("review-mode").value);
};
$("review-form").onsubmit = async (e) => {
  e.preventDefault();
  const existing = $("review-mode").value;
  const body = {
    claim: state.claim,
    passage: reviewCandidate.id,
    reason: $("rationale").value,
    mode: existing.startsWith("via:")
      ? "passage"
      : existing
        ? "existing"
        : "analysis",
    ...(existing.startsWith("via:")
      ? { via: existing.slice(4) }
      : { measurement: existing || $("result-name").value }),
    study: $("study-name").value,
    collection: $("collection-name").value,
    separate: $("separate").checked,
  };
  try {
    await fetchJSON(api("review"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    $("review-dialog").close();
    await refresh();
  } catch (err) {
    $("review-status").textContent = err.message;
  }
};
loadCases().then(refresh).then(() => {
  const url = new URL(location.href);
  if (url.searchParams.get("new") === "1") {
    openResearch(false);
    url.searchParams.delete("new");
    history.replaceState(null, "", url);
  }
}).catch(report);
