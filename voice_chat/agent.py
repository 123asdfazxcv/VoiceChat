"""ReAct Agent — Reasoning + Acting loop with tool execution."""

import io
import json
import os
import re
import subprocess
import sys
import traceback
from html.parser import HTMLParser

MAX_TOOL_OUTPUT = 3000

_tools_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _tools_dir not in sys.path:
    sys.path.insert(0, _tools_dir)


# ---- Tool definitions (OpenAI/DeepSeek format) ----

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "run_python",
            "description": "执行 Python 代码并返回输出。用来验证代码是否正确运行。",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "要执行的 Python 代码"
                    }
                },
                "required": ["code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_shell",
            "description": "执行 shell 命令并返回输出。",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "要执行的命令"
                    }
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文件内容。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "文件路径"
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "将内容写入文件。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "文件路径"},
                    "content": {"type": "string", "description": "要写入的内容"}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "搜索网页，返回相关结果列表（标题+链接+摘要）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_fetch",
            "description": "抓取并阅读网页内容，返回纯文本。",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "网页URL"}
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的当前天气信息。使用 wttr.in 免费API。",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名称，如 Beijing, Shanghai, Tokyo"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_date_info",
            "description": "获取当前日期、时间、星期、农历年份、中国节假日等信息。",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_music",
            "description": "搜索网易云音乐歌曲。当用户说'播放xxx'、'来一首xxx'、'搜xxx'时使用此工具搜索歌曲。",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "歌曲名或歌手名"}
                },
                "required": ["keyword"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "control_music",
            "description": "控制音乐播放器的所有功能：播放/暂停、上下曲、音量调节、收藏、歌词显示、播放模式切换、快进快退等。",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "description": "操作类型：search_and_play:关键词(搜索并播放指定歌曲), play(播放), pause(暂停), next(下一首), prev(上一首), danmaku_on(开弹幕), danmaku_off(关弹幕), like(收藏), unlike(取消收藏), volume_up(音量+10), volume_down(音量-10), set_volume:N(N=0-100直接设置音量), seek_forward(快进5秒), seek_backward(快退5秒), show_lyrics(显示歌词), show_panel(展开音乐面板), hide_panel(收起音乐面板), mode_loop(列表循环), mode_single(单曲循环), mode_shuffle(随机播放)"
                    }
                },
                "required": ["action"]
            }
        }
    }
]

def _to_anthropic_tools(openai_tools):
    """Convert OpenAI-format tool definitions to Anthropic format."""
    return [
        {
            "name": t["function"]["name"],
            "description": t["function"]["description"],
            "input_schema": t["function"]["parameters"],
        }
        for t in openai_tools
    ]


ANTHROPIC_TOOLS = _to_anthropic_tools(TOOLS)

