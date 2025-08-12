import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict


class JsonStore:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.config_dir = self.data_dir / "config"
        self.state_dir = self.data_dir / "state"
        
        # Ensure directories exist
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.state_dir.mkdir(parents=True, exist_ok=True)
    
    def load_config(self, filename: str) -> Dict[str, Any]:
        filepath = self.config_dir / f"{filename}.json"
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file {filepath} not found")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in {filepath}: {e}")
    
    def save_config(self, filename: str, data: Dict[str, Any]) -> None:
        filepath = self.config_dir / f"{filename}.json"
        self._atomic_write(filepath, data)
    
    def load_state(self, filename: str) -> Dict[str, Any]:
        filepath = self.state_dir / f"{filename}.json"
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {}
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in {filepath}: {e}")
    
    def save_state(self, filename: str, data: Dict[str, Any]) -> None:
        filepath = self.state_dir / f"{filename}.json"
        self._atomic_write(filepath, data)
    
    def _atomic_write(self, filepath: Path, data: Dict[str, Any]) -> None:
        with tempfile.NamedTemporaryFile(
            mode='w',
            encoding='utf-8',
            dir=filepath.parent,
            delete=False,
            suffix='.tmp'
        ) as tmp_file:
            json.dump(data, tmp_file, indent=2, ensure_ascii=False)
            tmp_file_name = tmp_file.name
        
        # Atomic rename
        os.rename(tmp_file_name, filepath)
    
    def load_all_configs(self) -> Dict[str, Dict[str, Any]]:
        configs = {}
        config_files = ['roles', 'policies', 'tools', 'raci', 'agents']
        
        for config_name in config_files:
            try:
                configs[config_name] = self.load_config(config_name)
            except (FileNotFoundError, ValueError) as e:
                print(f"Warning: Failed to load {config_name}.json: {e}")
                configs[config_name] = {}
        
        return configs
    
    def load_all_state(self) -> Dict[str, Dict[str, Any]]:
        state = {}
        state_files = ['shared_memory', 'status_snapshot']
        
        for state_name in state_files:
            state[state_name] = self.load_state(state_name)
        
        return state


# Global instance
store = JsonStore()