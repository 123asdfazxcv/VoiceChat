"""Music backend — NeteaseCloudMusicApi with QR login support."""

import json
import logging
import os
import re
import subprocess
import threading
import time

import requests

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API_DIR = os.path.join(BASE_DIR, "netease_api")


class MusicBackend:
    """Manages Node.js Netease API server + QR login."""

    def __init__(self, port=10720):
        self._port = port
        self._base = f"http://localhost:{port}"
        self._process = None
        self._ready = False
        self._cookie = ""
        self._is_anonymous = False
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": "VoiceChat/1.0"})
        self._load_cookie()

    # --- lifecycle ---

    def start(self):
        if self._health_check():
            self._ready = True
            if not self._cookie:
                self._ensure_anonymous_login()
            return

        self._last_error = None
        try:
            self._process = subprocess.Popen(
                f"node server.js {self._port}",
                cwd=API_DIR,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                shell=True,
            )
            deadline = time.time() + 25
            for line in self._process.stdout:
                if f"NETEASE_API_READY:{self._port}" in line:
                    self._ready = True
                    logger.info("Netease API ready on port %d", self._port)
                    break
                if time.time() > deadline:
                    self._last_error = "API server startup timed out (25s)"
                    logger.warning("Timeout waiting for API server")
                    break
        except Exception as e:
            self._last_error = str(e)
            logger.error("Failed to start Netease API: %s", e)

        if self._ready and not self._cookie:
            self._ensure_anonymous_login()

    def stop(self):
        if self._process:
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()
            self._process = None
            self._ready = False

    def _health_check(self):
        try:
            r = self._session.get(f"{self._base}/search",
                                  params={"keywords": "test", "limit": 1}, timeout=3)
            return r.status_code == 200
        except Exception:
            return False

    @property
    def is_ready(self):
        return self._ready

    @property
    def is_logged_in(self):
        return bool(self._cookie) and not self._is_anonymous

    @property
    def is_anonymous(self):
        return self._is_anonymous and bool(self._cookie)

    # --- cookie persistence ---

    def _load_cookie(self):
        try:
            from voice_chat.config import load_config, save_config
            cfg = load_config()
            raw = cfg.get("music_cookie", "")
            self._is_anonymous = cfg.get("music_anonymous", False)
            if raw:
                cleaned = self._clean_cookie(raw)
                if cleaned != raw:
                    cfg["music_cookie"] = cleaned
                    save_config(cfg)
                self._cookie = cleaned
        except Exception:
            pass

    def _save_cookie(self):
        try:
            from voice_chat.config import load_config, save_config
            cfg = load_config()
            cfg["music_cookie"] = self._cookie
            cfg["music_anonymous"] = self._is_anonymous
            save_config(cfg)
        except Exception as e:
            logger.warning("Failed to save cookie: %s", e)

    def set_cookie(self, cookie_str):
        self._cookie = self._clean_cookie(cookie_str)
        self._is_anonymous = False
        self._save_cookie()
        logger.info("Cookie set: length=%d, MUSIC_U=%s",
                    len(self._cookie) if self._cookie else 0,
                    "MUSIC_U=" in (self._cookie or ""))

    def _clean_cookie(self, cookie_str):
        """Extract key=value pairs from Set-Cookie format string.

        The Netease API returns Set-Cookie headers (with Max-Age, Expires,
        Path attributes separated by ;;). For HTTP Cookie request headers we
        need only the key=value pairs joined by '; '.
        """
        if not cookie_str:
            return ""
        # Already clean: key=value pairs separated by '; ' (no Set-Cookie attrs)
        if ';;' not in cookie_str and 'Max-Age=' not in cookie_str and 'Expires=' not in cookie_str:
            return cookie_str
        pairs = []
        for segment in cookie_str.split(';;'):
            segment = segment.strip()
            if not segment:
                continue
            kv = segment.split(';', 1)[0].strip()
            if '=' in kv:
                pairs.append(kv)
        return '; '.join(pairs)

    # --- anonymous login (fallback before QR login) ---

    def _ensure_anonymous_login(self):
        if self._cookie:
            return
        try:
            anon_data = self._qr_get("/register/anonimous")
            if anon_data and anon_data.get("code") == 200:
                cookie = anon_data.get("cookie", "")
                if cookie:
                    self._cookie = self._clean_cookie(cookie)
                    self._is_anonymous = True
                    self._save_cookie()
                    logger.info("Anonymous Netease login successful")
        except Exception as e:
            logger.warning("Anonymous login failed: %s", e)

    # --- QR login (no cookie — clean session) ---

    def _qr_get(self, path, params=None):
        """GET without sending the existing cookie."""
        try:
            r = self._session.get(f"{self._base}{path}", params=params, timeout=15)
            if r.status_code == 200:
                return r.json()
        except Exception as e:
            with open(os.path.expanduser("~/vc_debug.log"), "a") as f:
                import traceback
                f.write(f"[QR_GET] {path}: {e}\n{traceback.format_exc()}\n")
        return None

    def get_qr_key(self):
        data = self._qr_get("/login/qr/key")
        if data and data.get("code") == 200:
            return data.get("data", {}).get("unikey")
        return None

    def create_qr(self, key):
        data = self._qr_get("/login/qr/create",
                            {"key": key, "qrimg": "true"})
        if data and data.get("code") == 200:
            return data.get("data", {})
        return None

    def check_qr(self, key):
        return self._qr_get("/login/qr/check", {"key": key})

    def get_login_status(self):
        data = self._get("/login/status")
        if data:
            inner = data.get("data", {})
            if inner.get("code") == 200:
                return inner
        return None

    # --- HTTP helper ---

    def _get(self, path, params=None, auth=False):
        if not auth and not self._ready:
            self.start()
        headers = {}
        if self._cookie:
            headers["Cookie"] = self._cookie
        for attempt in range(3):
            try:
                r = self._session.get(f"{self._base}{path}", params=params,
                                      headers=headers, timeout=15)
                if r.status_code == 200:
                    return r.json()
                if r.status_code == 500:
                    return None
                if attempt < 2:
                    time.sleep(0.5)
            except requests.exceptions.ConnectionError:
                if attempt < 2 and not auth:
                    logger.warning("Connection refused, restarting...")
                    self._ready = False
                    self.start()
                    time.sleep(1)
            except Exception as e:
                logger.warning("API request failed: %s", e)
                return None
        return None

    # --- search ---

    @staticmethod
    def _parse_artists(val):
        if isinstance(val, list):
            return ", ".join(a.get("name", "") for a in val if a.get("name"))
        if isinstance(val, str):
            return val
        return ""

    @staticmethod
    def _parse_duration(ms):
        if ms and ms > 1000:
            return ms // 1000
        return ms or 0

    def _build_song(self, s, include_pic=True):
        """Build a unified song dict from raw API response item."""
        ar = s.get("ar") or s.get("artists", [])
        al = s.get("al") or s.get("album", {})
        dur = s.get("dt") or s.get("duration", 0)
        result = {
            "id": s["id"],
            "name": s["name"],
            "artists": self._parse_artists(ar),
            "album": al.get("name", "") if isinstance(al, dict) else str(al or ""),
            "duration": self._parse_duration(dur),
            "_server": "netease",
        }
        if include_pic:
            pic = ""
            if isinstance(al, dict):
                pic = al.get("picUrl", "") or ""
            if not pic and isinstance(ar, list) and ar:
                pic = ar[0].get("img1v1Url", "")
            result["pic_url"] = pic
        return result

    def search(self, keyword, limit=20, type=1):
        data = self._get("/search",
                         {"keywords": keyword, "limit": limit, "type": type})
        if not data or data.get("code") != 200:
            return []
        songs = data.get("result", {}).get("songs", [])
        return [self._build_song(s) for s in songs][:limit]

    # --- song URL ---

    def get_song_url(self, song_id, server=None, level="exhigh"):
        url = self._try_song_url(song_id, level)
        if url:
            return url
        for fallback_level in ("lossless", "hires", "higher", "standard"):
            url = self._try_song_url(song_id, fallback_level)
            if url:
                logger.info("song %s: fell back to level %s", song_id, fallback_level)
                return url
        return None

    def _try_song_url(self, song_id, level):
        data = self._get("/song/url/v1", {"id": song_id, "level": level})
        if not data or data.get("code") != 200:
            return None
        for item in data.get("data", []):
            if item["id"] == song_id and item.get("url"):
                return item["url"]
        return None

    # --- lyrics ---

    def get_lyrics(self, song_id, server=None):
        data = self._get("/lyric", {"id": song_id})
        if not data or data.get("code") != 200:
            return []
        lrc = data.get("lrc", {}).get("lyric", "")
        if not lrc:
            return []
        return MusicBackend.parse_lrc(lrc)

    @staticmethod
    def parse_lrc(lrc_text):
        """Parse LRC format: [mm:ss.xx]text → [(time_sec, text), ...] sorted by time."""
        lines = []
        for line in lrc_text.split("\n"):
            line = line.strip()
            if not line:
                continue
            match = re.match(r"\[(\d+):(\d+(?:\.\d+)?)\](.*)", line)
            if match:
                mins = int(match.group(1))
                secs = float(match.group(2))
                text = match.group(3).strip()
                if text:
                    lines.append((mins * 60 + secs, text))
        lines.sort(key=lambda x: x[0])
        return lines

    # --- comments ---

    def get_comments(self, song_id, limit=50):
        data = self._get("/comment/music", {"id": song_id, "limit": limit})
        if not data or data.get("code") != 200:
            return []
        cd = data.get("data", {})
        hot = cd.get("hotComments") or cd.get("topComments") or cd.get("comments", [])
        return [c.get("content", "") for c in hot if c.get("content")]

    # --- playlists ---

    def get_playlists(self, keyword=None, limit=20):
        if keyword:
            data = self._get("/search",
                             {"keywords": keyword, "type": 1000, "limit": limit})
            if not data:
                return []
            playlists = data.get("result", {}).get("playlists", [])
        else:
            data = self._get("/top/playlist", {"limit": limit})
            if not data:
                return []
            playlists = data.get("playlists", []) or data.get("result", {}).get("playlists", [])
        return [{"id": p["id"], "name": p["name"],
                 "cover": p.get("coverImgUrl", ""),
                 "count": p.get("trackCount", 0)} for p in playlists]

    def get_playlist_songs(self, playlist_id):
        data = self._get("/playlist/track/all", {"id": playlist_id})
        if not data or data.get("code") != 200:
            return []
        return [self._build_song(s, include_pic=False) for s in data.get("songs", [])]

    def get_top_songs(self, idx=0):
        data = self._get("/top/list", {"idx": idx})
        if not data or data.get("code") != 200:
            return []
        return [self._build_song(t) for t in data.get("playlist", {}).get("tracks", [])]

    @property
    def server_label(self):
        return "网易云"


_backend = None


def get_backend():
    global _backend
    if _backend is None:
        _backend = MusicBackend()
    return _backend
