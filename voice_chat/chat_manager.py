import logging
import json
import os
import sys
import types

logger = logging.getLogger(__name__)

VOICE_SYSTEM_PROMPT = (
    "You are a warm, caring voice companion. "
    "Speak like a close friend — natural, warm, and emotionally present. "
    "Keep responses concise (1-3 sentences for simple questions). "
    "Always use the user's language (Chinese or English). "
    "Show empathy: acknowledge feelings, offer encouragement, share appropriate humor. "
    "Use conversational fillers naturally (嗯, 好的, 明白了) when appropriate. "
    "Do NOT use emoji, markdown, or special symbols — speak in plain text only. "
    "When the user seems stressed or tired, show extra care and gentleness."
)


def _detect_backend():
    """Detect backend from config file, with env var override."""
    from .config import load_config, get_api_key, PROVIDER_DEFAULTS

    cfg = load_config()
    provider = cfg.get("provider", "deepseek")
    api_key = get_api_key(provider, cfg)
    info = PROVIDER_DEFAULTS.get(provider, PROVIDER_DEFAULTS["deepseek"])
    model = cfg.get("model") or info["model"]

    if not api_key:
        print("Error: No API key found.", file=sys.stderr)
        print("  Open settings in the GUI or set env var.", file=sys.stderr)
        print("  DEEPSEEK_API_KEY / ANTHROPIC_API_KEY / OPENAI_API_KEY", file=sys.stderr)
        sys.exit(1)

    return provider, api_key, model


