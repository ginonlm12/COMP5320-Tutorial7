.PHONY: test cov mutation verify init pack

test:
	uv run pytest -q

cov:
	uv run pytest --cov=src/service --cov-branch --cov-report=term-missing --cov-fail-under=90

mutation:
	uv run python tools/t7.py mutation

# All gates in one command. Run `make mutation` separately and check the score.
verify: test cov

init:
	uv run python tools/t7.py init

pack:
	uv run python tools/t7.py pack
