"""Exercise the normal UI on a private, keyless server using a real browser."""

import json
import os
from pathlib import Path
from urllib.parse import urljoin
from tempfile import TemporaryDirectory
from threading import Event, Thread
from unittest.mock import patch
from wsgiref.simple_server import make_server
from werkzeug.serving import make_server as threaded_server
from playwright.sync_api import sync_playwright, expect
from scripts.editor_browser import check_editor
from second_source.app import create_app
from second_source.graph import connection, counts, filters
from second_source.live import ResearchError
from second_source.news import news_view


def seed_pending_search(directory):
    case = "live-" + "a" * 32
    with connection(Path(directory) / (case + ".rl")) as db:
        db.execute("""
            CREATE (:Investigation {id:$case,kind:'Live',title:'Timing search'}),
                (c:Claim {id:'claim',title:'Timing search',scope:'Test tasks',kind:'Question'}),
                (r:Run {id:'run',claim:'claim',question:'Timing search',status:'Completed'}),
                (hit:Discovery {id:'hit',retrieved:'2026-01-01T11:00:00Z'}),
                (d:Document {id:'page',publisher:'example.org',estimated_page_date:'2024-12-01',title:'A timing result',url:'https://example.org/page'}),
                (lead:Lead {id:'lead',status:'Pending review · 1 failed source or quote verification'}),
                (p:Passage {id:'quote',document:'page',text:'The sample took longer.',why:'A reported result'}),
                (p2:Passage {id:'quote2',claim:'claim',document:'page',publisher:'example.org',text:'The article credits the time log.'}),
                (origin:Document {id:'log',publisher:'log.example',title:'The time log',url:'https://log.example/entry'}),
                (q:Passage {id:'record',claim:'claim',document:'log',publisher:'log.example',text:'Our log recorded the time.',why:'Original timed observations.'}),
                (missing:Document {id:'missing',publisher:'missing.example',title:'Unavailable page',url:'https://missing.example/page'}),
                (one:Claim {id:'single',title:'One result',scope:'Single',kind:'Single'}),
                (one)<-[:LEAD_FOR]-(:Lead {status:'Pending review'})-[:DISCOVERED]->(d),
                (:Claim {id:'empty',title:'Z empty search',scope:'Another question',kind:'Empty'}),
                (u:Claim {id:'undated',title:'Undated source',scope:'Unknown publication day'}),
                (u)<-[:LEAD_FOR]-(:Lead {status:'Page unavailable'})-[:DISCOVERED]->(missing),
                (:Run {claim:'undated',question:'Undated source',status:'Completed'})-[:FOUND]->
                    (:Discovery {retrieved:'2026-01-02T09:20:00Z'})-[:IDENTIFIES]->(missing),
                (r)-[:FOUND]->(:Discovery {id:'hit2',retrieved:'2026-01-01T11:01:00Z'})-[:IDENTIFIES]->(origin),
                (r)-[:FOUND]->(:Discovery {id:'hit3',retrieved:'2026-01-01T11:02:00Z'})-[:IDENTIFIES]->(missing),
                (c)<-[:LEAD_FOR]-(:Lead {status:'Reviewed'})-[:DISCOVERED]->(origin),
                (c)<-[:LEAD_FOR]-(:Lead {status:'Provider HTTP 503'})-[:DISCOVERED]->(missing),
                (p2)-[:IN_DOCUMENT]->(d),(p2)-[:EXPRESSES]->(c),(p2)-[:ATTRIBUTES_TO]->(q),
                (q)-[:IN_DOCUMENT]->(origin),(q)-[:EXPRESSES]->(c),
                (q)-[:REPORTS]->(m:Measurement {id:'timing',title:'Duration'}),
                (m)-[:USES]->(:Origin {id:'observations',title:'Time log'}),(m)-[:FROM_STUDY]->(:Study {id:'trial',title:'Timing study'}),
                (r)-[:FOUND]->(hit)-[:IDENTIFIES]->(d),
                (lead)-[:LEAD_FOR]->(c),(lead)-[:DISCOVERED]->(d),
                (p)-[:IN_DOCUMENT]->(d),(p)-[:CANDIDATE_FOR]->(c)
        """, {"case": case})
    return case


