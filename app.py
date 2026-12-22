import os
import json
import yt_dlp
import google.generativeai as genai
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "Clipping Video AI Engine is Running!"})

@app.route("/process", methods=["POST"])
def process_video():
    data = request.json or {}
    url = data.get("url", "")
    target_lang = data.get("lang", "Arabic")
    word_count = data.get("words", "150")

    if not url:
        return jsonify({"error": "No video URL provided"}), 400

    try:
        ydl_opts = {"quiet": True, "skip_download": True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            title = info.get("title", "Video")
            duration = info.get("duration", 0)
            description = info.get("description", "")[:3000]

        mins, secs = divmod(duration, 60)
        duration_str = f"{mins:02d}:{secs:02d}"

        prompt = f"""
        Analyze this video titled "{title}" (Duration: {duration_str}).
        Description/Context: {description}
        Provide a JSON response ONLY (no markdown) with:
        1. "summary": A concise summary in {target_lang} strictly around {word_count} words.
        2. "words_estimate": Estimated total spoken words number.
        3. "chars_estimate": Estimated total characters number.
        4. "clips": A list of 3 viral short clip suggestions, each having "title", "start" (MM:SS), "end" (MM:SS), and "score" (e.g. "96%").
        5. "dubbing_script": A short translated voiceover script in {target_lang}.
        """

        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt)
        clean_text = response.text.replace("```json", "").replace("```", "").strip()
        ai_result = json.loads(clean_text)

        return jsonify({
            "title": title,
            "duration": duration_str,
            "ai": ai_result
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
