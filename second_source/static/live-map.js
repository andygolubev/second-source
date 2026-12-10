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
  const documents = new Map([...investigation.passages, ...investigation.candidates].map(({ source }) => [source.id, source]));
  for (const { doc } of investigation.leads) documents.set(doc.id, doc);
  const pages = [...documents.values()];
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
        ?.push({ passage, candidate: match.relation === "CANDIDATE_FOR" });
  }

  const evidence = new Map();
  for (const row of map.evidence) {
    if (!evidence.has(row.passage)) evidence.set(row.passage, []);
    evidence.get(row.passage).push(row);
  }
  const number = (n, word) => n + " " + word + (n === 1 ? "" : "s");
  const total = $("live-totals");
  total.replaceChildren(
    el("strong", number(investigation.leads.length, "source page") + " on map"),
    ...(pages.length > investigation.leads.length ?
      [el("span", number(pages.length - investigation.leads.length, "prior source"))] : []),
    el("span", number(map.matches.length, "matching passage")),
  );
  const traces = map.statement_traces;
  const citedOrder = investigation.runs[0]?.passages || [];
  const priority = (p) => {
    const index = citedOrder.indexOf(p.passage.id);
    return index < 0 ? Infinity : index;
  };
  for (const items of matches.values()) items.sort((a, b) => priority(a) - priority(b));
  if (map.reporting_groups.length) total.append(el("span", number(map.reporting_groups.length, "reporting source")));
  const origins = investigation.after.origins;
  $("live-origin").textContent = origins
    ? number(origins, "verified origin") +
      (origins === 1 ? " supports" : " support") +
      " this claim."
    : "No verified origin found in this investigation.";
  const {statements, direct} = map.statement_counts;
  if (statements) {
    const how = direct === 0 ? " through an archive" : direct === statements ? " directly" : " in retrieved records";
    $("live-origin").textContent = number(statements, "original statement") + " verified" + how + "." +
      (origins ? " " + number(origins, "verified measurement origin") + "." : "");
  } else if (traces.length && !origins) {
    $("live-origin").textContent += " Original post attribution is unresolved.";
  }
  $("live-finding").dataset.verified = String(origins > 0 || statements > 0);
  const countLine = (counts) => number(counts.documents, "traced reporting document") + " · " +
    number(counts.measurements, "distinct measurement");
  $("live-counts").textContent = countLine(investigation.after);
  $("live-baseline").hidden = !state.exclude;
  $("live-baseline").textContent = state.exclude ? "Before exclusion: " + countLine(investigation.before) +
    " · " + number(investigation.before.origins, "verified origin") : "";
  $("map-dependencies").hidden = !investigation.studies.length && !investigation.origins.length;
  $("map-lookup").hidden = !map.matches.length && investigation.claims.length === 1;
  const notes = investigation.related.map((item) => "Related study with a different scope: " + item.title);
  if (investigation.frontier.length) notes.push("Some attribution continues beyond the six-hop trace limit.");
  $("map-context").textContent = notes.join(" ");
  $("map-context").hidden = !notes.length;
  const verdictLabels = {
    supports: "Supports the claim", qualifies: "Qualifies the claim",
    contradicts: "Contradicts the claim", insufficient: "Insufficient evidence",
  };
  function findingLabel(p) {
    return verdictLabels[p.verdict] || (p.assessment_error ? "Assessment unavailable" : "Earlier search · unassessed");
  }
  const checkSaved = $("assess-saved");
  checkSaved.hidden = document.body.dataset.gallery === "true" || !state.live || !investigation.candidates.some(({passage}) => !passage.verdict && !passage.assessment_error);
  $("saved-assessment-status").textContent = "";
  checkSaved.onclick = async () => {
    checkSaved.disabled = true;
    $("saved-assessment-status").textContent = "Checking saved passages…";
    try {
      const result = await fetchJSON(api("assess"), {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({claim: state.claim}),
      });
      await refresh();
      $("saved-assessment-status").textContent = result.status;
    } catch (error) {
      $("saved-assessment-status").textContent = error.message;
    } finally { checkSaved.disabled = false; }
  };
  const runs = investigation.runs;
  const stop = $("search-stop");
  stop.hidden = !runs[0]?.stop_reason || Boolean(state.exclude);
  stop.replaceChildren();
  if (!stop.hidden) {
    const run = runs[0];
    const label = { enough: "What the sources say", no_useful_lead: "No promising lead left",
      limit: "Research limit reached", error: "Search interrupted" }[run.stop_kind] || "Search finished";
    const verdict = { supported: "Claim supported", qualified: "Claim needs qualification",
      contradicted: "Claim contradicted", inconclusive: "Inconclusive" }[run.conclusion];
    const heading = verdict && run.stop_kind !== "error" ? (state.exclude ? "Original AI finding · " : "AI finding · ") + verdict : label;
    const explanation = !verdict && run.stop_kind === "enough"
      ? "This earlier search saved quotations without an automatic claim assessment." : run.stop_reason;
    stop.append(el("strong", heading), document.createTextNode(" · " + explanation));
    if (run.cited_documents) stop.append(el("small", " " + number(run.cited_documents, "cited document") +
      " · " + number(run.reporting_sources.length, "cited reporting source")));
    for (const [i, id] of run.passages.entries()) {
      const passage = passages.get(id);
      const doc = pages.find((d) => d.id === passage?.document);
      const source = doc ? " · " + new URL(doc.url).hostname.replace(/^www\./, "") : "";
      stop.append(button("Inspect passage " + (i + 1) + source, () => openLivePassage(id)));
    }

  }
  $("search-history").hidden = !runs.length;
  $("search-runs").replaceChildren(
    ...runs.map((run) => {
      const row = el("li");
      const summary = run.stop_kind === "error" ? "Search interrupted" : run.status;
      row.append(el("strong", summary), el("span", run.question));
      if (Number.isInteger(run.shortlisted)) {
        row.append(el("p", number(run.shortlisted, "candidate source") + " · " +
          number(run.opened, "page") + " selected to read"));
      }
      if (run.stop_reason) row.append(el("p", run.stop_reason));
      return row;
    }),
  );
  $("live-map-layout").hidden = !pages.length;
  $("live-map-empty").hidden = !!pages.length;
  const latest = runs[0];
  let emptyMessage = "Search for evidence to add the first page to this map.";
  if (latest?.stop_kind === "error" || latest?.status === "Interrupted") {
    emptyMessage = latest.shortlisted > 0
      ? "The search found " + number(latest.shortlisted, "eligible result") + " and stopped before opening a page."
      : "The search was interrupted before a page reached the map. See Search history for the cause.";
  } else if (latest?.shortlisted === 0) {
    emptyMessage = "The search returned no new eligible pages.";
  } else if (latest) {
    emptyMessage = "No pages were selected for this map. See Search history for the outcome.";
  }
  $("live-map-empty").textContent = emptyMessage;

  const key = investigation.investigation.id + "/" + investigation.claim.id;
  if (lastReading.key !== key) lastReading = { key };
  const publisher = (doc) =>
    (doc.publisher || new URL(doc.url).hostname).replace(/^www\./i, "");
  const reader = $("live-map-detail");
  const published = (doc) => doc.date || doc.published_at || doc.estimated_page_date;
  const pageButtons = new Map();
  const exclusion = state.exclude ? JSON.parse(state.exclude) : [];
  let page;

  function showPassage(match, index) {
    const { passage: p, candidate } = match;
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
    const quote = el("blockquote", "“" + (p.context_before ? p.context_before + " " : "") + p.text + "”");
    const attribution = el("div");
    attribution.className = "attribution";
    const status = el(
      "strong",
      candidate ? findingLabel(p) : "Attribution established",
    );
    status.className = "review-state";
    status.dataset.verdict = p.verdict || (candidate ? "insufficient" : "supports");
    attribution.append(status);
    if (candidate) {
      attribution.append(el("p", p.explanation || p.assessment_error || "This passage was saved before automatic assessment was available."));
      if (p.verdict) attribution.append(el("small", (p.crosscheck_run ? "Cross-checked by AI · " : "AI assessment · ") +
        ({formal_record: "Formal record", firsthand: "Firsthand source", announcement: "Announcement", coverage: "Coverage"}[p.source_role] || "Source role unclear")));
      if (p.why) attribution.append(el("p", "Attribution · " + p.why));
    } else if (p.why) attribution.append(el("p", p.why));
    const content = $("reader-passage");
    content.replaceChildren(quote, attribution);
    for (const trace of traces.filter((t) => t.passage === p.id || t.evidence_passage === p.id)) {
      const section = el("div");
      section.className = "passage-links";
      section.append(el("strong", trace.speaker + " · " + trace.platform));
      if (trace.post) {
        section.append(el("p", (trace.method === "archive" ? "Archived statement · " : "Directly verified post · ") + trace.timestamp));
        section.append(sourceLink(trace.url, "Original post ↗"));
        if (trace.evidence_passage !== p.id) section.append(button("Inspect the " +
          (trace.method === "archive" ? "archive" : "original") + " passage", () => openLivePassage(trace.evidence_passage)));
      } else {
        section.append(el("p", "The page attributes this quote to the speaker. The original post remains unverified."));
        if (trace.original_url) section.append(sourceLink(trace.original_url, "Attributed original ↗"));
      }
      content.append(section);
    }
    if (!candidate) {
      const records = evidence.get(p.id) || [];
      const supporting = el("div");
      supporting.className = "passage-links";
      supporting.append(el("strong", "Evidence behind this passage"));
      for (const row of records) {
        const item = el("div");
        item.append(el("strong", row.result), el("p", row.study + " · " + (row.collection || "Unknown evidence origin")));
        supporting.append(item);
      }
      if (!records.length) {
        const reasons = investigation.unresolved_paths.filter((path) => path.start === p.id).map((path) => path.reason);
        supporting.append(el("p", state.exclude ? "No measurement traced with this exclusion." :
          [...new Set(reasons)].join(" · ") || "No measurement traced for this passage."));
      }
      content.append(supporting);
    }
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
      for (const link of links) {
        linked.append(sourceLink(link.url, (link.label || link.url) + " ↗"));
        const target = pages.find((doc) => doc.url === link.url || doc.canonical === link.url);
        if (target) linked.append(button("View " + publisher(target) + " on the map", () => openDocument(target)));
      }
      content.append(linked);
    }
  }

  function showPage(doc, scroll = false) {
    page = doc;
    lastReading.page = doc.id;
    for (const [id, btn] of pageButtons)
      btn.setAttribute("aria-pressed", String(id === doc.id));
    $("reader-outlet").textContent = doc.reporter && doc.reporter !== publisher(doc) ?
      doc.reporter + " · " + publisher(doc) : publisher(doc);
    $("reader-link").href = doc.url;
    $("reader-link").setAttribute(
      "aria-label",
      "Open original article on " + publisher(doc),
    );
    $("reader-article").textContent = doc.title;
    $("reader-next").hidden = Boolean(state.exclude);
    $("reader-next").href = readingListUrl(doc.id);
    const excerpts = matches.get(doc.id);
    const nav = $("live-map-quotes");
    nav.replaceChildren();
    if (excerpts.length) {
      if (excerpts.length > 1) {
        nav.append(el("span", "Passage"));
        excerpts.forEach((match, i) => {
          const btn = button(String(i + 1), () => {
            controls.stop();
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
    const citations = $("reader-citations");
    citations.replaceChildren();
    const shownCitations = new Set();
    if (published(doc)) metadata.append(el("p",
      (doc.date || doc.published_at ? "Published · " : "Estimated publication or update date · ") + published(doc)
    ));
    if (doc.wire_credit) metadata.append(el("p", "Reporting credit · " + doc.wire_credit));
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
      if (hit.selection_reason) metadata.append(el("p", "Why this page was selected · " + hit.selection_reason));
      const date = new Date(hit.found);
      const found = Number.isNaN(date.valueOf())
        ? ""
        : " on " + date.toLocaleString(undefined, { timeZone: "UTC" }) + " UTC";
      metadata.append(
        el(
          "p",
          (hit.referrer ? "Linked from " + new URL(hit.referrer).hostname : "Found in web search") +
            found + " for “" + hit.question.trim() + "”.",
        ),
      );
      if (passages.has(hit.citing_passage) && !shownCitations.has(hit.citing_passage)) {
        shownCitations.add(hit.citing_passage);
        citations.append(button("Cited by " + new URL(hit.referrer).hostname + " · Read passage", () => openLivePassage(hit.citing_passage)));
      }
    }
    citations.hidden = !shownCitations.size;
    if (scroll && matchMedia("(max-width: 680px)").matches) {
      reader.focus({ preventScroll: true });
      reader.scrollIntoView({ block: "start" });
    }
  }

  for (const doc of pages) {
    const btn = button("", (event) => {
      controls.stop();
      showPage(doc, event.detail > 0);
    });
    btn.className = "source-paper";
    const meta = el("span");
    meta.className = "paper-byline";
    meta.append(
      el("strong", publisher(doc)),
      el("small", number(matches.get(doc.id).length, "passage")),
    );
    const excerpts = matches.get(doc.id);
    if (doc.wire_credit) meta.append(el("small", "Reporting by " + doc.reporter));
    const traced = excerpts.filter(({ passage }) => evidence.get(passage.id)?.some((row) => row.origin)).length;
    const labels = [...new Set(excerpts.filter((m) => m.candidate).map(({passage}) => findingLabel(passage)))];
    if (traced) labels.push(traced + " traced to evidence");
    else if (excerpts.some((m) => !m.candidate)) labels.push("Attribution established");
    if (!labels.length) labels.push("No matching passage");
    const failed = doc.status?.match(/(\d+) failed source or quote verification/);
    if (failed) labels.push(number(Number(failed[1]), "failed check"));
    else if (doc.status === "Candidate source or quotation failed verification") labels.push("Source or quote check failed");
    if ((exclusion[0] === "documents" && doc.id === exclusion[1]) ||
        (exclusion[0] === "publishers" && doc.publisher === exclusion[1])) labels.unshift("Set aside");
    const verification = el("small", labels.join(" · "));
    verification.className = "paper-verification";
    verification.dataset.state = traced ? "traced" : excerpts.find((m) => m.passage.verdict)?.passage.verdict || "unresolved";
    btn.append(meta, el("span", doc.title), verification);
    btn.setAttribute("aria-controls", "live-map-detail");
    btn.title = matches.get(doc.id)[0]?.passage.text || doc.status || doc.title;
    pageButtons.set(doc.id, btn);
  }

  const steps = timelineGroups(pages, published, "page");
  const orderedPages = steps.flatMap((step) => step.items);
  let initial = true;
  const controls = mountTimeline("live-map", {
    steps,
    cardsForStep: (step) => step.items.map((doc) => pageButtons.get(doc.id)),
    status: (i) => {
      if (!steps.length) return "No pages on the timeline yet";
      const shown = steps.slice(0, i + 1).reduce((n, step) => n + step.items.length, 0);
      const count = shown + " of " + number(pages.length, "page");
      return pages.some((d) => d.estimated_page_date && !d.date && !d.published_at)
        ? count + " · Estimated dates may reflect updates" : count;
    },
    onSelect: (i) => {
      if (i < 0) return;
      const preferred = initial && (pages.find((d) => d.id === lastReading.page) ||
        pages.find((d) => d.id === passages.get(citedOrder[0])?.document) ||
        orderedPages.find((d) => matches.get(d.id).length));
      initial = false;
      showPage(preferred || steps[i].items[0]);
    },
  });
  function openDocument(doc, passageId) {
    controls.stop();
    const i = steps.findIndex((step) => step.items.includes(doc));
    if (i > controls.index) controls.select(i);
    lastReading.passage = passageId;
    showPage(doc);
    reader.focus();
    reader.scrollIntoView({ block: "nearest" });
  }
  openLivePassage = (id) => {
    const doc = pages.find((d) => matches.get(d.id).some(({ passage }) => passage.id === id));
    if (!doc) return false;
    openDocument(doc, id);
    return true;
  };
  closeLiveMap = () => controls.stop();
}