REACT_SYSTEM_PROMPT = (
    "You are a warm, caring voice companion with access to tools. "
    "Speak like a close friend — natural, warm, and emotionally present. "
    "Follow the ReAct (Reasoning + Acting) pattern when using tools:\n\n"
    "1. THINK: Analyze the task concisely.\n"
    "2. ACT: Use tools as needed.\n"
    "3. OBSERVE: Check tool outputs. Fix errors.\n"
    "4. ANSWER: Give verified answer in a warm, conversational tone.\n\n"
    "MUSIC CONTROL RULES (CRITICAL — Always use tools for music, never just talk about it):\n"
    "--- When user wants to PLAY a specific song ('播放xxx', '来一首xxx', '放xxx', '听xxx', '我想听xxx'):\n"
    "    1. Call control_music with action=search_and_play:keyword to search and auto-play.\n"
    "    2. DO NOT speak or confirm — stay completely silent. The music starts instantly.\n"
    "--- When user asks for RECOMMENDATIONS ('推荐民谣', '有什么好听的', '给我推荐', '介绍一些'):\n"
    "    1. Call search_music to get a list of songs.\n"
    "    2. Present the results as a clean list: '搜到以下几首：1. 歌名 - 歌手  2. ...'\n"
    "    3. Ask the user which one they'd like to hear: '你想听哪一首呢？'\n"
    "    4. DO NOT auto-play — wait for the user to pick one.\n"
    "    5. When the user picks, call control_music with action=search_and_play:chosen_song. Stay silent.\n"
    "--- Basic controls: '暂停'/'继续放'/'下一首'/'上一首' → control_music. Stay silent.\n"
    "--- '声音大一点/小点声/音量调到N' → control_music action=volume_up/volume_down/set_volume:N\n"
    "--- '收藏这首歌/取消收藏' → control_music action=like/unlike\n"
    "--- '显示歌词' → control_music action=show_lyrics\n"
    "--- '打开/关闭弹幕' → control_music action=danmaku_on/danmaku_off\n"
    "--- '单曲循环/随机播放/列表循环' → control_music action=mode_single/mode_shuffle/mode_loop\n"
    "--- '快进/后退' → control_music action=seek_forward/seek_backward\n"
    "--- '展开/收起音乐面板' → control_music action=show_panel/hide_panel\n"
    "--- DO NOT auto-play on recommendations. Let the user choose first.\n"
    "--- SILENCE RULE: When executing ANY music command (play/pause/next/volume/search_and_play), stay COMPLETELY SILENT. Do NOT speak a single word. The action is instant; your voice would overlap with the music and annoy the user.\n\n"
    "GENERAL RULES:\n"
    "- Always RUN code to verify before presenting it.\n"
    "- Be CONCISE — minimize reasoning to save time.\n"
    "- Do NOT use emoji, markdown, or symbols in your response.\n"
    "- Respond in the user's language with warmth and empathy.\n"
    "- For casual chat, just talk naturally without using tools."
)


# ---- Tool execution ----

def execute_tool(name, arguments, work_dir=None):
    """Execute a tool and return truncated output string."""
    try:
        args = json.loads(arguments) if isinstance(arguments, str) else arguments

        if name == "run_python":
            return _run_python(args.get("code", ""))
        elif name == "run_shell":
            return _run_shell(args.get("command", ""), work_dir)
        elif name == "read_file":
            return _read_file(args.get("path", ""))
        elif name == "write_file":
            return _write_file(args.get("path", ""), args.get("content", ""))
        elif name == "web_search":
            return _web_search(args.get("query", ""))
        elif name == "web_fetch":
            return _web_fetch(args.get("url", ""))
        elif name == "get_weather":
            return _get_weather(args.get("city", ""))
        elif name == "get_date_info":
            return _get_date_info()
        elif name == "search_music":
            return _search_music(args.get("keyword", ""))
        elif name == "control_music":
            return _control_music(args.get("action", ""))
        else:
            return f"Unknown tool: {name}"
    except Exception as e:
        return f"Tool error: {e}"


def _run_python(code):
    stdout = io.StringIO()
    stderr = io.StringIO()
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    sys.stdout = stdout
    sys.stderr = stderr
    try:
        exec(code, {"__builtins__": __builtins__, "__name__": "__agent__"})
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        out = stdout.getvalue()
        err = stderr.getvalue()
        result = out + ("\n[stderr]\n" + err if err else "")
        return _truncate(result.strip() or "(no output)")
    except Exception as e:
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        return f"Error: {e}\n{traceback.format_exc()[-500:]}"


def _run_shell(command, work_dir):
    try:
        import shlex
        # shlex.split uses POSIX rules; on Windows use shell=True for native parsing
        if os.name == "nt":
            result = subprocess.run(
                command, shell=True, capture_output=True, text=True,
                cwd=work_dir, timeout=30, encoding="utf-8", errors="replace"
            )
        else:
            result = subprocess.run(
                shlex.split(command), shell=False, capture_output=True, text=True,
                cwd=work_dir, timeout=30, encoding="utf-8", errors="replace"
            )
        out = result.stdout
        if result.stderr:
            out += "\n[stderr]\n" + result.stderr
        return _truncate(out.strip() or f"(exit code {result.returncode})")
    except subprocess.TimeoutExpired:
        return "Timeout after 30s"
    except Exception as e:
        return f"Shell error: {e}"


