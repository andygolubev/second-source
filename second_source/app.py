"""One local process serves each investigation from a checkpointed Relate file."""

import io
import os
import re
import tempfile
import shutil
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_file
from .graph import ROOT, LOCK, SEEDS, connection, view, catalog, dependents, rows, query


def create_app(directory=None, live=False):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 8192
    data = Path(directory or os.environ.get("SECOND_SOURCE_DATA", ROOT / "data"))
    data.mkdir(parents=True, exist_ok=True)
    for name in SEEDS:
        target = data / (name + ".rl")
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=data) as tmp:
                staged = Path(tmp) / target.name
                shutil.copyfile(ROOT / "fixtures" / target.name, staged)
                os.replace(staged, target)

    live_pattern = re.compile(r"live-[0-9a-f]{32}")

    def store(case):
        if not isinstance(case, str) or (case not in SEEDS and not live_pattern.fullmatch(case)):
            abort(404)
        p = data / (case + ".rl")
        if not p.is_file():
            abort(404)
        return p

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/cases")
    def cases():
        entries = []
        for p in sorted(data.glob("*.rl")):
            if p.stem not in SEEDS and not live_pattern.fullmatch(p.stem):
                continue
            with connection(store(p.stem)) as db:
                entries.append(dict(catalog(db, "Investigation")[0], id=p.stem))
        return jsonify(cases=entries, live=live)

    @app.get("/api/<case>/view")
    def investigate(case):
        with connection(store(case)) as db:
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
        with connection(store(case)) as db:
            return jsonify(dependents(db, label, request.args.get("target", "")))

    @app.get("/api/<case>/search")
    def search(case):
        term = request.args.get("q", "").strip()
        if not 0 < len(term) <= 200:
            abort(400)
        with connection(store(case)) as db:
            return jsonify(rows(db, query("search"), query=term))

    @app.get("/api/<case>/export")
    def export(case):
        # Every connection closes on its opening thread under this same lock.
        with LOCK:
            content = store(case).read_bytes()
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

    serve(
        create_app(live=os.environ.get("SECOND_SOURCE_LIVE") == "1"),
        host=os.environ.get("SECOND_SOURCE_HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8765")),
    )
