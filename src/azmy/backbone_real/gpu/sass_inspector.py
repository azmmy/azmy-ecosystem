import re
from dataclasses import dataclass
from typing import List

@dataclass(frozen=True)
class SASSInstruction:
    address: str
    opcode: str
    predicated: bool
    arguments: List[str]

class SASSInspector:
    def __init__(self, raw_sass_output: str):
        if not raw_sass_output or not raw_sass_output.strip():
            raise ValueError("[Error] SASS disassembly output is empty.")
        self.raw_sass_output = raw_sass_output

    def parse_instructions(self) -> List[SASSInstruction]:
        instructions = []
        try:
            for line in self.raw_sass_output.splitlines():
                line = line.strip()
                if not line or line.startswith("//") or line.startswith("---"):
                    continue
                
                addr_match = re.search(r'/\*\s*([0-9a-fA-F]+)\s*\*/', line)
                addr = addr_match.group(1) if addr_match else "0000"

                clean_line = re.sub(r'/\*.*?\*/', '', line).strip()
                if not clean_line:
                    continue

                parts = clean_line.split()
                if parts:
                    opcode = parts[0]
                    args = [p.strip(",") for p in parts[1:]]
                    instructions.append(
                        SASSInstruction(
                            address=addr,
                            opcode=opcode,
                            predicated="@" in opcode,
                            arguments=args
                        )
                    )
        except Exception as e:
            raise RuntimeError(f"[Error] Failed to parse SASS instructions: {e}")
        return instructions
