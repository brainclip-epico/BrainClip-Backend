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
        "status": "BrainClip Backend Running (RapidAPI Mode)",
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

        # Combined MP4 स्ट्रीम (जिसमें ऑडियो और वीडियो दोनों हों) सबसे पहले चुनें
        formats = result.get("formats", [])
        adaptive_formats = result.get("adaptiveFormats", [])
        mp4_url = None

        for f in formats:
            if "mp4" in f.get("mimeType", "") and f.get("url"):
                mp4_url = f["url"]
                break

        # अगर formats में न मिले तो adaptiveFormats से MP4 लें
        if not mp4_url:
            for f in adaptive_formats:
                if "video/mp4" in f.get("mimeType", "") and f.get("url"):
                    mp4_url = f["url"]
                    break

        if not mp4_url:
            return jsonify({"error": "Could not fetch MP4 stream", "details": result}), 500

        # वीडियो को /tmp में डाउनलोड करके फ्रंटएंड को भेजें
        file_path = f"/tmp/{uuid.uuid4()}.mp4"
        video_data = requests.get(mp4_url, stream=True, timeout=60)
        with open(file_path, "wb") as f:
            for chunk in video_data.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        return send_file(file_path, as_attachment=True, download_name="video.mp4")

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
    
