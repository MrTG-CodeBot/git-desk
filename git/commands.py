import subprocess
import time
import os
import shutil
from pathlib import Path
from app.core.logger import logger
from app.core.db import add_developer_log

# Cache the git executable path
_git_executable = None

def find_git_executable():
    """Detects and returns the system git executable path."""
    global _git_executable
    if _git_executable is not None:
        return _git_executable

    # Check common locations or PATH
    git_path = shutil.which("git")
    if git_path:
        _git_executable = git_path
        return _git_executable
        
    # Windows typical paths
    windows_paths = [
        r"C:\Program Files\Git\bin\git.exe",
        r"C:\Program Files (x86)\Git\bin\git.exe",
        r"C:\Users\{}\AppData\Local\Programs\Git\bin\git.exe"
    ]
    for p in windows_paths:
        if "{}" in p:
            # Substitute username
            try:
                username = os.getlogin()
                p = p.format(username)
            except Exception:
                continue
        path_obj = Path(p)
        if path_obj.exists():
            _git_executable = str(path_obj)
            return _git_executable

    # Fallback to simple 'git' command
    _git_executable = "git"
    return _git_executable

class GitCommandResult:
    def __init__(self, command: list, cwd: str, exit_code: int, stdout: str, stderr: str, duration: float):
        self.command = command
        self.cmd_string = " ".join(command)
        self.cwd = cwd
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = stderr
        self.duration = duration

    def is_success(self) -> bool:
        return self.exit_code == 0

def execute_git_cmd(args: list, cwd: str = None, env: dict = None, log_to_db: bool = True) -> GitCommandResult:
    """Executes a Git command synchronously, logs the duration and details to database, and returns the result."""
    git_exe = find_git_executable()
    full_cmd = [git_exe] + args
    cwd_str = str(Path(cwd).resolve()) if cwd else os.getcwd()

    logger.debug(f"Executing: {' '.join(full_cmd)} in {cwd_str}")
    
    start_time = time.perf_counter()
    try:
        # Run process
        process = subprocess.run(
            full_cmd,
            cwd=cwd_str,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env or os.environ.copy(),
            encoding="utf-8",
            errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        duration = time.perf_counter() - start_time
        exit_code = process.returncode
        stdout = process.stdout
        stderr = process.stderr
    except Exception as e:
        duration = time.perf_counter() - start_time
        exit_code = -1
        stdout = ""
        stderr = f"Execution failed: {str(e)}"
        logger.error(f"Failed to run git command: {full_cmd}. Error: {e}")

    result = GitCommandResult(full_cmd, cwd_str, exit_code, stdout, stderr, duration)
    
    if log_to_db:
        try:
            add_developer_log(
                command=result.cmd_string,
                cwd=result.cwd,
                duration=result.duration,
                exit_code=result.exit_code,
                stdout=result.stdout,
                stderr=result.stderr
            )
        except Exception as db_err:
            logger.error(f"Failed to record developer log to DB: {db_err}")

    return result

def execute_git_cmd_stream(args: list, cwd: str = None, on_output=None) -> GitCommandResult:
    """Executes a Git command and streams output line-by-line via the on_output callback."""
    git_exe = find_git_executable()
    full_cmd = [git_exe] + args
    cwd_str = str(Path(cwd).resolve()) if cwd else os.getcwd()
    
    logger.debug(f"Streaming: {' '.join(full_cmd)} in {cwd_str}")
    
    start_time = time.perf_counter()
    stdout_lines = []
    stderr_lines = []
    exit_code = -1

    try:
        process = subprocess.Popen(
            full_cmd,
            cwd=cwd_str,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )

        # Read output concurrently (simple line reading)
        # Note: In real-world, we read both stdout/stderr. To keep it simple:
        while True:
            stdout_line = process.stdout.readline()
            stderr_line = process.stderr.readline()
            
            if not stdout_line and not stderr_line and process.poll() is not None:
                break
                
            if stdout_line:
                clean_line = stdout_line.strip()
                stdout_lines.append(stdout_line)
                if on_output:
                    on_output(clean_line, is_stderr=False)
                    
            if stderr_line:
                clean_line = stderr_line.strip()
                stderr_lines.append(stderr_line)
                if on_output:
                    on_output(clean_line, is_stderr=True)

        process.wait()
        exit_code = process.returncode
        duration = time.perf_counter() - start_time
    except Exception as e:
        duration = time.perf_counter() - start_time
        exit_code = -1
        stderr_lines.append(f"Execution failed: {str(e)}")
        if on_output:
            on_output(f"Execution failed: {str(e)}", is_stderr=True)

    stdout = "".join(stdout_lines)
    stderr = "".join(stderr_lines)
    result = GitCommandResult(full_cmd, cwd_str, exit_code, stdout, stderr, duration)
    
    try:
        add_developer_log(
            command=result.cmd_string,
            cwd=result.cwd,
            duration=result.duration,
            exit_code=result.exit_code,
            stdout=result.stdout,
            stderr=result.stderr
        )
    except Exception as db_err:
        logger.error(f"Failed to record streamed log: {db_err}")

    return result