def check_card_positions(board, selector, *, mobile=False):
    """Cards share one left-to-right axis, including on narrow viewports."""
    groups = board.locator(".timeline-column").evaluate_all("""(groups, selector) =>
        groups.map(group => {
            const segment = group.querySelector(".timeline-stop").getBoundingClientRect();
            const cards = [...group.querySelectorAll(selector)].map(card => card.getBoundingClientRect());
            return {key: group.dataset.date, x: segment.x, y: segment.y, right: segment.right,
                aligned: cards.length && cards.every(c => c.width > 0 && c.left >= segment.left - 1
                    && c.right <= segment.right + 1 && (c.bottom <= segment.top + 1 || c.top >= segment.bottom - 1))};
        })""", selector)
    assert len(groups) > 1
    keys = [g["key"] for g in groups if g["key"]]
    assert keys == sorted(keys)
    assert all(g["aligned"] for g in groups), groups
    for previous, following in zip(groups, groups[1:]):
        assert abs(following["y"] - previous["y"]) < 1, groups
        assert following["x"] >= previous["right"] - 1, groups
    if mobile and len(groups) >= 3:
        assert board.evaluate("b => b.parentElement.scrollWidth > b.parentElement.clientWidth")


def open_fixture(page, case):
    page.goto(urljoin(page.url, f"/?case={case}"))


