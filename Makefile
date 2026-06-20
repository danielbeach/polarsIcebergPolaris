.PHONY: up demo shell logs down clean

up:
	docker compose up -d --build --wait minio setup-bucket polaris polaris-setup

demo: up
	docker compose run --build --rm client

shell: up
	docker compose run --build --rm client python

logs:
	docker compose logs -f

down:
	docker compose down

clean:
	docker compose down -v --remove-orphans