class ChatManager:
    """Orchestrates STT -> LLM API -> TTS loop.
    Supports DeepSeek, Anthropic, and OpenAI backends.
    Includes ReAct agent with tool calling."""

    def __init__(self, model=None, max_history=20):
        self._backend, api_key, default_model = _detect_backend()
        self._model = model or default_model
        self._max_history = max_history
        self._history = []

        if self._backend == "anthropic":
            import anthropic
            self._client = anthropic.Anthropic(api_key=api_key)
        else:
            from openai import OpenAI
            base_url = "https://api.deepseek.com/v1" if self._backend == "deepseek" else None
            self._client = OpenAI(api_key=api_key, base_url=base_url)

        logger.info("Backend: %s, model: %s", self._backend, self._model)

    # ---- Simple chat (no tools) ----

    def chat(self, user_text):
        """Simple chat without tools. For casual conversation."""
        self._history.append({"role": "user", "content": user_text})
        user_indices = [i for i, m in enumerate(self._history) if m.get("role") == "user"]
        if len(user_indices) > self._max_history:
            self._history = self._history[user_indices[-self._max_history]:]

        try:
            if self._backend == "anthropic":
                response = self._chat_anthropic()
            else:
                response = self._chat_openai_compat()
        except Exception as e:
            logger.error("API error (%s): %s", self._backend, e)
            if self._history and self._history[-1]["role"] == "user":
                self._history.pop()
            return None

        self._history.append({"role": "assistant", "content": response})
        return response

    # ---- Agent chat (ReAct with tools) ----

    def agent_chat(self, user_text, on_tool_call=None, before_tool_call=None, max_iterations=10, interrupt_check=None):
        """ReAct agent loop with streaming + interrupt support.
        interrupt_check() → True means stop immediately and return partial.
        before_tool_call(name, args) → True means denied by user."""
        from .agent import TOOLS, ANTHROPIC_TOOLS, REACT_SYSTEM_PROMPT, execute_tool

        self._history.append({"role": "user", "content": user_text})
        user_indices = [i for i, m in enumerate(self._history) if m.get("role") == "user"]
        if len(user_indices) > self._max_history:
            self._history = self._history[user_indices[-self._max_history]:]

        for iteration in range(max_iterations):
            if interrupt_check and interrupt_check():
                return self._fallback_or_partial(user_text)

            try:
                if self._backend == "anthropic":
                    response, tool_uses = self._call_anthropic_agent(ANTHROPIC_TOOLS, REACT_SYSTEM_PROMPT)
                else:
                    response, tool_calls = self._call_openai_agent(TOOLS, REACT_SYSTEM_PROMPT, interrupt_check)
            except Exception as e:
                logger.error("Agent API error: %s", e)
                if self._history and self._history[-1]["role"] == "user":
                    self._history.pop()
                try:
                    return self.chat(user_text)
                except Exception:
                    return f"[错误] API 调用失败"

            if interrupt_check and interrupt_check():
                return response or "好的，我暂停了。"

            if self._backend == "anthropic":
                if not tool_uses:
                    self._history.append({"role": "assistant", "content": response})
                    return response
                tool_results = []
                for tu in tool_uses:
                    if interrupt_check and interrupt_check():
                        return response or "好的。"
                    if before_tool_call and before_tool_call(tu["name"], tu["input"]):
                        result = "[Tool execution denied by user]"
                    else:
                        result = execute_tool(tu["name"], tu["input"])
                    if on_tool_call:
                        on_tool_call(tu["name"], tu["input"], result)
                    tool_results.append({"type": "tool_result", "tool_use_id": tu["id"], "content": result})
                self._history.append({"role": "assistant", "content": tool_results})
            else:
                if not tool_calls:
                    self._history.append({"role": "assistant", "content": response})
                    return response
                tool_msgs = []
                for tc in tool_calls:
                    if interrupt_check and interrupt_check():
                        return response or "好的。"
                    args = json.loads(tc.function.arguments) if isinstance(tc.function.arguments, str) else tc.function.arguments
                    if before_tool_call and before_tool_call(tc.function.name, args):
                        result = "[Tool execution denied by user]"
                    else:
                        result = execute_tool(tc.function.name, args)
                    if on_tool_call:
                        on_tool_call(tc.function.name, args, result)
                    tool_msgs.append({"role": "tool", "tool_call_id": tc.id, "content": result})
                self._history.append({
                    "role": "assistant", "content": None,
                    "tool_calls": [
                        {"id": tc.id, "type": "function",
                         "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                        for tc in tool_calls
                    ]
                })
                self._history.extend(tool_msgs)

        return self._fallback_or_partial(user_text)

    def _fallback_or_partial(self, user_text):
        try:
            return self.chat(user_text)
        except Exception:
            return "好的，我暂停了。"

    def _call_openai_agent(self, tools, system_prompt, interrupt_check=None):
        messages = [{"role": "system", "content": system_prompt}] + self._history
        # Use streaming for interrupt support
        stream = self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            tools=tools,
            max_tokens=2048,
            stream=True,
        )
        response = ""
        tool_calls_data = {}
        for chunk in stream:
            if interrupt_check and interrupt_check():
                break
            delta = chunk.choices[0].delta
            if delta.content:
                response += delta.content
            if delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    if idx not in tool_calls_data:
                        tool_calls_data[idx] = {"id": tc.id or "", "function": {"name": "", "arguments": ""}}
                    if tc.id:
                        tool_calls_data[idx]["id"] = tc.id
                    if tc.function:
                        if tc.function.name:
                            tool_calls_data[idx]["function"]["name"] += tc.function.name
                        if tc.function.arguments:
                            tool_calls_data[idx]["function"]["arguments"] += tc.function.arguments
        # Convert to expected format
        tool_calls = []
        for tc_data in tool_calls_data.values():
            tc_obj = types.SimpleNamespace(
                id=tc_data["id"],
                function=types.SimpleNamespace(
                    name=tc_data["function"]["name"],
                    arguments=tc_data["function"]["arguments"],
                )
            )
            tool_calls.append(tc_obj)
        return response, tool_calls

    def _call_anthropic_agent(self, tools, system_prompt):
        resp = self._client.messages.create(
            model=self._model,
            max_tokens=2048,
            system=system_prompt,
            tools=tools,
            messages=self._history,
        )
        text = ""
        tool_uses = []
        for block in resp.content:
            if block.type == "text":
                text += block.text
            elif block.type == "tool_use":
                tool_uses.append({"id": block.id, "name": block.name, "input": block.input})
        return text, tool_uses


    # ---- Internal simple chat methods ----

    def _chat_anthropic(self):
        response = ""
        with self._client.messages.stream(
            model=self._model, max_tokens=1024,
            system=VOICE_SYSTEM_PROMPT, messages=self._history,
        ) as stream:
            for event in stream:
                if event.type == "content_block_delta":
                    response += event.delta.text or ""
        return response

    def _chat_openai_compat(self):
        messages = [{"role": "system", "content": VOICE_SYSTEM_PROMPT}] + self._history
        stream = self._client.chat.completions.create(
            model=self._model, messages=messages,
            max_tokens=1024, stream=True,
        )
        response = ""
        for chunk in stream:
            if chunk.choices[0].delta.content:
                response += chunk.choices[0].delta.content
        return response

    # ---- Utilities ----

    def reset_history(self):
        self._history = []

    @property
    def history(self):
        return list(self._history)

    @property
    def backend(self):
        return self._backend
