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


def main():
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        server = make_server("127.0.0.1", 0, create_app(tmp))
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(
            executable_path=os.environ.get("BROWSER_PATH") or None
        )
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"http://127.0.0.1:{server.server_port}")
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
        assert not errors, errors
        browser.close()
        server.shutdown()
        print(
            "Browser walkthrough, keyboard inspector and downloaded Relate store passed."
        )


if __name__ == "__main__":
    main()
