"""Serve the app and send reports through a configured Gmail account."""

import json
import os
import smtplib
import time
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage
from email.utils import formataddr
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


APP_DIR = Path(__file__).resolve().parent


def load_local_environment():
    env_file = APP_DIR / ".env"
    if not env_file.is_file():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


load_local_environment()

REPORT_TO = os.environ.get("REPORT_TO") or os.environ.get("SMTP_USER", "")
ALLOWED_EXT = {".html", ".css", ".js", ".jpg", ".jpeg", ".png", ".ico"}
CACHE_SECONDS = 600
_videos_cache = {"time": 0, "data": None}
_report_log = {}
MAX_REPORT_LENGTH = 10_000
YOUTUBE_HANDLE = "@AiBrain_office"
YOUTUBE_API_BASE = "https://www.googleapis.com/youtube/v3"


def youtube_api_get(resource, params):
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        raise RuntimeError("Set YOUTUBE_API_KEY to load the channel videos.")
    query = urllib.parse.urlencode({**params, "key": api_key})
    request = urllib.request.Request(f"{YOUTUBE_API_BASE}/{resource}?{query}")
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try:
            details = json.load(error)
            reason = details.get("error", {}).get("message", "YouTube API request failed.")
        except (ValueError, AttributeError):
            reason = "YouTube API request failed."
        raise RuntimeError(reason) from error
    except urllib.error.URLError as error:
        raise RuntimeError("Could not connect to YouTube.") from error


def get_channel_videos():
    if _videos_cache["data"] and time.time() - _videos_cache["time"] < CACHE_SECONDS:
        return _videos_cache["data"]
    data = fetch_channel_videos()
    _videos_cache.update(time=time.time(), data=data)
    return data


def fetch_channel_videos():
    channel_data = youtube_api_get("channels", {
        "part": "snippet,contentDetails",
        "forHandle": YOUTUBE_HANDLE,
        "maxResults": 1,
    })
    channels = channel_data.get("items", [])
    if not channels:
        raise RuntimeError(f"Could not find YouTube channel {YOUTUBE_HANDLE}.")

    channel = channels[0]
    channel_title = channel["snippet"]["title"]
    uploads_playlist = channel["contentDetails"]["relatedPlaylists"]["uploads"]
    playlist_items = []
    page_token = None

    while True:
        params = {"part": "snippet,contentDetails", "playlistId": uploads_playlist, "maxResults": 50}
        if page_token:
            params["pageToken"] = page_token
        page = youtube_api_get("playlistItems", params)
        playlist_items.extend(page.get("items", []))
        page_token = page.get("nextPageToken")
        if not page_token:
            break

    videos = []
    for start in range(0, len(playlist_items), 50):
        batch = playlist_items[start:start + 50]
        video_ids = [item.get("contentDetails", {}).get("videoId") for item in batch]
        video_ids = [video_id for video_id in video_ids if video_id]
        if not video_ids:
            continue
        details = youtube_api_get("videos", {
            "part": "snippet,statistics",
            "id": ",".join(video_ids),
            "maxResults": 50,
        })
        by_id = {video["id"]: video for video in details.get("items", [])}
        for item in batch:
            video_id = item.get("contentDetails", {}).get("videoId")
            video = by_id.get(video_id)
            if not video:
                continue
            snippet = video.get("snippet", {})
            stats = video.get("statistics", {})
            thumbnails = snippet.get("thumbnails", {})
            thumbnail = thumbnails.get("high") or thumbnails.get("medium") or thumbnails.get("default", {})
            videos.append({
                "id": video_id,
                "title": snippet.get("title", "Untitled video"),
                "thumbnail": thumbnail.get("url", ""),
                "publishedAt": snippet.get("publishedAt", ""),
                "viewCount": stats.get("viewCount"),
                "likeCount": stats.get("likeCount"),
                "commentCount": stats.get("commentCount"),
            })
    return {"channelTitle": channel_title, "channelHandle": YOUTUBE_HANDLE, "videos": videos}


