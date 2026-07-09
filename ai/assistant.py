import urllib.request
import json
import re
import os
from app.core.db import get_preference
from app.core.logger import logger

class AIAssistant:
    @staticmethod
    def get_api_key() -> str:
        """Retrieves user's AI API key from preference database."""
        return get_preference("ai_api_key", "")

    @staticmethod
    def get_provider() -> str:
        """Retrieves preferred AI provider (e.g., 'gemini', 'openai', 'anthropic')."""
        return get_preference("ai_provider", "gemini")

    @staticmethod
    def generate_commit_message(diff_text: str) -> str:
        """Generates a professional Git commit message using LLMs or local fallback rules."""
        api_key = AIAssistant.get_api_key()
        provider = AIAssistant.get_provider()

        if not api_key:
            # Fallback conventional commits parser
            return AIAssistant._generate_fallback_message(diff_text)

        prompt = (
            "You are a helpful coding assistant. Generate a clean Conventional Commit message "
            "based on the following diff file changes. Do not include markdown wraps or explanations. "
            "Write a short title (under 50 chars), then a blank line, then bulleted details if necessary:\n\n"
            f"{diff_text[:3000]}"
        )

        try:
            if provider == "gemini":
                # Google Gemini API Call via urllib
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={api_key}"
                data = {
                    "contents": [{"parts": [{"text": prompt}]}]
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(data).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=8) as response:
                    res_body = json.loads(response.read().decode("utf-8"))
                    text = res_body["candidates"][0]["content"]["parts"][0]["text"]
                    return text.strip()
            elif provider == "openai":
                # OpenAI API Call
                url = "https://api.openai.com/v1/chat/completions"
                data = {
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": "You are a professional git client assistant."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.2
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(data).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}"
                    },
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=8) as response:
                    res_body = json.loads(response.read().decode("utf-8"))
                    text = res_body["choices"][0]["message"]["content"]
                    return text.strip()
            else:
                return AIAssistant._generate_fallback_message(diff_text)
        except Exception as e:
            logger.error(f"AI api generation failed, using fallback: {e}")
            return AIAssistant._generate_fallback_message(diff_text)

    @staticmethod
    def ask_ai(query: str, context: str = "") -> str:
        """Sends user question to the AI model."""
        api_key = AIAssistant.get_api_key()
        provider = AIAssistant.get_provider()

        if not api_key:
            return (
                "AI Assistant is currently offline or unconfigured.\n\n"
                "Please go to settings and add an API Key for Gemini or OpenAI to activate live assistance. "
                "For now, here is a localized tip: you can double-click commits to view detailed file modifications and history tracks!"
            )

        prompt = f"Context:\n{context}\n\nQuestion: {query}"
        
        try:
            if provider == "gemini":
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={api_key}"
                data = {"contents": [{"parts": [{"text": prompt}]}]}
                req = urllib.request.Request(
                    url,
                    data=json.dumps(data).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=10) as response:
                    res_body = json.loads(response.read().decode("utf-8"))
                    return res_body["candidates"][0]["content"]["parts"][0]["text"].strip()
            elif provider == "openai":
                url = "https://api.openai.com/v1/chat/completions"
                data = {
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}]
                }
                req = urllib.request.Request(
                    url,
                    data=json.dumps(data).encode("utf-8"),
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                    method="POST"
                )
                with urllib.request.urlopen(req, timeout=10) as response:
                    res_body = json.loads(response.read().decode("utf-8"))
                    return res_body["choices"][0]["message"]["content"].strip()
        except Exception as e:
            return f"Error contacting AI provider: {str(e)}"

        return "Unrecognized AI Provider."

    @staticmethod
    def _generate_fallback_message(diff_text: str) -> str:
        """Generates a standard fallback commit message by parsing file diffs."""
        # Find modified files
        modified_files = []
        for line in diff_text.splitlines():
            if line.startswith("diff --git"):
                parts = line.split()
                if len(parts) >= 4:
                    filepath = parts[3].replace("b/", "")
                    modified_files.append(os.path.basename(filepath))

        if not modified_files:
            return "chore: update repository files"

        # Unique files limit 3
        unique_files = list(set(modified_files))[:3]
        files_str = ", ".join(unique_files)
        
        # Simple conventional scopes
        scope = "code"
        if any(f.endswith(".css") for f in unique_files):
            scope = "ui"
        elif any(f.endswith(".py") for f in unique_files):
            scope = "refactor"
        elif any(f.endswith(".md") for f in unique_files):
            scope = "docs"

        title = f"feat({scope}): update {files_str}"
        body = "Modified files:\n" + "\n".join(f"- {f}" for f in set(modified_files))
        return f"{title}\n\n{body}"
