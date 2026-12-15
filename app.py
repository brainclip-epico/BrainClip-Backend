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
        "status": "BrainClip Backend Running (Smart Fallback Mode)",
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
        res = requests.get(api_url, headers=headers, params=params, timeout=25)
        result = res.json()

        # अगर RapidAPI ने कोटा या कोई एरर मैसेज भेजा है तो साफ़ दिखाएं
        if res.status_code != 200 or "message" in result:
            api_msg = result.get("message") or result.get("error") or f"API Status {res.status_code}"
            return jsonify({"error": f"RapidAPI Error: {api_msg}"}), 502

        formats = result.get("formats", [])
        adaptive = result.get("adaptiveFormats", [])
        mp4_url = None

        # 1. सबसे पहले 360p Combined MP4 (itag 18) ढूंढें
        for f in formats:
            if f.get("itag") == 18 and f.get("url"):
                mp4_url = f["url"]
                break

        # 2. कोई भी अन्य Combined MP4 ढूंढें
        if not mp4_url:
            for f in formats:
                if "mp4" in f.get("mimeType", "") and f.get("url"):
                    mp4_url = f["url"]
                    break

        # 3. अगर Combined न मिले तो adaptiveFormats में से सबसे छोटा MP4 वीडियो लें
        if not mp4_url:
            mp4_adaptive = [f for f in adaptive if "video/mp4" in f.get("mimeType", "") and f.get("url")]
            if mp4_adaptive:
                mp4_url = mp4_adaptive[-1]["url"]

        if not mp4_url:
            status_info = result.get("status", "unknown")
            return jsonify({
                "error": f"Stream locked by YouTube (status: {status_info}). Try another public non-live video."
            }), 500

        dl_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Referer": "https://www.youtube.com/"
        }

        file_path = f"/tmp/{uuid.uuid4()}.mp4"
        video_data = requests.get(mp4_url, headers=dl_headers, stream=True, timeout=60)
        video_data.raise_for_status()

        with open(file_path, "wb") as f:
            for chunk in video_data.iter_content(chunk_size=16384):
                if chunk:
                    f.write(chunk)

        if not os.path.exists(file_path) or os.path.getsize(file_path) < 10000:
            return jsonify({"error": "Downloaded file was empty (0 bytes)"}), 502

        return send_file(file_path, as_attachment=True, download_name="video.mp4", mimetype="video/mp4")

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
    
