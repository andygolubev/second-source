"""Read-only interactions shared by local and signed-out release checks."""

import re
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect

from second_source.graph import connection, counts, filters


def check_editor(browser, base):
    for width in (1280, 390):
        mobile = width == 390
        context = browser.new_context(viewport={"width": width, "height": 820}, has_touch=mobile,
                                      reduced_motion="reduce" if mobile else "no-preference")
        context.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "/")
        page.get_by_role("link", name="Compare two sources").click()
        expect(page.locator("[data-gain]")).to_have_attribute("data-gain", "0")
        page.get_by_role("link", name="Higgs discovery").click()
        expect(page.locator("[data-gain]")).to_have_attribute("data-gain", "1")
        page.get_by_label("Start with").select_option("cern")
        page.get_by_role("button", name="Compare sources").press("Enter")
        expect(page.locator("[data-gain]")).to_have_attribute("data-gain", "0")
        expect(page.locator("#result")).to_contain_text("2 across both")
        page.get_by_role("link", name="Traced").last.click()
        expect(page.locator(".proof:target")).to_contain_text("CMS")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.goto(base + "/")
        page.get_by_role("link", name="Try the 30-second editor challenge").click()
        digits = page.locator("[data-count]")
        expect(digits).to_have_text(["5", "1", "1"])
        expect(page.locator("#source-detail")).to_contain_text("Reuters byline")
        page.locator("#aside-reuters").press("Space")
        expect(digits).to_have_text(["4", "1", "1"])
        expect(page.locator("#source-detail")).to_contain_text("no eligible path")
        page.locator("#source-ars-timing").click()
        expect(page.locator(".ch-path li").first).to_have_text("Ars Technica")
        page.locator("#aside-all").click()
        expect(digits).to_have_text(["5", "1", "1"])
        page.locator("#aside-study").click()
        expect(digits).to_have_text(["5", "0", "0"])
        page.locator("#headline-job").click()
        expect(page.locator("#word-outcome")).to_contain_text("0 verified origins")
        expect(page.locator(".ch-quote-pair mark")).to_have_text(["19% slower", "worse at your job"])
        expect(digits).to_have_text(["5", "0", "0"])
        page.reload()
        expect(page.locator("#headline-job")).to_have_attribute("aria-pressed", "true")
        page.locator("#aside-all").click()
        expect(digits).to_have_text(["5", "1", "1"])
        page.go_back()
        expect(digits).to_have_text(["5", "0", "0"])
        page.locator("#aside-all").click()
        expect(digits).to_have_text(["5", "1", "1"])
        page.locator("#timing-receipt summary").click()
        note = page.locator("#timing-note")
        note.locator("[data-copy]").click()
        expect(note.get_by_role("status")).to_contain_text("copied")
        copied = page.evaluate("navigator.clipboard.readText()")
        assert note.locator("[data-sentence]").inner_text() in copied
        assert note.locator("[data-source]").get_attribute("href") in copied
        assert "3 reporting sources" in copied and "Separate replication" in copied
        # Exercise denial from the browser while leaving the normal copy path intact.
        if mobile:
            page.evaluate("Object.defineProperty(navigator, 'clipboard', {configurable:true, value:undefined})")
            note.locator("[data-copy]").tap()
            expect(note.locator("textarea")).to_be_focused()
            expect(note.locator("textarea")).to_have_value(copied)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        with TemporaryDirectory() as tmp:
            with page.expect_download() as dl:
                page.get_by_role("link", name="Download the timing .rl").click()
            path = Path(tmp) / "challenge.rl"
            dl.value.save_as(path)
            with connection(path, read_only=True) as db:
                assert counts(db, filters("timing")) == {"documents": 5, "measurements": 1, "origins": 1}
        page.get_by_role("link", name="Explore the newsroom timeline").click()
        expect(page.locator(".copy:visible")).to_have_count(22)
        group = page.locator("#group-editions")
        group.press("Enter")
        expect(page.locator(".copy:visible")).to_have_count(0)
        expect(page.locator(".credited-editions:visible summary")).to_have_text("22 credited editions")
        expect(page.locator('#news-board [data-kind="report"]:visible')).to_have_count(3)
        expect(page.locator('#news-board [data-kind="tweet"]:visible')).to_have_count(2)
        page.locator(".credited-editions:visible summary").press("Enter")
        editions = page.locator(".folded-list .copy:visible")
        expect(editions).to_have_count(22)
        editions.filter(has_text="Iowa Public Radio").press("Enter")
        expect(page.locator("#name")).to_have_text("Iowa Public Radio")
        expect(page.locator("#result-note [data-citation]")).to_contain_text("Iowa Public Radio")
        expect(page.locator("#result-note [data-coverage]")).to_contain_text("3 reporting sources")
        page.reload()
        expect(editions).to_have_count(22)
        expect(page.locator("#name")).to_have_text("Iowa Public Radio")
        group.click()
        expect(page.locator(".edition-group .copy:visible")).to_have_count(22)
        expect(page.locator("#name")).to_have_text("Iowa Public Radio")
        group.click()
        page.locator("#news-play").click()
        expect(page.locator("#edition-status")).to_contain_text("No credited editions")
        expect(page.locator(".credited-editions:visible summary")).to_have_text("22 credited editions", timeout=10000)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.goto(base + "/?case=gallery-apophis")
        result = page.locator("#result-note")
        expect(result.locator("[data-source]")).to_have_attribute("href", re.compile("^https?://"))
        result.locator("[data-inspect]").click()
        expect(page.locator("#reader-passage blockquote")).to_contain_text(result.locator("[data-quote]").inner_text())
        page.goto(base + "/#how-it-works")
        video = page.locator("#how-it-works video")
        if video.evaluate("v => !!v.canPlayType('video/mp4; codecs=avc1.42E01E')"):
            video.evaluate("""async v => {
                v.muted = true;
                v.querySelector('track').track.mode = 'showing';
                await v.play();
            }""")
            page.wait_for_function("document.querySelector('video').currentTime > .4")
            assert video.evaluate("v => v.duration >= 90 && v.duration <= 110 && v.videoWidth === 1280")
            page.wait_for_function("document.querySelector('video track').track.cues?.length > 15")
            video.evaluate("v => { v.pause(); const c=v.querySelector('track').track.cues[12]; v.currentTime=(c.startTime+c.endTime)/2; }")
            page.wait_for_function("!document.querySelector('video').seeking && document.querySelector('video track').track.activeCues.length > 0")
        assert not errors, errors
        context.close()
    # These controls also submit ordinary GET forms before JavaScript loads.
    plain = browser.new_context(java_script_enabled=False)
    page = plain.new_page()
    page.goto(base + "/editor-challenge")
    page.locator("#aside-reuters").press("Space")
    expect(page.locator("[data-count]")).to_have_text(["4", "1", "1"])
    page.locator("#headline-job").click()
    expect(page.locator("#word-outcome")).to_contain_text("0 verified origins")
    expect(page.locator("#aside-reuters")).to_have_attribute("aria-pressed", "true")
    plain.close()