def check_live_launch(browser):
    """Use the real launch and polling endpoints, with only external calls replaced."""
    release = Event()
    quote = "The instrument took readings for twenty-seven years."
    report = "https://science.example/report"
    log = "https://observatory.example/log"

    def transport(url, key, payload):
        if url.endswith("/search"):
            if payload["query"] == "Follow the published log":
                return {"results": [{"url": report, "title": "Science report"}]}
            pages = [
                {"url": "https://mission.example/record", "title": "Mission record"},
                {"url": "https://news.example/story", "title": "News coverage"},
            ]
            return {"results": [] if "Empty search" in payload["query"] else pages}
        if url.endswith("/extract"):
            address = payload["urls"][0]
            if address == report:
                return {"results": [{"url": report, "raw_content": f"The [observation log]({log}) gives the duration of data collection."}]}
            if "news.example" in address:
                raise ResearchError("Page unavailable")
            return {"results": [{"url": address, "raw_content": quote}]}
        assert url.endswith("/chat/completions")
        context = json.loads(payload["messages"][1]["content"])
        if payload["response_format"].get("json_schema", {}).get("name") == "source_choice":
            if context["question"] == "Selector outage":
                raise ResearchError("Provider HTTP 503")
            if context["question"] == "Original mission record":
                return {"choices": [{"message": {"content": "invalid selection"}}]}
            obj = dict(source=next(iter(context["remaining_sources"])), reason="Check the source for mission dates.")
            return {"choices": [{"message": {"content": json.dumps(obj)}}]}
        if "remaining_sources" in context:
            decision = dict(action="read", conclusion="undecided", source=next(iter(context["remaining_sources"]), ""),
                            passages=[], reason="Check the source for mission dates.")
            if context["passages"] and (context["question"] == "Original mission record" or not context["remaining_sources"]):
                decision = dict(action="enough", conclusion="supported", source="", passages=[next(iter(context["passages"]))],
                                reason="The mission log gives the duration.")
            return {"choices": [{"message": {"content": json.dumps(dict(decision, corrections=[]))}}]}
        assert release.wait(12), "Browser did not reach quotation checking"
        candidate = dict(excerpt=next(iter(context["excerpts"])), verdict="supports", reason="The log records the duration.",
                         scope="Mission", attribution="Mission record")
        obj = dict(role="firsthand", findings=[candidate], followup_query="")
        return {"choices": [{"message": {"content": json.dumps(obj)}}]}

    with TemporaryDirectory() as directory, patch("second_source.live.keys") as keys:
        app = create_app(directory, live=True)
        app.config["PROVIDER_TRANSPORT"] = transport
        with threaded_server("127.0.0.1", 0, app, threaded=True) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            page = browser.new_page()
            try:
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                previous = page.url
                page.get_by_role("button", name="New investigation").click()
                dialog = page.get_by_role("dialog")
                query = dialog.get_by_label("Paste a claim or question")
                expect(query).to_be_focused()
                assert page.url == previous
                launch = dialog.get_by_role("button", name="Search for sources")
                query.fill("How long did the mission collect readings?")
                with page.expect_popup() as opened:
                    dialog.get_by_role("link", name="Terms of use (opens in a new tab)").click()
                info = opened.value
                expect(info.get_by_role("heading", name="Terms of use", level=1)).to_be_visible()
                expect(info.get_by_text("Other visitors can open and download", exact=False)).to_be_visible()
                info.get_by_role("link", name="About", exact=True).click()
                expect(info.get_by_role("heading", name="About Second Source")).to_be_visible()
                expect(info.get_by_role("link", name="Second Source on GitHub")).to_have_attribute(
                    "href", "https://github.com/andygolubev/second-source"
                )
                info.close()
                expect(query).to_have_value("How long did the mission collect readings?")
                keys.side_effect = ResearchError("Live search needs both local key files.")
                launch.click()
                expect(dialog.get_by_role("status")).to_contain_text("needs both local key files")
                expect(query).to_have_value("How long did the mission collect readings?")
                keys.side_effect = None
                keys.return_value = ("fixture", "fixture")
                launch.click()
                expect(dialog.get_by_role("status")).to_contain_text("Assessing the evidence")
                active_step = dialog.locator('[data-state="running"]')
                expect(active_step).to_contain_text("mission.example · Mission record")
                expect(active_step).to_contain_text("In progress")
                assert all(label not in dialog.inner_text() for label in ("Tavily", "Nebius", "Qwen"))
                release.set()
                expect(dialog).to_have_count(0)
                expect(page.locator("#live-map-title")).to_be_focused()
                expect(page.locator("#live-totals")).to_contain_text("2 source pages on map")
                expect(page.locator("#search-runs")).to_contain_text("Completed with unresolved requests")
                expect(page.locator("#search-stop")).to_contain_text("Claim supported")
                expect(page.locator("#reader-passage")).to_contain_text(quote)
                expect(page.locator("#reader-passage")).to_contain_text("Supports the claim")
                expect(page.get_by_text("Pending review", exact=False)).to_have_count(0)

                page.click("#new")
                query.fill("Empty search")
                launch.click()
                expect(dialog).to_have_count(0)
                expect(page.locator("#live-map-title")).to_be_focused()
                expect(page.locator("#live-map-empty")).to_contain_text("returned no new eligible pages")
                page.click("#new")
                query.fill("Selector outage")
                launch.click()
                expect(dialog).to_have_count(0)
                expect(page.locator("#live-map-empty")).to_contain_text("found 2 eligible results and stopped before opening a page")
                expect(page.locator("#search-stop")).to_contain_text("Search interrupted")
                expect(page.locator("#search-stop")).not_to_contain_text("AI finding")
                expect(page.locator("#search-runs")).to_contain_text("2 candidate sources · 0 pages selected")
                page.click("#new")
                query.fill("Original mission record")
                launch.click()
                expect(page.locator("#search-stop")).to_contain_text("Claim supported")
                expect(page.locator("#live-totals")).to_contain_text("1 source page on map")
                page.locator("#search-stop").get_by_role("button", name="Inspect passage 1").click()
                expect(page.locator("#reader-passage blockquote")).to_contain_text(quote)

                page.click("#new")
                query.fill("Follow the published log")
                launch.click()
                expect(page.locator("#live-totals")).to_contain_text("2 source pages on map")
                page.locator("button.source-paper").filter(has_text="Science report").click()
                page.get_by_role("button", name="View observatory.example on the map").click()
                expect(page.locator("#reader-passage blockquote")).to_contain_text(quote)
                page.get_by_role("button", name="Cited by science.example · Read passage").click()
                expect(page.locator("#reader-passage blockquote")).to_contain_text("observation log")

                page.get_by_role("link", name="Second Source", exact=True).click()
                expect(page.locator("#live-map")).to_have_count(0)
                page.get_by_role("link", name="Demo gallery").click()
                page.locator('a[href*="gallery-apophis"]').click()
                expect(page.locator("#live-map-title")).to_be_focused()
                saved_claim = page.locator("#headline").text_content()
                page.get_by_role("button", name="Run this claim again").click()
                expect(query).to_have_value(saved_claim)
                with page.expect_request(lambda r: r.url.endswith("/api/research") and r.method == "POST") as launched:
                    launch.click()
                assert "case" not in launched.value.post_data_json
                expect(page.locator("#live-map-title")).to_be_focused()
                assert "case=live-" in page.url
                page.get_by_role("link", name="Second Source", exact=True).click()
                page.get_by_role("button", name="New investigation").click()
                expect(query).to_have_value("")
            finally:
                release.set()
                page.close()
                server.shutdown()


