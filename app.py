"""
app.py  –  Sign Language Detector  |  Flask + SocketIO + MediaPipe
Supports Python 3.7+
"""
from __future__ import annotations
import sys, os, io, base64, time, json, math
from threading import Lock

# ── Compatibility shim for Python 3.7 / 3.8 ─────────────────────────────────
if sys.version_info < (3, 9):
    from typing import Optional, Tuple, Dict, Any
else:
    from typing import Optional, Tuple, Dict, Any

from flask import Flask, render_template, jsonify, request, Response
from flask_socketio import SocketIO, emit

import cv2
import numpy as np
import mediapipe as mp

from sign_classifier import classify_sign, SignAnalytics, SIGNS

# ── App setup ─────────────────────────────────────────────────────────────────
app     = Flask(__name__)
app.config["SECRET_KEY"] = "signlang-secret-2024"
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

# ── MediaPipe hands ───────────────────────────────────────────────────────────
mp_hands   = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_styles  = mp.solutions.drawing_styles

_hands_lock = Lock()
_hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.5,
)

# ── Global session state ──────────────────────────────────────────────────────
analytics           = SignAnalytics()
confidence_threshold = 0.50          # default; adjustable via UI
sentence_buffer     = []             # sentence builder
last_sign           = None
last_sign_time      = 0.0
SIGN_COOLDOWN       = 1.2            # seconds between same sign added to sentence

# ── TTS helpers ───────────────────────────────────────────────────────────────
def _try_speak(text: str) -> None:
    """Non-blocking TTS attempt (pyttsx3 or gTTS fallback)."""
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    except Exception:
        try:
            from gtts import gTTS
            import tempfile, playsound
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                gTTS(text=text, lang="en").save(f.name)
                playsound.playsound(f.name)
        except Exception:
            pass   # TTS unavailable – silent


# ─────────────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html", signs=SIGNS)


@app.route("/api/signs")
def get_signs():
    return jsonify({"signs": SIGNS})


@app.route("/api/analytics")
def get_analytics():
    return jsonify(analytics.summary())


@app.route("/api/roc")
def get_roc():
    return jsonify(analytics.roc_data())


@app.route("/api/set_threshold", methods=["POST"])
def set_threshold():
    global confidence_threshold
    data = request.get_json(force=True)
    val  = float(data.get("threshold", 0.5))
    confidence_threshold = max(0.1, min(0.99, val))
    return jsonify({"threshold": confidence_threshold})


@app.route("/api/reset")
def reset_analytics():
    global analytics, sentence_buffer, last_sign
    analytics      = SignAnalytics()
    sentence_buffer = []
    last_sign      = None
    return jsonify({"status": "reset"})


@app.route("/api/sentence", methods=["GET", "DELETE"])
def sentence_endpoint():
    global sentence_buffer
    if request.method == "DELETE":
        sentence_buffer = []
        return jsonify({"sentence": ""})
    return jsonify({"sentence": " ".join(sentence_buffer)})


# ─────────────────────────────────────────────────────────────────────────────
# SocketIO – frame processing
# ─────────────────────────────────────────────────────────────────────────────

@socketio.on("frame")
def handle_frame(data):
    global last_sign, last_sign_time, confidence_threshold

    try:
        # Decode base64 JPEG from browser
        header, encoded = data.split(",", 1)
        img_bytes = base64.b64decode(encoded)
        np_arr    = np.frombuffer(img_bytes, np.uint8)
        frame     = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if frame is None:
            return

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        with _hands_lock:
            results = _hands.process(rgb)

        sign      = None
        confidence = 0.0
        hand_data  = []

        if results.multi_hand_landmarks:
            for hand_lm in results.multi_hand_landmarks:
                lm_list = hand_lm.landmark   # list of 21 landmarks
                sign, confidence = classify_sign(lm_list, confidence_threshold)

                # Collect landmark positions for overlay rendering in JS
                pts = [{"x": round(lm.x, 4), "y": round(lm.y, 4)} for lm in lm_list]
                hand_data.append(pts)

        # Update analytics
        analytics.update(sign, confidence)

        # Sentence builder: add sign if new or enough time has passed
        now = time.time()
        if sign and (sign != last_sign or (now - last_sign_time) > SIGN_COOLDOWN):
            sentence_buffer.append(sign)
            if len(sentence_buffer) > 20:
                sentence_buffer.pop(0)
            last_sign      = sign
            last_sign_time = now

        emit("result", {
            "sign":       sign,
            "confidence": round(confidence, 3),
            "sentence":   " ".join(sentence_buffer),
            "hands":      hand_data,
            "analytics":  analytics.summary(),
        })

    except Exception as e:
        emit("error", {"message": str(e)})


@socketio.on("speak_sentence")
def handle_speak(data):
    sentence = data.get("sentence", "")
    if sentence:
        import threading
        t = threading.Thread(target=_try_speak, args=(sentence,), daemon=True)
        t.start()
    emit("speak_ack", {"status": "ok"})


if __name__ == "__main__":
    print("=" * 60)
    print("  Sign Language Detector  –  Starting on http://127.0.0.1:5000")
    print("=" * 60)
    socketio.run(app, host="0.0.0.0", port=5000, debug=False)
