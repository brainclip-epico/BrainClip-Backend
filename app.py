from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
import yt_dlp
import os
import uuid
import shutil

app = Flask(__name__)
CORS(app)

@app.route('/', methods=['GET'])
def home():
    return jsonify({
        "status": "BrainClip Backend Running",
        "yt_dlp_version": yt_dlp.version.__version__,
        "ffmpeg_installed": shutil.which("ffmpeg") is not None,
        "node_installed": shutil.which("node") is not None,
        "cookies_found": os.path.exists("cookies.txt")
    })

@app.route('/download', methods=['POST'])
def download_video():
    data = request.json
    if not data or 'url' not in data:
        return jsonify({"error": "No URL provided"}), 400
    
    url = data['url']
    file_id = str(uuid.uuid4())
    output_template = f"/tmp/{file_id}.%(ext)s"
    
    ydl_opts = {
        'format': 'bv*+ba/b',
        'outtmpl': output_template,
        'merge_output_format': 'mp4',
        'noplaylist': True,
        'verbose': True,
    }
    
    if os.path.exists('cookies.txt'):
        ydl_opts['cookiefile'] = 'cookies.txt'
        # कुकीज़ के साथ केवल web और mweb क्लाइंट ही सपोर्टेड हैं
        ydl_opts['extractor_args'] = {
            'youtube': {
                'player_client': ['web', 'mweb']
            }
        }
    else:
        ydl_opts['extractor_args'] = {
            'youtube': {
                'player_client': ['tv_embedded', 'android_vr']
            }
        }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            downloaded_file = ydl.prepare_filename(info)
            mp4_file = f"/tmp/{file_id}.mp4"
            final_path = mp4_file if os.path.exists(mp4_file) else downloaded_file
            
        return send_file(final_path, as_attachment=True, download_name="video.mp4")
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
    
