.PHONY: reset-cases demo auth-init live test verify stop browser benchmark seed docker-demo docker-live docker-stop

demo:
	uv run --frozen python -m scripts.server demo

auth-init:
	python3 scripts/auth_init.py

live: auth-init
	uv run --frozen python -m scripts.server live

stop:
	uv run --frozen python -m scripts.server stop

reset-cases:
	uv run --frozen python -m scripts.archive_cases

test:
	uv run --frozen python -m unittest discover -s tests -v

verify: test
	uv run --frozen python scripts/experiment.py
	uv run --frozen python -m second_source.cli inspect fixtures/metr.rl timing

browser:
	uv run --frozen --group browser python -m scripts.browser_check

benchmark:
	uv run --frozen python -m scripts.benchmark

seed:
	uv run --frozen python -m second_source.cli seed m87 fixtures/m87.rl
	uv run --frozen python -m second_source.cli seed higgs fixtures/higgs.rl
	uv run --frozen python -m second_source.cli seed elmo fixtures/elmo.rl
	uv run --frozen python -m second_source.cli seed star fixtures/star.rl
	uv run --frozen python -m second_source.cli seed metr fixtures/metr.rl
	uv run --frozen python -m second_source.cli seed synthetic fixtures/synthetic.rl
	uv run --frozen python -m second_source.cli seed social fixtures/social.rl

docker-demo:
	docker compose up --build -d

docker-live: auth-init
	docker compose -f compose.yaml -f compose.live.yaml up --build -d

docker-stop:
	docker compose down

.PHONY: portfolio
portfolio:
	mkdir -p deploy/cloudflare/dist/static/images deploy/cloudflare/dist/static/media deploy/cloudflare/dist/static/fonts
	cp deploy/cloudflare/portfolio/* deploy/cloudflare/dist/
	cp second_source/static/images/favicon.svg second_source/static/images/paper-trail.webp deploy/cloudflare/dist/static/images/
	cp second_source/static/media/how-it-works.* deploy/cloudflare/dist/static/media/
	cp second_source/static/fonts/barlow-condensed-* deploy/cloudflare/dist/static/fonts/
