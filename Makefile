# Makefile to automate some tools
SHELL=/bin/bash
PATH := $(shell python -c "import sysconfig; print(sysconfig.get_path('scripts'))"):$(PATH)

PY_PLATFORM := $(shell python -c "import sysconfig; print(sysconfig.get_platform())")
PRE_COMMIT_OPTIONS := --show-diff-on-failure --color=always --all-files --hook-stage=manual --no-progress

COV_TMPDIR := $(shell mktemp -d)

.PHONY: all
all: install

.PHONY: prek
prek: install
	@(prek run $(PRE_COMMIT_OPTIONS) || true) | more
	@prek cache gc -q

.PHONY: pylint
pylint:
	uvx pylint -j 0 cx_Freeze

.PHONY: clean
clean: uninstall
	@$(MAKE) -C doc clean
	@rm -rf build dist wheelhouse .coverage*
	@rm -f src/*/bases/*-cpython-3* src/*/legacy/*-cpython-3*
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@find . -type f -name "*.py[co]" -delete
	@prek cache clean -q

.PHONY: install
install:
	./ci/install-tools.sh --dev
	if ! [ -f .git/hooks/pre-commit ]; then\
		prek install --install-hooks --overwrite -t pre-commit;\
	fi

.PHONY: uninstall
uninstall:
	@prek uninstall -q
	@rm -f .git/hooks/pre-commit

.PHONY: update
update: install
	prek update --freeze
	$(MAKE) prek

.PHONY: html
html:
	@if [ -f .git/hooks/pre-commit ]; then\
		prek run blacken-docs $(PRE_COMMIT_OPTIONS);\
		prek run build-docs $(PRE_COMMIT_OPTIONS);\
	else\
		$(MAKE) -C doc html;\
	fi
	@echo -n "Wrote HTML documentation to "
	@echo -e "\e]8;;file://$(PWD)/build/doc/html/index.html\e\\\build/doc/html\e]8;;\e\\"

.PHONY: doc
doc:
	$(MAKE) -C doc html
	$(MAKE) -C doc epub
	$(MAKE) -C doc pdf

.PHONY: wheel
wheel:
	./ci/build-wheel.sh --install

.PHONY: tests
tests:
	./ci/install-tools.sh --tests
	@rm -rf build dist wheelhouse
	./ci/build-wheel.sh --install
	cp pyproject.toml "$(COV_TMPDIR)"/
	cp -a samples "$(COV_TMPDIR)"/
	cp -a tests "$(COV_TMPDIR)"/
	cp -a wheelhouse "$(COV_TMPDIR)"/
	cd "$(COV_TMPDIR)" && (\
	pytest -rpfEsXx -nauto --dist=loadfile tests/test_*.py tests/stdlib/test_*.py ||\
	pytest --last-failed --last-failed-no-failures none -s || true) && (\
	pytest -rpfEsXx -nauto --dist=loadfile tests/hooks/test_*.py ||\
	pytest --last-failed --last-failed-no-failures none -s || true)

.PHONY: cov
cov:
	./ci/install-tools.sh --tests
	@rm -rf build dist wheelhouse
	./ci/build-wheel.sh --install
	cp pyproject.toml "$(COV_TMPDIR)"/
	cp -a samples "$(COV_TMPDIR)"/
	cp -a tests "$(COV_TMPDIR)"/
	cp -a wheelhouse "$(COV_TMPDIR)"/
	cd "$(COV_TMPDIR)" && (\
	coverage run -m pytest -rpfEsXx -nauto --dist=loadfile tests/test_*.py tests/stdlib/test_*.py ||\
	coverage run -m pytest --last-failed --last-failed-no-failures none -s || true) && (\
	coverage run -m pytest -rpfEsXx -nauto --dist=loadfile --durations=20 tests/hooks/test_*.py ||\
	coverage run -m pytest --last-failed --last-failed-no-failures none -s || true)
	coverage combine --keep --quiet -a "$(COV_TMPDIR)"/
	coverage report
	coverage html