def main():
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        pending_case = seed_pending_search(tmp)
        server = make_server("127.0.0.1", 0, create_app(tmp, reference_fixtures=True))
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(
            executable_path=os.environ.get("BROWSER_PATH") or None
        )
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}")
        expect(page.get_by_role("heading", level=1)).to_have_text("Where did this claim come from?")
        page.get_by_role("link", name="Demo gallery").click()
        expect(page.locator(".example")).to_have_count(2)
        page.get_by_role("link", name="How Apophis came off the risk list", exact=False).click()
        expect(page.locator("#live-map-title")).to_be_focused()
        expect(page.locator("#edition")).to_have_text("Demo gallery · Saved live run")
        expect(page.locator("#search-stop")).to_contain_text("Claim supported")
        check_card_positions(page.locator("#live-map-board"), ".source-paper")
        page.locator("#live-map-play").click()
        expect(page.locator("#live-map-board .source-paper:visible")).to_have_count(1)
        page.locator("#live-map-timeline .timeline-stop").last.click()
        page.locator("#search-stop button").first.click()
        expect(page.locator("#reader-passage blockquote")).to_be_visible()
        page.get_by_role("link", name="Second Source", exact=True).click()
        expect(page.locator("#live-map")).to_have_count(0)
        page.locator("#case-menu summary").click()
        expect(page.locator("#case-links a")).to_have_count(1)
        page.locator("#case-links a").click()
        expect(page.locator("#live-map-title")).to_be_visible()
        open_fixture(page, "elmo")
        expect(page.locator(".copy:visible")).to_have_count(22)
        check_card_positions(page.locator("#news-board"), ".node, .copy")
        expect(page.locator('#news-board [data-date="2024-01-31"] .copy')).to_have_count(22)
        page.get_by_role("button", name="Inspect NPR").click()
        expect(page.locator("#name")).to_have_text("NPR")
        page.get_by_role("button", name="The question", exact=True).click()
        expect(page.locator("#source")).to_have_attribute("href", "https://x.com/elmo/status/1751995117366296904")
        page.reload()
        expect(page.locator("#quote")).to_contain_text("How is everybody doing?")
        page.click("#star")
        expect(page.locator(".copy:visible")).to_have_count(10)
        page.get_by_role("button", name="Replay").click()
        expect(page.locator(".copy:visible")).to_have_count(0)
        expect(page.locator(".copy:visible")).to_have_count(10, timeout=10_000)
        page.locator("#news-board .timeline-stop", has_text="Aug 3").click()
        expect(page.locator("[data-kind=report]:visible")).to_have_count(0)
        expect(page.locator("[data-kind=tweet]:visible")).to_have_count(3)
        page.locator("#news-board .timeline-stop", has_text="Aug 6").click()
        page.locator("[data-kind=tweet]:visible").first.hover()
        expect(page.locator("#tip")).to_be_visible()
        page.locator("#title").hover()
        with page.expect_download() as download:
            page.click("#export")
        exported = Path(tmp) / "star-export.rl"
        download.value.save_as(exported)
        with connection(exported) as db:
            assert news_view(db)["snapshots"]["2022-08-06"]["copies"] == 10
        phone = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        phone.on("pageerror", lambda error: errors.append(str(error)))
        phone.goto(f"http://127.0.0.1:{server.server_port}/?case=star")
        check_card_positions(phone.locator("#news-board"), ".node, .copy", mobile=True)
        phone.locator(".copy", has_text="KVIA").tap()
        expect(phone.locator("#name")).to_have_text("KVIA")
        assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
        phone.goto(f"http://127.0.0.1:{server.server_port}/gallery")
        phone.get_by_role("link", name="The Olympic cardboard bed rumor", exact=False).tap()
        expect(phone.locator("#live-map-title")).to_be_focused()
        check_card_positions(phone.locator("#live-map-board"), ".source-paper", mobile=True)
        phone.locator("#search-stop button").first.tap()
        expect(phone.locator("#reader-passage blockquote")).to_be_visible()
        phone.close()
        before_prompt = page.url
        page.click("#new")
        expect(page.locator("#modal")).to_be_visible()
        expect(page.locator("#live-query")).to_be_focused()
        assert page.url == before_prompt
        expect(page.locator("#launch")).to_be_disabled()
        page.keyboard.press("Escape")
        expect(page.locator("#new")).to_be_focused()
        page.locator("#case-menu summary").focus()
        page.keyboard.press("Enter")
        expect(page.locator("#case-links a")).to_have_text(["Timing search"])
        page.keyboard.press("Escape")
        expect(page.locator("#case-menu summary")).to_be_focused()
        open_fixture(page, "metr")
        expect(page.locator("h1")).to_contain_text("19%")
        expect(page.locator(".metric strong")).to_have_text(["5", "1", "1"])
        dates = page.locator("#evidence-timeline .timeline-stop")
        expect(dates).to_have_count(3)
        check_card_positions(page.locator("#evidence-board"), ".time-paper")
        dates.first.click()
        expect(page.locator("#path-list li")).to_have_count(3)
        expect(page.locator("#network").get_by_role("button", name="arXiv")).to_have_count(0)
        expect(page.locator(".metric strong")).to_have_text(["5", "1", "1"])
        dates.first.press("End")
        expect(page.locator("#path-list li")).to_have_count(5)
        page.locator("#evidence-board").get_by_role("button", name="MarketScreener").focus()
        page.keyboard.press("Enter")
        expect(page.locator("#inspection")).to_contain_text("Reuters byline")
        page.select_option(
            "#exclude", json.dumps(["publishers", "Reuters"], separators=(",", ":"))
        )
        expect(page.locator(".metric strong")).to_have_text(["4", "1", "1"])
        page.click("#restore")
        page.select_option(
            "#exclude", json.dumps(["studies", "trial"], separators=(",", ":"))
        )
        expect(page.locator("#map-note")).to_contain_text(
            "No verified origin found in this investigation."
        )
        page.click("#restore")
        page.select_option("#claim", "estimate")
        expect(page.locator("h1")).to_contain_text("20%")
        expect(page.locator("#reason")).to_contain_text("One verified collection")
        page.click("#research")
        expect(page.locator("#launch")).to_be_disabled()
        page.keyboard.press("Escape")
        with page.expect_download() as download:
            page.click("#export")
        path = Path(tmp) / "download.rl"
        download.value.save_as(path)
        with connection(path) as db:
            assert counts(db, filters("estimate"))["origins"] == 1
        open_fixture(page, "synthetic")
        page.select_option("#claim", "latency")
        expect(page.locator("#headline")).to_contain_text("latency")
        page.select_option("#dependency", '["Study","s1"]')
        expect(page.locator("#affected")).to_contain_text("Retains support")
        expect(page.locator("#unresolved")).to_contain_text("cycle-a")
        expect(page.locator("#evidence-timeline")).to_contain_text("Date unknown")
        expect(page.locator("#evidence-play")).to_be_disabled()
        page.click("#social-example")
        expect(page.locator("#wording-board mark:visible")).to_have_text(["19% slower", "worse at your job"])
        expect(page.locator(".metric strong")).to_have_text(["1", "0", "0"])
        check_card_positions(page.locator("#wording-board"), ".time-paper")
        page.locator("#wording-timeline .timeline-stop").first.click()
        expect(page.locator("#wording-board .quote-post:visible")).to_have_count(0)
        expect(page.locator("#wording-board .time-cards:visible")).to_contain_text("19% slower")
        page.locator("#wording-timeline .timeline-stop").last.click()
        page.locator("#wording-board .quote-post:visible", has_text="@elsieyork").click()
        expect(page.locator("#wording-board mark:visible")).to_have_text(["19% slower", "in this test"])
        expect(page.locator(".metric strong")).to_have_text(["2", "1", "1"])
        open_fixture(page, "star")
        expect(page.locator("#stats")).to_contain_text("10 copies")
        page.goto(f"http://127.0.0.1:{server.server_port}/?case={pending_case}")
        expect(page.locator("#live-map-title")).to_be_visible()
        expect(page.locator("#live-map-board .source-paper")).to_have_count(3)
        expect(page.locator("#live-totals")).to_contain_text("3 matching passages")
        expect(page.locator("#live-origin")).to_have_text("1 verified origin supports this claim.")
        expect(page.locator("#live-map #live-counts")).to_contain_text("1 distinct measurement")
        expect(page.locator("#live-map #export")).to_be_visible()
        expect(page.locator("#live-map-board .source-paper", has_text="A timing result")).to_contain_text("Earlier search · unassessed")
        expect(page.locator("#live-map-board .source-paper", has_text="A timing result")).to_contain_text("1 failed check")
        unknown = page.locator('#live-map-board [data-date=""]')
        expect(unknown.locator(".source-paper")).to_have_count(2)
        expect(unknown.locator(".timeline-stop")).to_contain_text("Date unknown")
        expect(page.locator("#reader-passage")).to_contain_text("Earlier search · unassessed")
        expect(page.locator("#reader-passage blockquote")).to_have_text("“The sample took longer.”")
        page.get_by_role("button", name="Read passage 2 of 2").focus()
        page.keyboard.press("Enter")
        expect(page.locator("#reader-passage")).to_contain_text("Attribution established")
        expect(page.locator("#reader-passage")).to_contain_text("Time log")
        page.get_by_role("button", name="Read the passage from log.example").click()
        expect(page.locator("#reader-passage blockquote")).to_have_text("“Our log recorded the time.”")
        expect(page.locator("#reader-link")).to_have_attribute("href", "https://log.example/entry")
        page.locator("#live-map-board .time-cards").get_by_role("button", name="missing.example").click()
        expect(page.locator("#reader-passage")).to_contain_text("Provider HTTP 503")
        expect(page.locator("#live-map-time-title")).to_have_text("Published timeline")
        page.locator("#live-map-timeline .timeline-stop").first.click()
        expect(page.locator("#live-map-board .source-paper:visible")).to_have_count(1)
        expect(page.locator("#live-map-timeline")).to_contain_text("2 undated")
        expect(page.locator("#live-map-timeline select")).to_have_count(0)
        page.locator("#live-map-timeline .timeline-stop").last.click()
        check_card_positions(page.locator("#live-map-board"), ".source-paper")
        page.locator("#live-map-play").click()
        expect(page.locator("#live-map-board .source-paper:visible")).to_have_count(1)
        expect(page.locator("#live-map-board .source-paper:visible")).to_have_count(3, timeout=6000)
        page.set_viewport_size({"width": 390, "height": 844})
        check_card_positions(page.locator("#live-map-board"), ".source-paper", mobile=True)
        page.locator("#live-map-board .time-cards").get_by_role("button", name="example.org").click()
        expect(page.locator("#live-map-detail")).to_be_focused()
        expect(page.locator("#reader-article")).to_have_text("A timing result")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("#live-map #exclude")).to_be_visible()
        page.select_option("#exclude", '["studies","trial"]')
        expect(page.locator("#live-origin")).to_have_text("No verified origin found in this investigation.")
        expect(page.locator("#live-baseline")).to_contain_text("1 verified origin")
        page.click("#restore")
        expect(page.locator("#live-origin")).to_have_text("1 verified origin supports this claim.")
        page.select_option("#claim", "single")
        expect(page.locator("#live-map-timeline .timeline-stop")).to_have_count(1)
        expect(page.locator("#live-map-play")).to_be_disabled()
        page.select_option("#claim", "empty")
        expect(page.locator("#live-map-empty")).to_be_visible()
        expect(page.locator("#live-map-timeline")).to_be_visible()
        expect(page.locator("#live-map-timeline")).to_contain_text("No pages on the timeline yet")
        expect(page.locator("#live-map-play")).to_be_disabled()
        expect(page.locator("#live-map-layout")).to_be_hidden()
        page.select_option("#claim", "undated")
        expect(page.locator("#live-map-timeline .timeline-stop")).to_have_text("Date unknown1 undated")
        expect(page.locator("#live-map-play")).to_be_disabled()
        page.locator("#reader-record summary").click()
        expect(page.locator("#reader-record")).to_contain_text("UTC")
        open_fixture(page, "metr")
        expect(page.locator("#prepared-reader #exclude")).to_be_visible()
        page.locator("#attribution-diagram summary").click()
        expect(page.locator("#network")).to_be_visible()
        # Exercise the empty news map in this test's disposable store.
        (Path(tmp) / "star.rl").write_bytes(exported.read_bytes())
        with connection(Path(tmp) / "star.rl") as db:
            db.execute("MATCH (s:Source) DETACH DELETE s")
        page.goto(f"http://127.0.0.1:{server.server_port}/?case=star")
        expect(page.locator("#news-timeline")).to_contain_text("No sources published yet")
        expect(page.locator("#news-play")).to_be_disabled()
        page.goto(f"http://127.0.0.1:{server.server_port}/?case=metr&new=1")
        expect(page.locator("#live-query")).to_be_focused()
        expect(page.locator("#news-timeline")).to_have_count(0)
        assert "case=metr" not in page.url
        assert not errors, errors
        check_editor(browser, f"http://127.0.0.1:{server.server_port}")
        check_live_launch(browser)
        browser.close()
        server.shutdown()
        print(
            "Browser walkthrough, keyboard inspector and downloaded Relate store passed."
        )


if __name__ == "__main__":
    main()
