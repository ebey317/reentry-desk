.PHONY: install test server bridge clean

install:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt

test:
	.venv/bin/python -m pytest tests/

server:
	.venv/bin/python server.py

bridge:
	.venv/bin/python http_bridge.py

clean:
	rm -rf .venv __pycache__ tests/__pycache__ .pytest_cache
