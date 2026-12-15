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
        "status": "BrainClip Backend Running (Optimized Fast Mode)",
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

        formats = result.get("formats", [])
        mp4_url = None

        # सबसे पहले हल्का Combined MP4 (360p / itag 18) चुनें ताकि फ़ोन पर तेज़ प्रोसेस हो
        for f in formats:
            if f.get("itag") == 18 and f.get("url"):
                mp4_url = f["url"]
                break

        # अगर itag 18 न मिले तो कोई भी छोटा Combined MP4 लें
        if not mp4_url:
            mp4_formats = [f for f in formats if "mp4" in f.get("mimeType", "") and f.get("url")]
            if mp4_formats:
                mp4_url = mp4_formats[-1]["url"]

        if not mp4_url:
            for f in result.get("adaptiveFormats", []):
                if "video/mp4" in f.get("mimeType", "") and f.get("url"):
                    mp4_url = f["url"]
                    break

        if not mp4_url:
            return jsonify({"error": "No MP4 stream returned by API"}), 500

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
            return jsonify({"error": "Downloaded file was empty"}), 502

        return send_file(file_path, as_attachment=True, download_name="video.mp4", mimetype="video/mp4")

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
    