def send_email(subject, body, to):
    resend_key = os.environ.get("RESEND_API_KEY", "").strip()
    if resend_key:  # HTTPS API: works on hosts that block SMTP ports
        payload = json.dumps({"from": "AiBrainApp2 <onboarding@resend.dev>", "to": [to],
                              "subject": subject, "text": body}).encode()
        req = urllib.request.Request("https://api.resend.com/emails", data=payload, method="POST", headers={
            "Authorization": f"Bearer {resend_key}", "Content-Type": "application/json",
            "User-Agent": "aibrain-app/1.0"})
        urllib.request.urlopen(req, timeout=25).close()
        return
    username = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_APP_PASSWORD", "").replace(" ", "").strip()
    if not username or not password:
        raise RuntimeError("Email is not configured. Set RESEND_API_KEY, or SMTP_USER and SMTP_APP_PASSWORD.")
    sender_name = os.environ.get("SMTP_NAME", "AiBrainApp2").strip() or "AiBrainApp2"
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr((sender_name, username))
    message["To"] = to
    message.set_content(body)
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(username, password)
        smtp.send_message(message)


class AppHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP_DIR), **kwargs)

    def send_json(self, status, payload):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/send-report":
            self.send_json(404, {"error": "Not found."})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_REPORT_LENGTH + 1000:
                self.send_json(400, {"error": "Report is empty or too large."})
                return
            request_data = json.loads(self.rfile.read(length))
            issue = request_data.get("issue", "").strip()
            reporter = request_data.get("reporter", "").strip()
            if not issue:
                self.send_json(400, {"error": "Please enter a report first."})
                return
            if len(issue) > MAX_REPORT_LENGTH:
                self.send_json(400, {"error": "Keep the report under 10,000 characters."})
                return
            if not isinstance(reporter, str) or len(reporter) > 100:
                self.send_json(400, {"error": "The name must be 100 characters or fewer."})
                return
        except (ValueError, AttributeError, json.JSONDecodeError):
            self.send_json(400, {"error": "The report could not be read."})
            return

        ip = (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()
        recent = [t for t in _report_log.get(ip, []) if time.time() - t < 3600]
        if len(recent) >= 5:
            self.send_json(429, {"error": "Too many reports. Please try again later."})
            return
        _report_log[ip] = recent + [time.time()]
        if not REPORT_TO:
            self.send_json(503, {"error": "Email is not configured. Set REPORT_TO on the server."})
            return
        body = f"Reported by: {reporter or 'App user'}\nAbout: {issue}\n"
        try:
            send_email("New report from AiBrainApp2", body, REPORT_TO)
        except RuntimeError as error:
            self.send_json(503, {"error": str(error)})
            return
        except (OSError, smtplib.SMTPException) as error:
            self.log_error("Could not send report email: %s", error)
            self.send_json(502, {"error": "The email could not be sent. Check the server email setup."})
            return

        self.send_json(200, {"message": "Report sent."})

    def is_public_file(self):
        path = urllib.parse.urlparse(self.path).path
        if path in ("/", ""):
            return True
        name = path.lstrip("/")
        return "/" not in name and not name.startswith(".") and Path(name).suffix.lower() in ALLOWED_EXT

    def do_HEAD(self):
        if not self.is_public_file():
            self.send_error(404)
            return
        super().do_HEAD()

    def do_GET(self):
        if urllib.parse.urlparse(self.path).path == "/api/youtube-videos":
            try:
                self.send_json(200, get_channel_videos())
            except RuntimeError as error:
                self.send_json(503, {"error": str(error)})
            except (OSError, KeyError, TypeError, ValueError):
                self.log_error("Could not load YouTube channel videos")
                self.send_json(502, {"error": "Could not load the channel videos from YouTube."})
            return
        if not self.is_public_file():
            self.send_error(404)
            return
        super().do_GET()


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    port = int(os.environ.get("PORT", "8001"))
    server = ThreadingHTTPServer((host, port), AppHandler)
    print(f"App running at http://{host}:{port}")
    print("Press Ctrl+C to stop the server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()
