# Repository-local Xrun wrapper

This directory contains the Xrun/VCS regression wrapper used by
`lzax_unpack_verify`. It is maintained in the verification repository so runs
do not depend on a separately installed shared wrapper.

After `bootenv` loads the IP environment:

```csh
echo $TOOLS_HOME
alias xr
xr -ln
xr -n test_unpack_smoke -fo
xr -n test_unpack_smoke -w
```

Expected tool root:

```text
${PROJ_DIR}/xrun
```

Local behavior differences from the shared baseline:

- Python entrypoints use `/usr/bin/env python3`.
- Missing `colorlog`, `colorama`, or `tqdm` only disables colored/progress
  output; it does not prevent the flow from starting.
- `-w` and `-wf` enable both the TDL `WAVE` condition and runtime FSDB dump.
- `-st` and `-et` emit `FSDBSTARTTIME` and `FSDBSTOPTIME`, matching
  `lzax_unpack_verify/verify/testtop/wave_dump.sv`.

The command-line interface and TDL phase ownership remain compatible with the
baseline documented in the repository-local `Xrun使用手册.md`.
