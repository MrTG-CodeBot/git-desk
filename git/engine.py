import os
import re
from pathlib import Path
from app.git.commands import execute_git_cmd, execute_git_cmd_stream, GitCommandResult
from app.core.logger import logger

class GitEngine:
    @staticmethod
    def init_repository(path: str) -> GitCommandResult:
        """Initializes a new Git repository at the specified path."""
        # Ensure path exists
        Path(path).mkdir(parents=True, exist_ok=True)
        return execute_git_cmd(["init"], cwd=path)

    @staticmethod
    def clone_repository(url: str, path: str, on_output=None) -> GitCommandResult:
        """Clones a remote repository to a local path, streaming progress output."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        args = ["clone", "--progress", url, path]
        return execute_git_cmd_stream(args, on_output=on_output)

    @staticmethod
    def get_status(path: str) -> dict:
        """
        Parses `git status --porcelain` and returns categorized file states.
        Returns:
            dict with lists for: 'staged', 'unstaged', 'untracked', 'ignored', 'conflicts'
        """
        # We use porcelain v1 for compatibility. Let's run status without -z to make splitting simpler,
        # or with -z to support paths with spaces. Let's do standard porcelain first.
        res = execute_git_cmd(["status", "--porcelain"], cwd=path, log_to_db=False)
        if not res.is_success():
            return {"staged": [], "unstaged": [], "untracked": [], "ignored": [], "conflicts": []}

        staged = []
        unstaged = []
        untracked = []
        ignored = []
        conflicts = []

        lines = res.stdout.splitlines()
        for line in lines:
            if len(line) < 4:
                continue
            
            x = line[0]  # Index status
            y = line[1]  # Working tree status
            file_path = line[3:].strip()
            
            # Handle renames e.g. "R  old.txt -> new.txt"
            if " -> " in file_path:
                parts = file_path.split(" -> ")
                file_name = parts[-1]
            else:
                file_name = file_path

            # Determine category
            # Conflicts
            if (x, y) in [('D', 'D'), ('A', 'U'), ('U', 'D'), ('U', 'A'), ('D', 'U'), ('U', 'U'), ('A', 'A')]:
                conflicts.append({"path": file_name, "raw_path": file_path, "status": "Conflict", "code": f"{x}{y}"})
            else:
                # Staged (changes in Index)
                if x in ['M', 'A', 'D', 'R', 'C']:
                    status_text = "Modified" if x == 'M' else ("Added" if x == 'A' else ("Deleted" if x == 'D' else "Renamed"))
                    staged.append({"path": file_name, "raw_path": file_path, "status": status_text, "code": x})
                
                # Unstaged (changes in Working Tree)
                if y in ['M', 'D']:
                    status_text = "Modified" if y == 'M' else "Deleted"
                    unstaged.append({"path": file_name, "raw_path": file_path, "status": status_text, "code": y})
                elif x == '?' and y == '?':
                    untracked.append({"path": file_name, "raw_path": file_path, "status": "Untracked", "code": "?"})
                elif x == '!' and y == '!':
                    ignored.append({"path": file_name, "raw_path": file_path, "status": "Ignored", "code": "!"})

        return {
            "staged": staged,
            "unstaged": unstaged,
            "untracked": untracked,
            "ignored": ignored,
            "conflicts": conflicts
        }

    @staticmethod
    def stage_files(path: str, files: list) -> GitCommandResult:
        """Stages files (git add)."""
        if not files:
            return GitCommandResult([], path, 0, "", "", 0)
        # If "." is passed, stage all
        if "." in files:
            return execute_git_cmd(["add", "."], cwd=path)
        return execute_git_cmd(["add"] + files, cwd=path)

    @staticmethod
    def unstage_files(path: str, files: list) -> GitCommandResult:
        """Unstages files (git restore --staged)."""
        if not files:
            return GitCommandResult([], path, 0, "", "", 0)
        if "." in files:
            return execute_git_cmd(["reset", "HEAD"], cwd=path)
        return execute_git_cmd(["restore", "--staged"] + files, cwd=path)

    @staticmethod
    def commit(path: str, message: str, co_authors: list = None, amend: bool = False) -> GitCommandResult:
        """Creates a commit with a message, optional co-authors, and optional amend flag."""
        # Clean message
        full_message = message
        if co_authors:
            full_message += "\n\n" + "\n".join(f"Co-authored-by: {author}" for author in co_authors)

        args = ["commit", "-m", full_message]
        if amend:
            args.append("--amend")
            
        return execute_git_cmd(args, cwd=path)

    @staticmethod
    def push(path: str, remote: str, branch: str, force: bool = False, tags: bool = False, on_output=None) -> GitCommandResult:
        """Pushes to a remote branch, streaming output."""
        args = ["push", remote, branch]
        if force:
            args.append("--force-with-lease")
        if tags:
            args.append("--tags")
        return execute_git_cmd_stream(args, cwd=path, on_output=on_output)

    @staticmethod
    def pull(path: str, remote: str, branch: str, rebase: bool = False, on_output=None) -> GitCommandResult:
        """Pulls from a remote branch, streaming output."""
        args = ["pull", remote, branch]
        if rebase:
            args.append("--rebase")
        return execute_git_cmd_stream(args, cwd=path, on_output=on_output)

    @staticmethod
    def fetch(path: str, remote: str = None, on_output=None) -> GitCommandResult:
        """Fetches from a remote, streaming output."""
        args = ["fetch"]
        if remote:
            args.append(remote)
        return execute_git_cmd_stream(args, cwd=path, on_output=on_output)

    @staticmethod
    def get_branches(path: str) -> list:
        """
        Retrieves all branches.
        Returns:
            list of dicts containing: name, is_current, is_remote, tracking_branch
        """
        res = execute_git_cmd(["branch", "-a", "-vv"], cwd=path, log_to_db=False)
        if not res.is_success():
            return []

        branches = []
        lines = res.stdout.splitlines()
        for line in lines:
            if not line.strip():
                continue
                
            is_current = line.startswith("*")
            # Strip indicator
            line_str = line[2:].strip()
            
            # Format: branchname short_hash [tracking_branch_info] commit_subject
            # Or: branchname short_hash commit_subject
            parts = line_str.split(maxsplit=2)
            if not parts:
                continue
                
            branch_name = parts[0]
            is_remote = branch_name.startswith("remotes/")
            
            tracking = ""
            if len(parts) > 2:
                # Find tracking info like [origin/main]
                match = re.search(r'\[([^\]]+)\]', parts[2])
                if match:
                    # e.g. "origin/main" or "origin/main: ahead 1"
                    tracking_info = match.group(1)
                    tracking = tracking_info.split(":")[0]

            branches.append({
                "name": branch_name,
                "is_current": is_current,
                "is_remote": is_remote,
                "tracking": tracking
            })
            
        return branches

    @staticmethod
    def create_branch(path: str, name: str, start_point: str = None) -> GitCommandResult:
        """Creates a new branch."""
        args = ["branch", name]
        if start_point:
            args.append(start_point)
        return execute_git_cmd(args, cwd=path)

    @staticmethod
    def delete_branch(path: str, name: str, force: bool = False) -> GitCommandResult:
        """Deletes a branch locally."""
        flag = "-D" if force else "-d"
        return execute_git_cmd(["branch", flag, name], cwd=path)

    @staticmethod
    def checkout(path: str, name: str) -> GitCommandResult:
        """Checks out a branch or commit hash."""
        return execute_git_cmd(["checkout", name], cwd=path)

    @staticmethod
    def get_history(path: str, branch: str = None, limit: int = 150, search: str = None) -> list:
        """
        Retrieves formatted commit history log.
        Returns:
            list of dicts containing: hash, short_hash, author, email, timestamp, subject, parents
        """
        # Format string: Hash | ShortHash | AuthorName | AuthorEmail | AuthorTimestamp | Subject | ParentHashes
        fmt = "%H|%h|%an|%ae|%at|%s|%P"
        args = ["log", f"--pretty=format:{fmt}", f"-n {limit}"]
        if branch:
            args.append(branch)
        if search:
            args.append(f"--grep={search}")
            
        res = execute_git_cmd(args, cwd=path, log_to_db=False)
        if not res.is_success():
            return []

        commits = []
        lines = res.stdout.splitlines()
        for line in lines:
            parts = line.split("|", 6)
            if len(parts) < 7:
                continue
            
            commit_hash, short_hash, author, email, timestamp_str, subject, parents_str = parts
            
            try:
                timestamp = int(timestamp_str)
            except ValueError:
                timestamp = 0

            commits.append({
                "hash": commit_hash,
                "short_hash": short_hash,
                "author": author,
                "email": email,
                "timestamp": timestamp,
                "subject": subject,
                "parents": parents_str.split() if parents_str else []
            })
        return commits

    @staticmethod
    def get_diff(path: str, file_path: str, staged: bool = False, commit_hash: str = None) -> str:
        """Retrieves file diff content."""
        args = ["diff"]
        if commit_hash:
            # Diff between a commit and its parent
            args = ["show", commit_hash, "--", file_path]
            res = execute_git_cmd(args, cwd=path, log_to_db=False)
            return res.stdout
            
        if staged:
            args.append("--staged")
        args.extend(["--", file_path])
        
        res = execute_git_cmd(args, cwd=path, log_to_db=False)
        return res.stdout

    @staticmethod
    def get_stashes(path: str) -> list:
        """Retrieves list of stashes."""
        res = execute_git_cmd(["stash", "list"], cwd=path, log_to_db=False)
        if not res.is_success():
            return []
            
        stashes = []
        lines = res.stdout.splitlines()
        for i, line in enumerate(lines):
            # Format: stash@{0}: WIP on main: c123ab4 Commit message
            stashes.append({
                "index": i,
                "label": f"stash@{{{i}}}",
                "message": line
            })
        return stashes

    @staticmethod
    def create_stash(path: str, message: str = None) -> GitCommandResult:
        """Stashes current workspace modifications."""
        args = ["stash", "push"]
        if message:
            args.extend(["-m", message])
        return execute_git_cmd(args, cwd=path)

    @staticmethod
    def apply_stash(path: str, index: int = 0) -> GitCommandResult:
        """Applies a stash without discarding it from list."""
        return execute_git_cmd(["stash", "apply", f"stash@{{{index}}}"], cwd=path)

    @staticmethod
    def pop_stash(path: str, index: int = 0) -> GitCommandResult:
        """Applies and drops a stash."""
        return execute_git_cmd(["stash", "pop", f"stash@{{{index}}}"], cwd=path)

    @staticmethod
    def drop_stash(path: str, index: int = 0) -> GitCommandResult:
        """Deletes a stash."""
        return execute_git_cmd(["stash", "drop", f"stash@{{{index}}}"], cwd=path)

    @staticmethod
    def get_tags(path: str) -> list:
        """Retrieves list of repository tags."""
        res = execute_git_cmd(["tag", "-n"], cwd=path, log_to_db=False)
        if not res.is_success():
            return []
            
        tags = []
        lines = res.stdout.splitlines()
        for line in lines:
            parts = line.strip().split(maxsplit=1)
            if not parts:
                continue
            name = parts[0]
            message = parts[1] if len(parts) > 1 else ""
            tags.append({"name": name, "message": message})
        return tags

    @staticmethod
    def create_tag(path: str, name: str, message: str = None) -> GitCommandResult:
        """Creates a tag (annotated if message provided, lightweight otherwise)."""
        args = ["tag", name]
        if message:
            args.extend(["-a", "-m", message])
        return execute_git_cmd(args, cwd=path)

    @staticmethod
    def delete_tag(path: str, name: str) -> GitCommandResult:
        """Deletes a tag."""
        return execute_git_cmd(["tag", "-d", name], cwd=path)

    @staticmethod
    def merge(path: str, branch_name: str) -> GitCommandResult:
        """Merges a branch into the current checked out branch."""
        return execute_git_cmd(["merge", branch_name], cwd=path)

    @staticmethod
    def abort_merge(path: str) -> GitCommandResult:
        """Aborts a merge conflict resolution."""
        return execute_git_cmd(["merge", "--abort"], cwd=path)
        
    @staticmethod
    def get_remotes(path: str) -> list:
        """Retrieves remote names and URLs."""
        res = execute_git_cmd(["remote", "-v"], cwd=path, log_to_db=False)
        if not res.is_success():
            return []
        
        remotes = {}
        for line in res.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2:
                name, url = parts[0], parts[1]
                remotes[name] = url
        
        return [{"name": name, "url": url} for name, url in remotes.items()]

    @staticmethod
    def get_git_version() -> str:
        """Returns system Git version string."""
        res = execute_git_cmd(["--version"], log_to_db=False)
        if res.is_success():
            return res.stdout.strip()
        return "Unknown"
