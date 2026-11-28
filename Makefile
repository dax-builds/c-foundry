.PHONY: test

test:
	python3 -m unittest discover -s tests -v

.PHONY: release-check

release-check:
	./start.sh --doctor
	C_FOUNDRY_REQUIRE_PRODUCTION=1 python3 -m unittest discover -s tests -v
