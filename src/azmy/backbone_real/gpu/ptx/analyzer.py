"""
PTX Stall and Hazard Analyzer.
Strictly lazy-loaded, no heavy dependencies.
"""
import re
from typing import List, Dict, Any
from .instructions import PTXKernel, parse_ptx_code

def analyze_stalls(kernel: PTXKernel) -> Dict[str, Any]:
    """Analyzes a PTX kernel for potential stalls and hazards (e.g., Load-Use)."""
    hazards = []
    reg_last_seen = {}
    
    for i, inst in enumerate(kernel.instructions):
        dest_reg = None
        if inst.operands and inst.operands[0].startswith('%') and not inst.operands[0].startswith('['):
            dest_reg = inst.operands[0]
            
        read_regs = [op for op in inst.operands if op.startswith('%') and not op.startswith('[')]
        for op in inst.operands:
            bracket_match = re.search(r'\[(%[\w]+)', op)
            if bracket_match:
                read_regs.append(bracket_match.group(1))
                
        for reg in read_regs:
            if reg in reg_last_seen:
                distance = i - reg_last_seen[reg]
                if distance <= 2:
                    hazards.append({
                        "type": "Load-Use Hazard",
                        "instruction": inst.raw_line,
                        "line_number": inst.line_number,
                        "register": reg,
                        "distance": distance,
                        "severity": "High" if distance == 1 else "Medium"
                    })
                    
        if inst.opcode == 'bar':
            if i > 0:
                prev_inst = kernel.instructions[i-1]
                if 'ld' in prev_inst.opcode or 'st' in prev_inst.opcode:
                    hazards.append({
                        "type": "Barrier Hazard",
                        "instruction": inst.raw_line,
                        "line_number": inst.line_number,
                        "details": "Barrier immediately follows memory operation",
                        "severity": "Medium"
                    })
                    
        if dest_reg:
            reg_last_seen[dest_reg] = i
            
    return {
        "kernel_name": kernel.name,
        "total_instructions": len(kernel.instructions),
        "hazards_found": len(hazards),
        "hazards": hazards
    }

def analyze_ptx_code(ptx_code: str) -> List[Dict[str, Any]]:
    """High-level API to parse and analyze PTX code for stalls."""
    return [analyze_stalls(k) for k in parse_ptx_code(ptx_code)]