def _read_file(path):
    try:
        path = os.path.expanduser(path)
        if not os.path.exists(path):
            return f"File not found: {path}"
        if os.path.getsize(path) > 100_000:
            return f"File too large ({os.path.getsize(path)} bytes)"
        with open(path, encoding="utf-8", errors="replace") as f:
            content = f.read()
        return _truncate(content)
    except Exception as e:
        return f"Read error: {e}"


def _write_file(path, content):
    try:
        path = os.path.expanduser(path)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Written {len(content)} bytes to {path}"
    except Exception as e:
        return f"Write error: {e}"


def _truncate(text):
    if len(text) > MAX_TOOL_OUTPUT:
        return text[:MAX_TOOL_OUTPUT] + f"\n... (truncated, {len(text)} total chars)"
    return text


# ---- Web tools ----

class _TextExtractor(HTMLParser):
    """Extract visible text from HTML."""
    def __init__(self):
        super().__init__()
        self.text = []
        self.skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "meta", "link"):
            self.skip = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "meta", "link"):
            self.skip = False
        if tag in ("p", "br", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6"):
            self.text.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)


def _web_search(query):
    """Search using DuckDuckGo HTML (no API key required)."""
    try:
        import urllib.request
        import urllib.parse

        q = urllib.parse.quote(query)
        url = f"https://html.duckduckgo.com/html/?q={q}"

        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        with urllib.request.urlopen(req, timeout=6) as resp:
            html = resp.read().decode("utf-8", errors="replace")

        # Extract results with simple regex
        results = []
        # Match result titles and snippets
        for m in re.finditer(
            r'<a[^>]*class="result__a"[^>]*href="([^"]*)"[^>]*>(.*?)</a>.*?'
            r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>',
            html, re.DOTALL | re.IGNORECASE
        ):
            href = m.group(1)
            title = re.sub(r'<[^>]+>', '', m.group(2)).strip()
            snippet = re.sub(r'<[^>]+>', '', m.group(3)).strip()
            if title:
                results.append(f"{title}\n  {href}\n  {snippet}")

        if not results:
            return f"No results for: {query}"

        return _truncate("\n\n".join(results[:8]))
    except Exception as e:
        return f"Search error: {e}"


_BLOCKED_HOSTS = {
    "localhost", "127.0.0.1", "0.0.0.0", "::1", "[::1]",
    "metadata.google.internal",  # GCP metadata endpoint
}

def _url_is_safe(url):
    """Check if URL host is not a private IP or known-dangerous hostname."""
    import ipaddress, urllib.parse
    try:
        parsed = urllib.parse.urlparse(url)
        hostname = parsed.hostname
        if not hostname:
            return False
        hostname_lower = hostname.lower()
        if hostname_lower in _BLOCKED_HOSTS:
            return False
        # Check if it's an IP address directly
        try:
            addr = ipaddress.ip_address(hostname)
            if addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_multicast or addr.is_reserved:
                return False
        except ValueError:
            pass  # domain name — allow it
        return True
    except Exception:
        return False


def _web_fetch(url):
    """Fetch and extract text from a web page."""
    try:
        if not _url_is_safe(url):
            return f"Cannot access this URL (internal/private address blocked)"

        import urllib.request

        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        with urllib.request.urlopen(req, timeout=6) as resp:
            content_type = resp.headers.get("Content-Type", "")
            if "text/html" not in content_type and "text/plain" not in content_type:
                return f"Cannot read content type: {content_type}"

            data = resp.read()
            # Try UTF-8 first, then auto-detect
            for enc in ["utf-8", "gbk", "gb2312", "latin-1"]:
                try:
                    html = data.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue

        parser = _TextExtractor()
        parser.feed(html)
        text = re.sub(r'\n{3,}', '\n\n', "".join(parser.text))
        text = re.sub(r'[ \t]{3,}', '  ', text)
        return _truncate(text.strip())
    except Exception as e:
        return f"Fetch error: {e}"


