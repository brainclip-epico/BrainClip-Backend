from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
import requests
import os
import uuid
import re

app = Flask(__name__)
CORS(app)

RAPIDAPI_KEY = os.environ.get("RAPIDAPI_KEY", "a8a88fec3amsh018990c156bcf5fp1b1b1ejsn8c7c8437b948")
RAPIDAPI_HOST = "ytstream-download-youtube-videos.p.rapidapi.com"

def extract_video_id(url):
    match = re.search(r"(?:v=|\/|youtu\.be\/)([0-9A-Za-z_-]{11})", url)
    return match.group(1) if match else None

@app.route('/', methods=['GET'])
def home():
    return jsonify({
        "status": "BrainClip Backend Running (RapidAPI Fixed)",
        "api_configured": bool(RAPIDAPI_KEY)
    })

@app.route('/download', methods=['POST'])
def download_video():
    data = request.json
    if not data or 'url' not in data:
        return jsonify({"error": "No URL provided"}), 400

    video_id = extract_video_id(data['url'])
    if not video_id:
        return jsonify({"error": "Invalid YouTube URL"}), 400

    api_url = f"https://{RAPIDAPI_HOST}/dl"
    headers = {
        "x-rapidapi-key": RAPIDAPI_KEY,
        "x-rapidapi-host": RAPIDAPI_HOST
    }
    params = {"id": video_id}

    try:
        res = requests.get(api_url, headers=headers, params=params, timeout=30)
        result = res.json()

        # Combined MP4 (ऑडियो + वीडियो) सबसे पहले चुनें (जैसे itag 18 या 22)
        formats = result.get("formats", [])
        mp4_url = None

        for f in formats:
            if "mp4" in f.get("mimeType", "") and f.get("url"):
                mp4_url = f["url"]
                break

        if not mp4_url:
            for f in result.get("adaptiveFormats", []):
                if "video/mp4" in f.get("mimeType", "") and f.get("url"):
                    mp4_url = f["url"]
                    break

        if not mp4_url:
            return jsonify({"error": "No MP4 stream returned by API", "details": result}), 500

        # असली ब्राउज़र हेडर के साथ डाउनलोड करें ताकि 0-byte फ़ाइल न आए
        dl_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Referer": "https://www.youtube.com/"
        }

        file_path = f"/tmp/{uuid.uuid4()}.mp4"
        with requests.
        
