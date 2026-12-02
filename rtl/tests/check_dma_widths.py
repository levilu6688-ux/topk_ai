"""Optional pyslang syntax/elaboration check; this does not execute HDL."""
import argparse
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pyslang-path", type=Path)
    args = parser.parse_args()
    if args.pyslang_path:
        sys.path.insert(0, str(args.pyslang_path.resolve()))
    import pyslang as slang

    rtl = Path(__file__).resolve().parents[1]
    compilation = slang.ast.Compilation()
    trees = [slang.syntax.SyntaxTree.fromFile(str(path)) for path in
             (rtl / "npu_topk_core.sv", rtl / "tests/npu_topk_core_tb.sv")]
    for tree in trees:
        compilation.addSyntaxTree(tree)
    pairs = [(128, 128), (128, 256), (256, 128), (256, 256),
             (256, 512), (512, 256), (512, 512), (1024, 1024)]
    instances = [
        f"npu_topk_core_tb #(.RDMA_DATA_WIDTH({rd}), .WDMA_DATA_WIDTH({wd})) t{i}();"
        for i, (rd, wd) in enumerate(pairs)
    ]
    instances += ["npu_topk_core_tb #(.DMA_DATA_WIDTH(512)) common_width();"]
    wrapper = "`timescale 1ns/1ps\nmodule dma_width_elab;\n" + "\n".join(instances) + "\nendmodule"
    compilation.addSyntaxTree(slang.syntax.SyntaxTree.fromText(wrapper))
    diagnostics = compilation.getAllDiagnostics()
    print(slang.DiagnosticEngine.reportAll(trees[0].sourceManager, diagnostics))
    errors = sum(d.isError() for d in diagnostics)
    print(f"DMA width elaboration: {len(instances)} configurations, "
          f"{errors} errors, {len(diagnostics)} diagnostics (not HDL simulation)")
    return int(bool(diagnostics))


if __name__ == "__main__":
    sys.exit(main())
