"use strict";

function showEvidenceNote(host, note, inspect) {
  const part = (name) => host.querySelector("[data-" + name + "]");
  host.dataset.claim = note.claim;
  for (const field of ["sentence", "coverage", "limitation", "selection"]) {
    part(field).textContent = note[field] || "";
    part(field).hidden = !note[field];
  }
  const cite = note.citation;
  part("citation").hidden = !cite;
  part("quote").textContent = cite?.quote || "";
  part("source").textContent = cite?.source || "";
  if (cite) part("source").href = cite.url;
  else part("source").removeAttribute("href");
  part("inspect").hidden = !cite || !inspect;
  part("inspect").onclick = cite && inspect ? () => inspect(cite.id) : null;
  part("copy").hidden = false;
  part("copy-status").textContent = "";
  part("fallback").hidden = true;
  host.hidden = false;
}

function evidenceNoteText(host) {
  const text = (key) => host.querySelector("[data-" + key + "]").textContent.trim();
  const citation = host.querySelector("[data-citation]");
  const source = host.querySelector("[data-source]");
  return [
    "Claim examined — " + host.dataset.claim, text("selection"), text("sentence"),
    citation.hidden ? "" : "“" + text("quote") + "” — " + text("source") + "\n" + source.href,
    text("coverage"), text("limitation"),
  ].filter(Boolean).join("\n\n");
}

document.querySelectorAll("[data-note] [data-copy]").forEach(b => { b.hidden = false; });
document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-copy]");
  if (!button) return;
  const host = button.closest("[data-note]");
  const text = evidenceNoteText(host);
  const status = host.querySelector("[data-copy-status]");
  const fallback = host.querySelector("[data-fallback]");
  try {
    await navigator.clipboard.writeText(text);
    fallback.hidden = true;
    status.textContent = "Evidence note copied.";
  } catch {
    fallback.hidden = false;
    const box = fallback.querySelector("textarea");
    box.value = text;
    box.focus();
    box.select();
    status.textContent = "The note is selected for copying.";
  }
});
