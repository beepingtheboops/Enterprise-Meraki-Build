.PHONY: install validate test lint plan bom diagrams artifacts tf-validate all

install:
	pip install -e ".[dev]"

validate:
	meraki-build validate

test:
	pytest -q

lint:
	ruff check .

plan:
	meraki-build plan

bom:
	meraki-build bom --out docs/hardware-bom.md

# Regenerate every committed artifact from the design (run before committing).
artifacts:
	meraki-build export --out build/design.json
	meraki-build bom --out docs/hardware-bom.md
	meraki-build diagram --fenced --out docs/diagrams/org-fabric.md
	@for s in HQ1 DC2 BR1 BR2 WH1; do \
		meraki-build diagram --site $$s --fenced --out docs/diagrams/site-$$s.md; \
	done

tf-validate:
	meraki-build export --out build/design.json
	terraform -chdir=terraform fmt -check -recursive
	terraform -chdir=terraform init -backend=false -input=false
	terraform -chdir=terraform validate

all: lint test validate artifacts
