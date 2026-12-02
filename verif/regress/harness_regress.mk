HARNESS_CASELIST ?= $(CURDIR)/caselists/smoke.caselist
HARNESS_RUNS_DIR ?= $(CURDIR)/results/regress
HARNESS_SEED     ?= auto
HARNESS_JOBS     ?= 1
HARNESS_TIMEOUT  ?= 600

.PHONY: regress collect rerun-failed

regress: compile
	python3 $(CURDIR)/run_regression.py \
	  --caselist $(HARNESS_CASELIST) --runs-dir $(HARNESS_RUNS_DIR) \
	  --seed $(HARNESS_SEED) --jobs $(HARNESS_JOBS) --timeout $(HARNESS_TIMEOUT) \
	  -- $(SIM_CMD)
	python3 $(CURDIR)/collect_results.py \
	  --caselist $(HARNESS_CASELIST) --runs-dir $(HARNESS_RUNS_DIR)

collect:
	python3 $(CURDIR)/collect_results.py \
	  --caselist $(HARNESS_CASELIST) --runs-dir $(HARNESS_RUNS_DIR)

rerun-failed: compile
	@if [ ! -s $(HARNESS_RUNS_DIR)/failed.caselist ]; then \
	  echo "No failed tests to rerun"; \
	else \
	  python3 $(CURDIR)/run_regression.py \
	    --caselist $(HARNESS_RUNS_DIR)/failed.caselist \
	    --runs-dir $(HARNESS_RUNS_DIR)_rerun \
	    --seed-file $(HARNESS_RUNS_DIR)/batch_seed.txt \
	    --jobs $(HARNESS_JOBS) --timeout $(HARNESS_TIMEOUT) -- $(SIM_CMD); \
	  python3 $(CURDIR)/collect_results.py \
	    --caselist $(HARNESS_RUNS_DIR)/failed.caselist \
	    --runs-dir $(HARNESS_RUNS_DIR)_rerun; \
	fi
