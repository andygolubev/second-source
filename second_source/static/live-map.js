"use strict";

let closeLiveMap = () => {};
let lastReading = {};
let openLivePassage;

function renderLiveMap(investigation) {
  closeLiveMap();
  openLivePassage = null;
  closeLiveMap = () => {};
  const map = investigation.source_map;
  $("live-map").hidden = !map;
  if (!map) return;

  const hits = new Map();
  for (const hit of map.discoveries) {
    if (!hits.has(hit.document)) hits.set(hit.document, []);
    hits.get(hit.document).push(hit);
  }
  const firstFound = (doc) =>
    hits.get(doc.id)?.[0]?.found || doc.retrieved || "";
  const pages = investigation.leads
    .map(({ doc }) => doc)
    .sort(
      (a, b) =>
        firstFound(a).localeCompare(firstFound(b)) || a.id.localeCompare(b.id),
    );
  const passages = new Map(
    [...investigation.passages, ...investigation.candidates].map(
      ({ passage }) => [passage.id, passage],
    ),
  );
  const matches = new Map(pages.map((doc) => [doc.id, []]));
  for (const match of map.matches) {
    const passage = passages.get(match.passage);
    if (passage)
      matches
        .get(match.document)
        ?.push({ passage, pending: match.relation === "CANDIDATE_FOR" });
  }

  const number = (n, word) => n + " " + word + (n === 1 ? "" : "s");
  const total = $("live-totals");
  total.replaceChildren(
    el("strong", number(pages.length, "page") + " found"),
    el("span", number(map.matches.length, "matching passage")),
  );
  const origins = investigation.after.origins;
  $("live-status-label").textContent = state.exclude
    ? "Evidence with exclusion applied"
    : "Evidence behind the claim";
  $("live-origin").textContent = origins
    ? number(origins, "verified origin") +
      (origins === 1 ? " supports" : " support") +
      " this claim."
    : "No verified origin found in this investigation.";
  $("live-finding").dataset.verified = String(origins > 0);
  const runs = investigation.runs;
  $("search-history").hidden = !runs.length;
  $("search-runs").replaceChildren(
    ...runs.map((run) => {
      const row = el("li");
      row.append(el("strong", run.status), el("span", run.question));
      return row;
    }),
  );
  $("live-map-layout").hidden = !pages.length;
  $("live-map-empty").hidden = !!pages.length;
  $("live-map-empty").textContent = runs.length
    ? "This search returned no pages. Check its outcome in Search history or try another search."
    : "Search for evidence to add the first page to this map.";
  if (!pages.length) return;

  const key = investigation.investigation.id + "/" + investigation.claim.id;
  if (lastReading.key !== key) lastReading = { key };
  const publisher = (doc) =>
    (doc.publisher || new URL(doc.url).hostname).replace(/^www\./i, "");
  const chart = $("live-map-chart");
  const reader = $("live-map-detail");
  const play = $("live-map-play");
  const slider = $("live-map-step");
  const pageButtons = new Map();
  let page;
  let visible = pages.length;
  let timer;

  function drawConnection() {
    const lines = $("live-map-lines");
    lines.replaceChildren();
    // On a phone the inspector follows the list in reading order.
    if (!page || matchMedia("(max-width: 680px)").matches) return;
    const active = pageButtons.get(page.id).getBoundingClientRect();
    const host = chart.getBoundingClientRect();
    const detail = reader.getBoundingClientRect();
    const x = active.right - host.left;
    const y = active.top + active.height / 2 - host.top;
    const endX = detail.left - host.left;
    const endY = detail.top - host.top + 42;
    const mid = (x + endX) / 2;
    lines.append(
      svg("path", {
        d: `M ${x} ${y} C ${mid} ${y}, ${mid} ${endY}, ${endX} ${endY}`,
      }),
      svg("circle", { cx: endX, cy: endY, r: 3.4 }),
    );
  }

  function showPassage(match, index) {
    const { passage: p, pending } = match;
    lastReading.passage = p.id;
    const nav = $("live-map-quotes");
    for (const btn of nav.querySelectorAll("button"))
      btn.setAttribute("aria-pressed", String(btn.dataset.id === p.id));
    $("reader-selection").textContent =
      publisher(page) +
      ", passage " +
      (index + 1) +
      " of " +
      matches.get(page.id).length;
    const quote = el("blockquote", "“" + p.text + "”");
    const attribution = el("div");
    attribution.className = "attribution";
    const status = el(
      "strong",
      pending ? "Attribution needs review" : "Attribution reviewed",
    );
    status.className = "review-state";
    status.dataset.pending = String(pending);
    attribution.append(status);
    if (pending) {
      attribution.append(
        el(
          "p",
          "These words appear on the page. Whether they support your claim still needs checking.",
        ),
      );
      if (p.proposed_attribution || p.why)
        attribution.append(
          el("p", "Suggested source · " + (p.proposed_attribution || p.why)),
        );
      if (state.live)
        attribution.append(button("Review attribution", () => openReview(p)));
    } else if (p.why) attribution.append(el("p", p.why));
    const content = $("reader-passage");
    content.replaceChildren(quote, attribution);
    for (const credit of map.attributions.filter(
      (item) => item.passage === p.id,
    )) {
      const linked = el("div");
      linked.className = "passage-links";
      linked.append(el("strong", "This passage credits"));
      if (
        matches
          .get(credit.document)
          ?.some((item) => item.passage.id === credit.target)
      ) {
        linked.append(
          button("Read the passage from " + credit.publisher + " →", () =>
            openLivePassage(credit.target),
          ),
        );
      } else linked.append(sourceLink(credit.url, credit.title + " ↗"));
      content.append(linked);
    }
    const links = map.links.filter((link) => link.passage === p.id);
    if (links.length) {
      const linked = el("div");
      linked.className = "passage-links";
      linked.append(el("strong", "Links in these words"));
      for (const link of links)
        linked.append(sourceLink(link.url, (link.label || link.url) + " ↗"));
      content.append(linked);
    }
  }

  function showPage(doc, scroll = false) {
    page = doc;
    lastReading.page = doc.id;
    for (const [id, btn] of pageButtons)
      btn.setAttribute("aria-pressed", String(id === doc.id));
    $("reader-outlet").textContent = publisher(doc);
    $("reader-link").href = doc.url;
    $("reader-link").setAttribute(
      "aria-label",
      "Open original article on " + publisher(doc),
    );
    $("reader-article").textContent = doc.title;
    const excerpts = matches.get(doc.id);
    const nav = $("live-map-quotes");
    nav.replaceChildren();
    if (excerpts.length) {
      if (excerpts.length > 1) {
        nav.append(el("span", "Passage"));
        excerpts.forEach((match, i) => {
          const btn = button(String(i + 1), () => {
            stop();
            showPassage(match, i);
          });
          btn.dataset.id = match.passage.id;
          btn.setAttribute(
            "aria-label",
            "Read passage " + (i + 1) + " of " + excerpts.length,
          );
          nav.append(btn);
        });
      } else nav.append(el("span", "One matching passage"));
      const index = Math.max(
        0,
        excerpts.findIndex(({ passage }) => passage.id === lastReading.passage),
      );
      showPassage(excerpts[index], index);
    } else {
      $("reader-selection").textContent =
        publisher(doc) + ", no matched passages.";
      $("reader-passage").replaceChildren(
        el("p", "No passage could be matched to this page."),
        el("small", doc.status),
      );
    }

    $("reader-record").open = false;
    const metadata = $("reader-metadata");
    metadata.replaceChildren(el("strong", doc.title));
    if (doc.status && excerpts.length) metadata.append(el("p", doc.status));
    if (
      doc.content_group &&
      pages.some(
        (other) =>
          other.id !== doc.id && other.content_group === doc.content_group,
      )
    )
      metadata.append(
        el(
          "p",
          "Another page in this investigation has the same retrieved text.",
        ),
      );
    for (const hit of hits.get(doc.id) || []) {
      const date = new Date(hit.found);
      const found = Number.isNaN(date.valueOf())
        ? ""
        : " on " + date.toLocaleString(undefined, { timeZone: "UTC" }) + " UTC";
      metadata.append(
        el(
          "p",
          "Found by Tavily" + found + " for “" + hit.question.trim() + "”.",
        ),
      );
    }
    drawConnection();
    if (scroll && matchMedia("(max-width: 680px)").matches) {
      reader.focus({ preventScroll: true });
      reader.scrollIntoView({ block: "start" });
    }
  }

  const list = $("live-map-pages");
  list.replaceChildren();
  for (const doc of pages) {
    const row = el("li");
    const btn = button("", (event) => {
      stop();
      showPage(doc, event.detail > 0);
    });
    btn.className = "source-paper";
    const meta = el("span");
    meta.className = "paper-byline";
    meta.append(
      el("strong", publisher(doc)),
      el("small", number(matches.get(doc.id).length, "passage")),
    );
    btn.append(meta, el("span", doc.title));
    btn.setAttribute("aria-controls", "live-map-detail");
    btn.title = matches.get(doc.id)[0]?.passage.text || doc.status || doc.title;
    pageButtons.set(doc.id, btn);
    row.append(btn);
    list.append(row);
  }

  function stop() {
    clearInterval(timer);
    timer = null;
    play.textContent = "Replay discovery";
  }
  function timeline(n, doc) {
    visible = n;
    pages.forEach((p, i) => {
      pageButtons.get(p.id).parentElement.hidden = i >= n;
    });
    slider.value = n;
    const position = n + " of " + number(pages.length, "page");
    slider.setAttribute("aria-valuetext", position);
    $("live-map-position").textContent = position;
    showPage(doc);
  }
  openLivePassage = (id) => {
    const i = pages.findIndex((doc) =>
      matches.get(doc.id).some(({ passage }) => passage.id === id),
    );
    if (i === -1) return false;
    stop();
    lastReading.passage = id;
    timeline(Math.max(visible, i + 1), pages[i]);
    reader.focus();
    reader.scrollIntoView({ block: "nearest" });
    return true;
  };
  slider.max = pages.length;
  slider.disabled = play.disabled = pages.length < 2;
  slider.oninput = () => {
    stop();
    timeline(Number(slider.value), pages[Number(slider.value) - 1]);
  };
  play.onclick = () => {
    if (timer) return stop();
    timeline(1, pages[0]);
    play.textContent = "Pause";
    timer = setInterval(() => {
      timeline(visible + 1, pages[visible]);
      if (visible === pages.length) stop();
    }, 1400);
  };
  const observer = new ResizeObserver(drawConnection);
  observer.observe(chart);
  observer.observe(reader);
  closeLiveMap = () => {
    stop();
    observer.disconnect();
  };
  timeline(
    visible,
    pages.find((p) => p.id === lastReading.page) ||
      pages.find((p) => matches.get(p.id).length) ||
      pages[0],
  );
}
