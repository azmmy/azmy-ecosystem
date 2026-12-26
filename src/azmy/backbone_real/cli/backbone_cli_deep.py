import sys
import argparse
try:
    from backbone_agents.gpu.sass_inspector import SASSInspector
except ModuleNotFoundError:
    from azmy.backbone_real.gpu.sass_inspector import SASSInspector
try:
    from backbone_agents.gpu.stall_analyzer import AdvancedStallAnalyzer
except ModuleNotFoundError:
    from azmy.backbone_real.gpu.stall_analyzer import AdvancedStallAnalyzer
try:
    from backbone_agents.gpu.auto_tuner import JITAutoTuner
except ModuleNotFoundError:
    from azmy.backbone_real.gpu.auto_tuner import JITAutoTuner

def main():
    parser = argparse.ArgumentParser(description="Backbone Agents Deep SASS & Compiler CLI v2.30.1")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    gpu_parser = subparsers.add_parser("analyze-gpu", help="Analyze SASS and optimize GPU kernels")
    gpu_parser.add_argument("--input", required=True, help="Path to raw SASS disassembly file")

    args = parser.parse_args()

    if args.command == "analyze-gpu":
        print(f"[*] Reading SASS file from: {args.input}")
        try:
            with open(args.input, "r", encoding="utf-8") as f:
                raw_sass = f.read()
            
            inspector = SASSInspector(raw_sass)
            instructions = inspector.parse_instructions()
            print(f"[+] Parsed {len(instructions)} SASS instructions successfully.")

            analyzer = AdvancedStallAnalyzer(instructions)
            reports = analyzer.analyze()
            print(f"[!] Detected {len(reports)} architectural stalls/throttles.")
            for r in reports:
                print(f"    -> [{r.severity}] {r.stall_type} at Addr {r.affected_address}: {r.recommendation}")

            tuner = JITAutoTuner(reports)
            config = tuner.optimize()
            print(f"[✔] JIT Auto-Tuner Applied Config (v2.30.1 Secured):")
            print(f"    - Block Size: {config.block_size}")
            print(f"    - Max Registers: {config.max_registers}")
            print(f"    - Shared Memory Tiling: {config.use_shared_memory_tiling}")

        except Exception as e:
            print(f"[Error] Failed to process GPU pipeline: {e}")
            sys.exit(1)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
