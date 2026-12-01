.PHONY: install run test coverage lint-check docker-up docker-down

install:
	python -m pip install -r requirements-dev.txt

run:
	uvicorn app.main:app --reload

test:
	pytest -v

coverage:
	pytest --cov=app --cov-report=term-missing

lint-check:
	python -m compileall -q app tests
	pip check

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down