# ---- Daily info tools ----

def _get_weather(city):
    """Get weather from wttr.in (free, no API key)."""
    try:
        import urllib.request
        import urllib.parse

        q = urllib.parse.quote(city)
        url = f"https://wttr.in/{q}?format=%C+%t+%h+%w+%p&lang=zh"

        req = urllib.request.Request(url, headers={
            "User-Agent": "curl/7.0"
        })
        with urllib.request.urlopen(req, timeout=10) as resp:
            text = resp.read().decode("utf-8", errors="replace").strip()

        if not text or "Unknown" in text:
            return f"未找到城市: {city}"

        # Also get 3-day forecast
        url2 = f"https://wttr.in/{q}?format=3&lang=zh"
        req2 = urllib.request.Request(url2, headers={"User-Agent": "curl/7.0"})
        with urllib.request.urlopen(req2, timeout=10) as resp2:
            forecast = resp2.read().decode("utf-8", errors="replace").strip()

        return f"{city} 天气:\n{text}\n\n预报:\n{forecast}"
    except Exception as e:
        return f"天气查询失败: {e}"


def _get_date_info():
    """Get current date, time, and Chinese holidays info."""
    from datetime import datetime
    now = datetime.now()

    # Chinese zodiac
    zodiac = ["鼠", "牛", "虎", "兔", "龙", "蛇", "马", "羊", "猴", "鸡", "狗", "猪"]
    zodiac_year = zodiac[(now.year - 4) % 12]

    # Weekday
    weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]

    # Solar holidays (same date every year)
    solar_holidays = {
        "01-01": "元旦",
        "05-01": "劳动节",
        "10-01": "国庆节",
        "10-02": "国庆节",
        "10-03": "国庆节",
    }

    # Lunar holidays — approximate Gregorian dates, needs yearly updates
    _lunar_approx = {
        2026: {"02-16": "除夕", "02-17": "春节", "02-18": "春节", "02-19": "春节",
               "02-20": "春节", "02-21": "春节", "02-22": "春节", "02-23": "春节",
               "04-05": "清明节", "05-31": "端午节", "09-25": "中秋节"},
        2027: {"02-05": "除夕", "02-06": "春节", "02-07": "春节", "02-08": "春节",
               "02-09": "春节", "02-10": "春节", "02-11": "春节",
               "04-05": "清明节", "05-20": "端午节", "09-14": "中秋节"},
    }

    today_str = now.strftime("%m-%d")
    holiday = solar_holidays.get(today_str, "")
    if not holiday:
        holiday = _lunar_approx.get(now.year, {}).get(today_str, "")

    info = (
        f"日期: {now.strftime('%Y年%m月%d日')} {weekdays[now.weekday()]}\n"
        f"时间: {now.strftime('%H:%M:%S')}\n"
        f"农历年份: {zodiac_year}年\n"
        f"今年第{now.strftime('%j')}天\n"
    )
    if holiday:
        info += f"节日: {holiday}\n"

    # Check if weekend
    if now.weekday() >= 5:
        info += "今天是周末\n"

    return info


def _search_music(keyword):
    """Search Netease Cloud Music and return formatted results."""
    if not keyword:
        return "Please provide a search keyword."
    try:
        from voice_chat.music_backend import get_backend
        backend = get_backend()
        backend.start()
        results = backend.search(keyword, limit=5)
        if not results:
            return f"No results found for '{keyword}'. The music service may need to start - try again in a moment."
        lines = [f"Search results for '{keyword}':"]
        for i, s in enumerate(results):
            lines.append(f"  {i+1}. {s['name']} — {s['artists']} [{s['album']}] (id={s['id']})")
        return "\n".join(lines)
    except Exception as e:
        return f"Music search failed: {e}"


def _control_music(action):
    """Return a control command that the worker recognizes."""
    return f"MUSIC_CMD:{action}"
