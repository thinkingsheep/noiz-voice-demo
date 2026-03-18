"""
Noiz.ai Demo Server
Run: python server.py
Open: http://localhost:5000
"""

from flask import Flask, request, jsonify, send_file, Response
import requests
import io

API_KEY = "Yzc1YTUwNDQtM2EwZS00ZWI0LTk4NDItYTM1M2EzZDhiNmE5JHRoaW5raW5nc2hlZXA4MEBnbWFpbC5jb20="
BASE_URL = "https://noiz.ai/v1"
HEADERS = {"Authorization": API_KEY}

app = Flask(__name__)


@app.route("/")
def index():
    return send_file("index.html")


@app.route("/api/voices")
def voices():
    params = {k: v for k, v in request.args.items()}
    resp = requests.get(f"{BASE_URL}/voices", headers=HEADERS, params=params)
    return jsonify(resp.json())


@app.route("/api/emotion-enhance", methods=["POST"])
def emotion_enhance():
    body = request.get_json()
    resp = requests.post(
        f"{BASE_URL}/emotion-enhance",
        headers={**HEADERS, "Content-Type": "application/json"},
        json=body,
    )
    return jsonify(resp.json())


@app.route("/api/tts", methods=["POST"])
def tts():
    form = request.get_json()
    resp = requests.post(
        f"{BASE_URL}/text-to-speech",
        headers=HEADERS,
        data=form,
    )
    ct = resp.headers.get("Content-Type", "")
    if "audio" in ct or "octet" in ct:
        duration = resp.headers.get("X-Audio-Duration", "")
        fmt = form.get("output_format", "mp3")
        mime = "audio/mpeg" if fmt == "mp3" else "audio/wav"
        response = Response(resp.content, mimetype=mime)
        if duration:
            response.headers["X-Audio-Duration"] = duration
        return response
    else:
        return jsonify(resp.json()), resp.status_code


if __name__ == "__main__":
    print("Noiz Demo running at http://localhost:5000")
    app.run(debug=False, port=5000)
