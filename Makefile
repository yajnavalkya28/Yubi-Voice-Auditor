export PYTHONPATH := src
.PHONY: run test bench docker
run: test
	python3 -m voiceaudit demo
test:
	python3 -m unittest -v tests.test_invariants
bench:
	python3 -m voiceaudit bench -n 100000
docker:
	docker build -t voiceaudit . && docker run --rm voiceaudit
