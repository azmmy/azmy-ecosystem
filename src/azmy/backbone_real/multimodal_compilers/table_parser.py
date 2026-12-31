"""
Table Parser - محلل الجداول. Zero external dependencies.
"""
import csv
import io
import re
from typing import List, Dict

class TableParser:
    def parse_markdown_table(self, markdown_table: str) -> List[Dict[str, str]]:
        lines = [line.strip() for line in markdown_table.strip().split('\n') if line.strip()]
        if len(lines) < 2:
            return []
        headers = [h.strip() for h in lines[0].strip('|').split('|')]
        data_lines = lines[2:] if len(lines) > 2 and re.match(r'^[\-\|: ]+$', lines[1]) else lines[1:]
        result = []
        for line in data_lines:
            values = [v.strip() for v in line.strip('|').split('|')]
            result.append({headers[i]: (values[i] if i < len(values) else "") for i in range(len(headers))})
        return result

    def parse_csv_text(self, csv_text: str) -> List[Dict[str, str]]:
        return [row for row in csv.DictReader(io.StringIO(csv_text))]
