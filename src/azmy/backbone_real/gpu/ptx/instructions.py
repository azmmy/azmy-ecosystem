"""
PTX Instruction Parser and Data Models.
Strictly lazy-loaded, no heavy dependencies.
"""
import re
from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class PTXInstruction:
    """Represents a single parsed PTX instruction."""
    opcode: str
    predicates: List[str] = field(default_factory=list)
    types: List[str] = field(default_factory=list)
    operands: List[str] = field(default_factory=list)
    raw_line: str = ""
    line_number: int = 0

@dataclass
class PTXKernel:
    """Represents a parsed PTX kernel (function)."""
    name: str
    parameters: List[str] = field(default_factory=list)
    registers: int = 0
    shared_memory: int = 0
    instructions: List[PTXInstruction] = field(default_factory=list)
    raw_code: str = ""

def parse_instruction(line: str, line_num: int) -> Optional[PTXInstruction]:
    line = line.strip()
    if not line or line.startswith('//') or line.startswith('.'):
        return None
    
    if line.endswith(';'):
        line = line[:-1].strip()
        
    # Fixed regex to match predicates like @%p1 (includes % character)
    pred_match = re.match(r'^(@%?\w+)\s+(.*)$', line)
    predicate = []
    if pred_match:
        predicate = [pred_match.group(1)]
        line = pred_match.group(2)
        
    inst_match = re.match(r'^([a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z0-9_]+)*)\s+(.*)$', line)
    if inst_match:
        full_opcode = inst_match.group(1)
        parts = full_opcode.split('.')
        return PTXInstruction(
            opcode=parts[0],
            predicates=predicate,
            types=parts[1:],
            operands=[op.strip() for op in inst_match.group(2).split(',')],
            raw_line=line,
            line_number=line_num
        )
    return None

def parse_ptx_code(ptx_code: str) -> List[PTXKernel]:
    """Parses raw PTX code into a list of PTXKernel objects using heuristic analysis."""
    kernels = []
    lines = ptx_code.split('\n')
    current_kernel = None
    current_instructions = []
    in_kernel_params = False
    param_buffer = ""
    
    for line_num, line in enumerate(lines, 1):
        raw_line = line
        line = re.sub(r'//.*$', '', line).strip()
        if not line:
            continue
            
        if in_kernel_params:
            param_buffer += " " + line
            if ')' in line:
                in_kernel_params = False
                match = re.match(r'\.visible\s+\.entry\s+(\w+)\s*\((.*)\)', param_buffer, re.IGNORECASE)
                if match:
                    current_kernel = PTXKernel(
                        name=match.group(1),
                        parameters=[p.strip() for p in match.group(2).split(',') if p.strip()],
                        raw_code=raw_line
                    )
                    current_instructions = []
            continue
            
        if '.visible' in line and '.entry' in line:
            if ')' in line:
                match = re.match(r'\.visible\s+\.entry\s+(\w+)\s*\((.*)\)', line, re.IGNORECASE)
                if match:
                    current_kernel = PTXKernel(
                        name=match.group(1),
                        parameters=[p.strip() for p in match.group(2).split(',') if p.strip()],
                        raw_code=raw_line
                    )
                    current_instructions = []
            else:
                in_kernel_params = True
                param_buffer = line
            continue
            
        if current_kernel is not None:
            # Fixed ret detection to handle 'ret;' and 'ret' variations
            if line == '}' or line.startswith('ret;') or line.startswith('ret ') or line == 'ret':
                current_kernel.instructions = current_instructions
                kernels.append(current_kernel)
                current_kernel = None
                current_instructions = []
                continue
                
            inst = parse_instruction(line, line_num)
            if inst:
                current_instructions.append(inst)
                
    if current_kernel is not None:
        current_kernel.instructions = current_instructions
        kernels.append(current_kernel)
        
    return kernels
