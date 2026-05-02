import os
import subprocess
import sys
from pathlib import Path

import pytest

from config import Config


class TestMainIntegration:
    
    def setup_method(self):
        self.project_root = Path(__file__).parent.parent
        self.main_py = self.project_root / "main.py"
        self.env = os.environ.copy()
        self.env.pop("OPENAI_API_KEY", None)
        self.env.pop("LLM_API_KEY", None)
    
    def test_run_stub_demo_contains_expected_output(self):
        result = subprocess.run(
            [sys.executable, str(self.main_py)],
            cwd=str(self.project_root),
            capture_output=True,
            text=True,
            env=self.env
        )
        
        assert result.returncode == 0
        
        stdout = result.stdout
        
        assert "[TOOL CALL] calculate" in stdout
        assert "2 + 3 * 4" in stdout
        assert "14" in stdout
        
        assert "[TOOL CALL] search" in stdout
        assert "python" in stdout.lower()
        
        assert "[FINAL]" in stdout
        assert "离线桩模型" in stdout
    
    def test_export_schema(self):
        result = subprocess.run(
            [sys.executable, str(self.main_py), "--schema"],
            cwd=str(self.project_root),
            capture_output=True,
            text=True,
            env=self.env
        )
        
        assert result.returncode == 0
        
        import json
        schema = json.loads(result.stdout)
        assert isinstance(schema, list)
        assert len(schema) == 4
        
        tool_names = [s["function"]["name"] for s in schema]
        assert "calculate" in tool_names
        assert "search" in tool_names
        assert "read_file" in tool_names
        assert "write_file" in tool_names
    
    def test_max_rounds_exit_code(self):
        result = subprocess.run(
            [sys.executable, str(self.main_py), "--max-rounds"],
            cwd=str(self.project_root),
            capture_output=True,
            text=True,
            env=self.env
        )
        
        assert result.returncode == 5
        
        stdout = result.stdout
        for i in range(Config.DEFAULT_MAX_ROUNDS):
            assert f"[TOOL CALL] calculate" in stdout
        
        assert "[FINAL]" in stdout
        
        stderr = result.stderr
        assert "Max rounds reached" in stderr or "max_rounds" in stderr.lower()
    
    def test_custom_system_message(self):
        custom_system = "This is a custom system message."
        result = subprocess.run(
            [sys.executable, str(self.main_py), "--system-message", custom_system],
            cwd=str(self.project_root),
            capture_output=True,
            text=True,
            env=self.env
        )
        
        assert result.returncode == 0
        assert "[FINAL]" in result.stdout
    
    def test_message_parameter_applies_to_stub_mode(self):
        custom_message = "My custom user message for testing."
        result = subprocess.run(
            [sys.executable, str(self.main_py), "--message", custom_message],
            cwd=str(self.project_root),
            capture_output=True,
            text=True,
            env=self.env
        )
        
        assert result.returncode == 0
        assert "[TOOL CALL] calculate" in result.stdout
        assert "[FINAL]" in result.stdout
        assert "离线桩模型" in result.stdout
