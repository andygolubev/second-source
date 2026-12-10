"""One local process serves each investigation from a checkpointed Relate file."""

import io
import os
import re
from datetime import date
from pathlib import Path

from flask import Flask, abort, jsonify, redirect, render_template, request, send_file, url_for
from .comparison import compare_sources
from .reading import next_sources
from .news import NEWS_CASES, news_view
from .graph import ROOT, LOCK, SEEDS, connection, view, catalog, dependents, filters, rows, query


GALLERY = {
    "gallery-olympic-beds": (
        "The Olympic cardboard bed rumor",
        "Follow the claim from Tokyo to Paris. Compare why organizers chose cardboard with what athletes actually showed on camera.",
    ),
    "gallery-apophis": (
        "How Apophis came off the risk list",
        "Read the changing odds for Apophis. Which encounter were astronomers talking about each time they revised the risk?",
    ),
}
# Earlier snapshots still open from bookmarks and existing downloads.
GALLERY_CASES = GALLERY.keys() | {"gallery-fda", "gallery-parker"}


def create_app(directory=None, live=False, *, reference_fixtures=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 8192
    data = Path(directory or os.environ.get("SECOND_SOURCE_DATA", ROOT / "data"))
    data.mkdir(parents=True, exist_ok=True)
    if reference_fixtures is None:
        reference_fixtures = os.environ.get("SECOND_SOURCE_REFERENCE_FIXTURES") == "1"
    news_cases = NEWS_CASES if reference_fixtures else ("elmo",)
    evidence_cases = SEEDS if reference_fixtures else ("metr", "social", "higgs", "m87")
    live_pattern = re.compile(r"live-[0-9a-f]{32}")

    def store(case, *, include_news=False):
        prepared = (*evidence_cases, *news_cases) if include_news else evidence_cases
        if not isinstance(case, str):
            abort(404)
        if case in GALLERY_CASES:
            path = ROOT / "fixtures" / "gallery" / (case + ".rl")
        elif case in prepared:
            path = (data if reference_fixtures else ROOT / "fixtures") / (case + ".rl")
            if not path.is_file():
                path = ROOT / "fixtures" / (case + ".rl")
        elif live_pattern.fullmatch(case):
            path = data / (case + ".rl")
        else:
            abort(404)
        if not path.is_file():
            abort(404)
        return path

    def map_data(case):
        if case not in news_cases:
            abort(404)
        with connection(store(case, include_news=True), read_only=True) as db:
            return news_view(db)

    @app.get("/")
    def index():
        case = request.args.get("case")
        if request.args.get("new") == "1" and case:
            return redirect("/?new=1")
        if not case:
            return render_template("start.html", live_enabled=live)
        if case in news_cases:
            return render_template("news.html", case=case, source_map=map_data(case), live_enabled=live,
                                   reference_fixtures=reference_fixtures)
        saved = live_pattern.fullmatch(case) and (data / (case + ".rl")).is_file()
        if not saved and case not in GALLERY_CASES and case not in evidence_cases:
            return redirect("/")
        return render_template(
            "index.html", live_reader=bool(saved) or case in GALLERY_CASES,
            gallery_example=case in GALLERY_CASES, live_enabled=live,
        )

    @app.get("/favicon.ico")
    def favicon():
        return app.send_static_file("images/favicon.ico")

    @app.get("/about")
    def about():
        return render_template("about.html")

    @app.get("/terms")
    def terms():
        return render_template("terms.html")

    @app.get("/gallery")
    def gallery():
        examples = []
        for case, (title, description) in GALLERY.items():
            with connection(store(case), read_only=True) as db:
                claim = catalog(db, "Claim")[0]
                stats = rows(db, query("gallery_sources"), claim=claim["id"])[0]
            days = sorted({date.fromisoformat(day[:10]) for day in stats["dates"] if day})
            span = (days[-1] - days[0]).days if days else 0
            examples.append({
                "id": case, "title": title, "description": description,
                "pages": stats["pages"], "passages": stats["passages"], "links": stats["links"],
                "dates": days, "stops": [(d - days[0]).days * 100 / (span or 1) for d in days],
            })
        return render_template("start.html", examples=examples, live_enabled=live)

    @app.get("/editor-challenge")
    def editor_challenge():
        aside = request.args.get("aside", "all")
        headline = request.args.get("headline", "study")
        exclusions = {"all": {}, "reuters": {"publishers": ["Reuters"]}, "study": {"studies": ["trial"]}}
        if aside not in exclusions or headline not in ("study", "job"):
            abort(404)
        passage = request.args.get("passage", "reprint-timing")
        with connection(store("metr"), read_only=True) as db:
            timing = view(db, "timing", **exclusions[aside])
            params = filters("timing", **exclusions[aside])
            eligible = {r["id"] for r in rows(db, query("supported"), **params)}
            selection = rows(db, query("trace"), **dict(params, passage=passage, limit=1))
        with connection(store("social"), read_only=True) as db:
            wording = view(db, headline)
        sources = sorted(timing["passages"], key=lambda row: (row["source"]["date"], row["source"]["publisher"]))
        by_id = {r["passage"]["id"]: r for r in sources}
        if passage not in by_id:
            abort(404)
        return render_template(
            "challenge.html", live_enabled=live, timing=timing, aside=aside,
            sources=sources, by_id=by_id, selected=by_id[passage], passage=passage, eligible=eligible,
            path=next(iter(selection), None),
            wording=wording, headline=headline, change=next(e for e in wording["wording"] if e["claim"] == headline),
        )

    @app.get("/compare")
    def compare():
        case = request.args.get("case", "metr")
        claim = request.args.get("claim", {"metr": "timing", "higgs": "boson", "m87": "ring"}.get(case, "claim"))
        first = request.args.get("first")
        second = request.args.get("second")
        if first is None and second is None:
            first, second = {("metr", "timing"): ("wire", "ars"),
                             ("higgs", "boson"): ("atlas", "cms")}.get((case, claim), (None, None))
        with connection(store(case), read_only=True) as db:
            try:
                result = compare_sources(db, claim, first, second)
            except KeyError:
                abort(404)
            except ValueError as error:
                result = compare_sources(db, claim, first)
                return render_template("compare.html", result=result, case=case, error=str(error)), 400
        return render_template("compare.html", result=result, case=case)

    def reading_result(case):
        with connection(store(case), read_only=True) as db:
            claim = request.args.get("claim")
            if claim is None:
                claims = catalog(db, "Claim")
                if not claims:
                    abort(404)
                claim = "timing" if any(c["id"] == "timing" for c in claims) else claims[0]["id"]
            try:
                return next_sources(db, claim, request.args.getlist("read"), request.args.get("goal", "datasets"))
            except KeyError:
                abort(404)
            except ValueError as error:
                abort(400, description=str(error))

    @app.get("/next-source")
    def next_source():
        if not request.args:
            return redirect(url_for("next_source", case="higgs", claim="boson", read="atlas"))
        case = request.args.get("case", "higgs")
        return render_template("next-source.html", result=reading_result(case), case=case,
                               gallery_example=case in GALLERY_CASES, live_enabled=live)

    @app.get("/api/<case>/next-source")
    def reading_api(case):
        return jsonify(reading_result(case))

    @app.get("/api/cases")
    def cases():
        entries = []
        for p in sorted(data.glob("live-*.rl")):
            if not live_pattern.fullmatch(p.stem):
                continue
            with connection(store(p.stem, include_news=True), read_only=True) as db:
                entries.append(dict(catalog(db, "Investigation")[0], id=p.stem))
        return jsonify(cases=entries, live=live)

    @app.get("/api/<case>/view")
    def investigate(case):
        if case in news_cases:
            return jsonify(map_data(case))
        with connection(store(case), read_only=True) as db:
            claims = catalog(db, "Claim")
            claim = request.args.get("claim") or (
                "timing"
                if any(c["id"] == "timing" for c in claims)
                else claims[0]["id"]
            )
            opts = {
                key: request.args.getlist(key)
                for key in ("documents", "publishers", "studies")
            }
            try:
                return jsonify(
                    view(db, claim, passage=request.args.get("passage", ""), **opts)
                )
            except KeyError:
                abort(404)

    @app.get("/api/<case>/dependencies")
    def dependencies(case):
        label = request.args.get("label", "Study")
        if label not in ("Study", "Origin"):
            abort(400)
        with connection(store(case), read_only=True) as db:
            return jsonify(dependents(db, label, request.args.get("target", "")))

    @app.get("/api/<case>/search")
    def search(case):
        term = request.args.get("q", "").strip()
        if not 0 < len(term) <= 200:
            abort(400)
        with connection(store(case), read_only=True) as db:
            return jsonify(rows(db, query("search"), query=term))

    @app.get("/api/<case>/export")
    def export(case):
        # Every connection closes on its opening thread under this same lock.
        with LOCK:
            content = store(case, include_news=True).read_bytes()
        return send_file(
            io.BytesIO(content),
            as_attachment=True,
            download_name=case + ".rl",
            mimetype="application/octet-stream",
        )

    from .live import register_live

    register_live(app, data, store, live)
    from .review import register_review

    register_review(app, store, live)
    return app


if __name__ == "__main__":
    from waitress import serve

    live = os.environ.get("SECOND_SOURCE_LIVE") == "1"
    if os.environ.get("SECOND_SOURCE_CLOUDFLARE") == "1":
        from .cloud_storage import configure_live_keys, restore

        restore(Path(os.environ["SECOND_SOURCE_DATA"]))
        live = configure_live_keys()
    serve(
        create_app(live=live),
        host=os.environ.get("SECOND_SOURCE_HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8765")),
    )
