"use strict";

let pendingChoice;
document.addEventListener("keydown", event => {
  if (event.key === " " && event.target.matches("a[data-choice]")) {
    event.preventDefault();
    event.target.click();
  }
});
document.addEventListener("click", async event => {
  const choice = event.target.closest("[data-choice]");
  if (!choice || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  const target = choice.href || choice.dataset.href;
  pendingChoice?.abort();
  const request = new AbortController();
  pendingChoice = request;
  const panels = document.getElementById("challenge-panels");
  panels.setAttribute("aria-busy", "true");
  try {
    const response = await fetch(target, {signal: request.signal});
    if (!response.ok) throw new Error("Unavailable selection");
    const doc = new DOMParser().parseFromString(await response.text(), "text/html");
    const next = doc.getElementById("challenge-panels");
    if (!next || request.signal.aborted) return;
    panels.querySelectorAll("details[open]").forEach(item => { next.querySelector("#" + item.id).open = true; });
    next.querySelectorAll("[data-copy]").forEach(button => { button.hidden = false; });
    const railPosition = panels.querySelector(".ch-rail").scrollLeft;
    panels.replaceWith(next);
    next.querySelector(".ch-rail").scrollLeft = railPosition;
    history.pushState({}, "", target);
    document.getElementById(choice.id).focus({preventScroll:true});
    const outcome = choice.id.startsWith("headline-") ? "word-outcome" : choice.id.startsWith("source-") ? "source-detail" : "timing-outcome";
    document.getElementById("ch-status").textContent = document.getElementById(outcome).innerText;
    if (outcome === "source-detail" && innerWidth < 700) document.getElementById(outcome).scrollIntoView({block:"nearest"});
  } catch (error) {
    if (error.name !== "AbortError") location.assign(target);
  } finally {
    if (pendingChoice === request) panels.removeAttribute("aria-busy");
  }
});
window.addEventListener("popstate", () => location.reload());
