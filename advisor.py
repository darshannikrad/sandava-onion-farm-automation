#!/usr/bin/env python3
"""Groq irrigation advice (can only reduce or skip) and onion photo check.

export GROQ_API_KEY=...            # never commit it
python3 advisor.py photo leaf.jpg
CAMERA_URL=rtsp://... python3 advisor.py camera   # needs opencv-python-headless
"""
import base64, json, os, sys, urllib.request

TEXT_MODEL = os.getenv("GROQ_TEXT_MODEL", "openai/gpt-oss-120b")
VISION_MODEL = os.getenv("GROQ_VISION_MODEL", "qwen/qwen3.8-27b")


def ask(model, content):
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps({"model": model, "messages": [
            {"role": "user", "content": content}]}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}",
                 "Content-Type": "application/json",
                 "User-Agent": "sandava-farm/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def water_factor(facts):
    """Return (0..1, reason). Any failure returns 1, so the rules still apply."""
    try:
        text = ask(TEXT_MODEL,
            "Onion drip irrigation, Ahilyanagar, Maharashtra. Sensor facts: "
            f"{json.dumps(facts)}. What fraction of the planned pulse should run? "
            'JSON only: {"factor": 0 to 1, "reason": "short"}')
        a = json.loads(text[text.index("{"):text.rindex("}") + 1])
        return max(0.0, min(1.0, float(a["factor"]))), str(a.get("reason", ""))
    except Exception as exc:
        return 1.0, f"AI unavailable ({type(exc).__name__})"


def analyze(jpeg):
    url = "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()
    return ask(VISION_MODEL, [
        {"type": "text", "text": "Inspect this onion crop photo. List visible "
         "problems (thrips, purple blotch, Stemphylium blight, nutrient or water "
         "stress), confidence, and what to check in the field. Say if unclear. "
         "No pesticide doses."},
        {"type": "image_url", "image_url": {"url": url}}])


def snapshot():
    import cv2
    cam = cv2.VideoCapture(os.environ["CAMERA_URL"])
    ok, frame = cam.read()
    cam.release()
    if not ok:
        sys.exit("Camera did not return a frame")
    return cv2.imencode(".jpg", cv2.resize(frame, (1280, 720)))[1].tobytes()


if __name__ == "__main__":
    if sys.argv[1:2] == ["photo"] and len(sys.argv) == 3:
        with open(sys.argv[2], "rb") as f:
            print(analyze(f.read()))
    elif sys.argv[1:] == ["camera"]:
        print(analyze(snapshot()))
    else:
        print(__doc__)
