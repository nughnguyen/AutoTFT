"""
Utilities for decoding TFT team planner codes.
"""
import json
import re
import sys
from pathlib import Path

def get_base_path():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS)
    return Path(__file__).parent.parent

def get_data_path():
    return get_base_path() / 'data'

class TeamCodeDecoder:
    """Decode Riot/MetaTFT team planner codes into champion names."""
    
    def __init__(self):
        data_path = get_data_path() / 'team_planner_codes.json'
        self._mappings = {}
        if data_path.exists():
            with open(data_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                for set_key, mapping_list in data.items():
                    self._mappings[set_key] = {int(item['team_planner_code']): item['display_name'] for item in mapping_list}

    def supported_suffixes(self) -> list:
        return sorted(self._mappings.keys())

    def _extract_team_code(self, raw_code: str) -> str:
        if not raw_code:
            return ""
        text = str(raw_code).strip()
        if not text:
            raise ValueError('Vui long nhap team code.')
        compact = re.sub(r'\s+', '', text)
        for suffix in sorted(self._mappings.keys(), key=len, reverse=True):
            pattern = f"([0-9a-fA-F]+{re.escape(suffix)})"
            match = re.search(pattern, compact)
            if match:
                return match.group(1)
        return compact

    def _decode_fixed_width(self, payload: str, code_map: dict, chunk_size: int) -> list:
        champions = []
        seen = set()
        for index in range(0, len(payload), chunk_size):
            chunk = payload[index:index + chunk_size]
            if len(chunk) != chunk_size:
                continue
            value = int(chunk, 16)
            if value == 0:
                continue
            name = code_map.get(value)
            if not name or name in seen:
                continue
            seen.add(name)
            champions.append(name)
        return champions

    def _decode_masked_bytes(self, payload: str, code_map: dict) -> list:
        max_code = max(code_map) if code_map else 0
        mask = 1
        while mask < max_code:
            mask = (mask << 1) | 1
            
        champions = []
        seen = set()
        for index in range(0, len(payload), 2):
            chunk = payload[index:index + 2]
            if len(chunk) != 2:
                continue
            value = int(chunk, 16) & mask
            if value == 0:
                continue
            name = code_map.get(value)
            if not name or name in seen:
                continue
            seen.add(name)
            champions.append(name)
        return champions

    def decode(self, raw_code: str) -> dict:
        team_code = self._extract_team_code(raw_code)
        if not team_code:
            raise ValueError('Vui long nhap team code.')
        normalized = re.sub(r'\s+', '', team_code)
        set_key = None
        for suffix in sorted(self._mappings.keys(), key=len, reverse=True):
            if normalized.endswith(suffix):
                set_key = suffix
                normalized = normalized[:-len(suffix)]
                break
        if not set_key:
            raise ValueError('Team code khong thuoc set duoc ho tro.')
        
        code_map = self._mappings.get(set_key, {})
        if not code_map:
            raise ValueError(f'Chua co du lieu giai ma cho {set_key}.')
        if len(normalized) < 2:
            raise ValueError('Team code khong hop le.')
            
        payload = normalized[2:]
        candidates = []
        for chunk_size in (2, 3):
            if len(payload) >= chunk_size:
                candidates.append(self._decode_fixed_width(payload, code_map, chunk_size))
        if len(payload) >= 2:
            candidates.append(self._decode_masked_bytes(payload, code_map))
            
        champions = max(candidates, key=len)
        if not champions:
            raise ValueError('Khong giai ma duoc tuong nao tu team code nay.')
            
        return {
            'set_key': set_key,
            'title': f'{set_key} Team Code',
            'champions': champions
        }
