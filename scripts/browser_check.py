"""Exercise the normal UI on a private, keyless server using a real browser."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from wsgiref.simple_server import make_server
from playwright.sync_api import sync_playwright, expect
from second_source.app import create_app
from second_source.graph import connection, counts, filters
from second_source.news import news_view


def seed_pending_search(directory):
    case = "live-" + "a" * 32
    with connection(Path(directory) / (case + ".rl")) as db:
        db.execute("""
            CREATE (:Investigation {id:$case,kind:'Live',title:'Timing search'}),
                (c:Claim {id:'claim',title:'Timing search',scope:'Test tasks',kind:'Question'}),
                (r:Run {id:'run',claim:'claim',question:'Timing search',status:'Completed'}),
                (hit:Discovery {id:'hit',retrieved:'2026-01-01T11:00:00Z'}),
                (d:Document {id:'page',publisher:'example.org',title:'A timing result',url:'https://example.org/page'}),
                (lead:Lead {id:'lead',status:'Pending review'}),
                (p:Passage {id:'quote',document:'page',text:'The sample took longer.',why:'A reported result'}),
                (p2:Passage {id:'quote2',claim:'claim',document:'page',publisher:'example.org',text:'The article credits the time log.'}),
                (origin:Document {id:'log',publisher:'log.example',title:'The time log',url:'https://log.example/entry'}),
                (q:Passage {id:'record',claim:'claim',document:'log',publisher:'log.example',text:'Our log recorded the time.',why:'Original timed observations.'}),
                (missing:Document {id:'missing',publisher:'missing.example',title:'Unavailable page',url:'https://missing.example/page'}),
                (:Claim {id:'empty',title:'Z empty search',scope:'Another question',kind:'Empty'}),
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


def main():
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        pending_case = seed_pending_search(tmp)
        server = make_server("127.0.0.1", 0, create_app(tmp))
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(
            executable_path=os.environ.get("BROWSER_PATH") or None
        )
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}")
        expect(page.locator(".copy")).to_have_count(22)
        page.get_by_role("button", name="Inspect NPR").click()
        expect(page.locator("#name")).to_have_text("NPR")
        page.get_by_role("button", name="The question", exact=True).click()
        expect(page.locator("#source")).to_have_attribute("href", "https://x.com/elmo/status/1751995117366296904")
        page.reload()
        expect(page.locator("#quote")).to_contain_text("How is everybody doing?")
        page.click("#star")
        expect(page.locator(".copy")).to_have_count(10)
        page.get_by_role("button", name="Replay").click()
        expect(page.locator(".copy")).to_have_count(0)
        expect(page.locator(".copy")).to_have_count(10, timeout=10_000)
        page.get_by_role("button", name="Aug 3", exact=True).click()
        expect(page.locator("#reports .node")).to_have_count(0)
        expect(page.locator("#tweets .node")).to_have_count(3)
        page.get_by_role("button", name="Aug 6", exact=True).click()
        page.locator("#tweets .node").first.hover()
        expect(page.locator("#tip")).to_be_visible()
        page.locator("#title").hover()
        with page.expect_download() as download:
            page.click("#export")
        exported = Path(tmp) / "star-export.rl"
        download.value.save_as(exported)
        with connection(exported) as db:
            assert news_view(db)["snapshots"]["2022-08-06"]["copies"] == 10
        phone = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        phone.goto(f"http://127.0.0.1:{server.server_port}/?case=star")
        phone.locator(".copy", has_text="KVIA").tap()
        expect(phone.locator("#name")).to_have_text("KVIA")
        assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth")
        phone.close()
        page.click("#new")
        expect(page.locator("#modal")).to_be_visible()
        expect(page.locator("#launch")).to_be_disabled()
        page.keyboard.press("Escape")
        expect(page.locator("h1")).to_contain_text("19%")
        expect(page.locator(".metric strong")).to_have_text(["5", "1", "1"])
        page.locator("#network").get_by_role("button", name="MarketScreener").focus()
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
        page.select_option("#case", "synthetic")
        page.select_option("#claim", "latency")
        expect(page.locator("#headline")).to_contain_text("latency")
        page.select_option("#dependency", '["Study","s1"]')
        expect(page.locator("#affected")).to_contain_text("Retains support")
        expect(page.locator("#unresolved")).to_contain_text("cycle-a")
        page.click("#social-example")
        expect(page.locator("#quote-comparison mark")).to_have_text(["19% slower", "worse at your job"])
        expect(page.locator(".metric strong")).to_have_text(["1", "0", "0"])
        page.locator("#quote-branches button", has_text="@elsieyork").click()
        expect(page.locator("#quote-comparison mark")).to_have_text(["19% slower", "in this test"])
        expect(page.locator(".metric strong")).to_have_text(["2", "1", "1"])
        page.select_option("#case", "star")
        expect(page.locator("#stats")).to_contain_text("10 copies")
        page.goto(f"http://127.0.0.1:{server.server_port}/?case={pending_case}")
        expect(page.locator("#live-map-title")).to_be_visible()
        expect(page.locator("#live-map-pages button")).to_have_count(3)
        expect(page.locator("#live-totals")).to_contain_text("3 matching passages")
        expect(page.locator("#live-origin")).to_have_text("1 verified origin supports this claim.")
        expect(page.locator("#live-map-lines path")).to_have_count(1)
        expect(page.locator("#reader-passage")).to_contain_text("Attribution needs review")
        expect(page.locator("#reader-passage blockquote")).to_have_text("“The sample took longer.”")
        page.get_by_role("button", name="Read passage 2 of 2").focus()
        page.keyboard.press("Enter")
        expect(page.locator("#reader-passage")).to_contain_text("Attribution reviewed")
        page.get_by_role("button", name="Read the passage from log.example").click()
        expect(page.locator("#reader-passage blockquote")).to_have_text("“Our log recorded the time.”")
        expect(page.locator("#reader-link")).to_have_attribute("href", "https://log.example/entry")
        page.get_by_role("button", name="missing.example", exact=False).click()
        expect(page.locator("#reader-passage")).to_contain_text("Provider HTTP 503")
        page.locator("#live-map-play").click()
        expect(page.locator("#live-map-pages button:visible")).to_have_count(1)
        expect(page.locator("#live-map-pages button:visible")).to_have_count(3, timeout=6000)
        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_role("button", name="example.org", exact=False).click()
        expect(page.locator("#live-map-detail")).to_be_focused()
        expect(page.locator("#reader-article")).to_have_text("A timing result")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#evidence-tools-label").click()
        page.select_option("#exclude", '["studies","trial"]')
        expect(page.locator("#live-origin")).to_have_text("No verified origin found in this investigation.")
        page.click("#restore")
        expect(page.locator("#live-origin")).to_have_text("1 verified origin supports this claim.")
        page.select_option("#claim", "empty")
        expect(page.locator("#live-map-empty")).to_be_visible()
        expect(page.locator("#live-map-layout")).to_be_hidden()
        page.select_option("#case", "metr")
        expect(page.locator("#evidence-tools-label")).to_be_hidden()
        expect(page.locator("#network")).to_be_visible()
        assert not errors, errors
        browser.close()
        server.shutdown()
        print(
            "Browser walkthrough, keyboard inspector and downloaded Relate store passed."
        )


if __name__ == "__main__":
    main()
