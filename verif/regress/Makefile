VCS      ?= vcs
VLOGAN   ?= vlogan
SIMV     ?= $(CURDIR)/simv_topk
TEST     ?= topk_smoke_test
SEED     ?= 1
COMMON   := -full64 -sverilog -ntb_opts uvm-1.2 -timescale=1ns/1ps
DEBUG    := -kdb -debug_access+all -assert svaext
DUT_FLAG := $(if $(filter 1,$(DUT)),+define+TOPK_DUT_RTL,)
SIM_CMD  := $(SIMV) +UVM_TESTNAME={test} +ntb_random_seed={seed}

.PHONY: help compile run clean

help:
	@echo "make compile              compile/elaborate with the proxy DUT"
	@echo "make compile DUT=1        compile/elaborate the reviewed RTL"
	@echo "make run TEST=<t> SEED=<n>"
	@echo "make regress HARNESS_JOBS=<n> HARNESS_SEED=<n|auto>"
	@echo "make rerun-failed HARNESS_SEED=<original-seed>"

compile:
	$(VLOGAN) $(COMMON) $(DEBUG) $(DUT_FLAG) -f ../filelist/rtl.f -f ../filelist/tb.f
	$(VCS) $(COMMON) $(DEBUG) $(DUT_FLAG) topk_tb_top -o $(SIMV)

run: compile
	$(SIMV) +UVM_TESTNAME=$(TEST) +ntb_random_seed=$(SEED) -l $(TEST)_$(SEED).log

clean:
	rm -rf csrc simv_topk simv_topk.daidir ucli.key *.log *.vpd *.fsdb results

include harness_regress.mk
