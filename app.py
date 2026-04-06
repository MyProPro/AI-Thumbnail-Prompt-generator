import copy
import base64
import io
import json
import os
import re
from typing import Any, Dict, List, Tuple

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from google import genai
from google.genai import types
from PIL import Image

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

VISION_SYSTEM_PROMPT = """You are a senior YouTube thumbnail strategist and image analyst.

Analyze an uploaded image and convert it into structured thumbnail prompt data.

Return JSON only.
Do not wrap the JSON in markdown fences.
Keep the text suggestion short, viral, and maximum 3 words.
Focus on clickable, high-converting thumbnail attributes:
- clear subject
- visible action
- strong emotion
- bold composition
- dramatic lighting
- curiosity and intensity
"""

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
ALLOWED_MIME_TYPES = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}

THUMBNAIL_TEMPLATE = """Create a highly clickable YouTube thumbnail.

Subject:
A {subject} {action} with {details}

Emotions:
The image should evoke {emotion}, with {expression},
dramatic lighting, high contrast, {lighting},
creating a {energy} feeling

Composition:
{camera_angle} shot, subject positioned {framing},
{background}, cinematic depth of field,
focus on {focus}

Text:
Bold white text with thick black outline saying:
"{text}"
placed in the upper right corner,
large and highly readable"""


def create_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set.")
    return genai.Client(api_key=api_key)


def validate_image_upload() -> Tuple[bytes, str, str]:
    image_file = request.files.get("image")
    if not image_file or not image_file.filename:
        raise ValueError("Image file is required.")

    image_bytes = image_file.read()
    if not image_bytes:
        raise ValueError("Uploaded image is empty.")

    try:
        image = Image.open(io.BytesIO(image_bytes))
        image.verify()
        image_format = (image.format or "").upper()
    except Exception as exc:
        raise ValueError("Uploaded file is not a valid image.") from exc

    mime_type = next(
        (mime for mime, file_format in ALLOWED_MIME_TYPES.items() if file_format == image_format),
        None,
    )
    if not mime_type:
        raise ValueError("Only JPG, PNG, and WEBP images are supported.")

    return image_bytes, mime_type, image_file.filename


def strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^```json\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^```\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def parse_json_response(text: str) -> Dict[str, Any]:
    cleaned = strip_code_fences(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            raise ValueError("Model response was not valid JSON.")
        return json.loads(match.group(0))


def sanitize_phrase(value: Any, fallback: str) -> str:
    text = str(value or "").strip()
    text = re.sub(r"\s+", " ", text)
    return text if text else fallback


def normalize_text_suggestion(text: Any) -> str:
    normalized = re.sub(r"[^A-Za-z0-9\s!?]", "", str(text or "")).strip()
    if not normalized:
        normalized = "NO WAY"
    words = normalized.split()
    normalized = " ".join(words[:3]).upper()
    return normalized or "NO WAY"


def sanitize_analysis(data: Dict[str, Any]) -> Dict[str, Any]:
    subject = data.get("subject", {}) if isinstance(data.get("subject"), dict) else {}
    emotions = data.get("emotions", {}) if isinstance(data.get("emotions"), dict) else {}
    composition = data.get("composition", {}) if isinstance(data.get("composition"), dict) else {}

    return {
        "subject": {
            "main_object": sanitize_phrase(subject.get("main_object"), "person"),
            "action": sanitize_phrase(subject.get("action"), "reacting dramatically"),
            "details": sanitize_phrase(
                subject.get("details"),
                "sharp facial detail, bold styling, highly visible visual cues",
            ),
        },
        "emotions": {
            "feeling": sanitize_phrase(emotions.get("feeling"), "surprise"),
            "expression": sanitize_phrase(emotions.get("expression"), "wide eyes and intense expression"),
            "lighting": sanitize_phrase(emotions.get("lighting"), "golden rim light and punchy highlights"),
            "energy": sanitize_phrase(emotions.get("energy"), "high-stakes viral"),
        },
        "composition": {
            "camera_angle": sanitize_phrase(composition.get("camera_angle"), "close-up"),
            "framing": sanitize_phrase(composition.get("framing"), "slightly off-center"),
            "background": sanitize_phrase(composition.get("background"), "a simplified high-contrast background"),
            "focus": sanitize_phrase(composition.get("focus"), "the face and key action"),
        },
        "text_suggestion": normalize_text_suggestion(data.get("text_suggestion")),
        "image_hook": sanitize_phrase(
            data.get("image_hook"),
            "a striking visual moment that instantly creates curiosity",
        ),
    }


def analyze_image(image_bytes: bytes, mime_type: str, context: str = "") -> Dict[str, Any]:
    client = create_client()
    prompt = f"""Analyze this image for a high-converting YouTube thumbnail recreation system.

Additional context from user: {context or "None"}

Return JSON with exactly this structure:
{{
  "subject": {{
    "main_object": "main subject",
    "action": "what the subject is doing",
    "details": "important visible details"
  }},
  "emotions": {{
    "feeling": "core emotional reaction",
    "expression": "facial or body expression",
    "lighting": "visible or recommended lighting style",
    "energy": "overall energy"
  }},
  "composition": {{
    "camera_angle": "best camera angle description",
    "framing": "where subject sits in frame",
    "background": "background summary",
    "focus": "what should be emphasized"
  }},
  "text_suggestion": "max 3 words",
  "image_hook": "one short sentence about why this image can attract clicks"
}}

Rules:
- Be specific and visual.
- If the image emotion is weak, recommend a stronger clickable emotion.
- Make the composition thumbnail-friendly.
- The text suggestion must be uppercase-ready and no more than 3 words.
"""

    response = client.models.generate_content(
        model=DEFAULT_MODEL,
        contents=[
            prompt,
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
        ],
        config=types.GenerateContentConfig(
            system_instruction=VISION_SYSTEM_PROMPT,
            temperature=0.35,
        ),
    )

    parsed = parse_json_response(response.text or "")
    return sanitize_analysis(parsed)


def enhance_prompt(data: Dict[str, Any]) -> Dict[str, Any]:
    enhanced = copy.deepcopy(data)

    if "dramatic" not in enhanced["subject"]["action"].lower():
        enhanced["subject"]["action"] += " in a dramatic moment"

    details = enhanced["subject"]["details"]
    for detail in [
        "hyper-clear focal detail",
        "thumbnail-friendly contrast",
        "oversized emotional readability",
    ]:
        if detail.lower() not in details.lower():
            details += f", {detail}"
    enhanced["subject"]["details"] = details

    feeling = enhanced["emotions"]["feeling"].lower()
    if not any(word in feeling for word in ["shock", "fear", "surprise", "awe", "panic", "urgency"]):
        enhanced["emotions"]["feeling"] = f"intense {enhanced['emotions']['feeling']}"

    expression = enhanced["emotions"]["expression"]
    if "expressive" not in expression.lower():
        expression += ", highly expressive facial reaction"
    enhanced["emotions"]["expression"] = expression

    lighting = enhanced["emotions"]["lighting"]
    if "rim" not in lighting.lower():
        lighting += ", crisp rim light"
    if "contrast" not in lighting.lower():
        lighting += ", extreme contrast"
    enhanced["emotions"]["lighting"] = lighting

    energy = enhanced["emotions"]["energy"]
    if "viral" not in energy.lower():
        energy += ", viral tension"
    enhanced["emotions"]["energy"] = energy

    background = enhanced["composition"]["background"]
    if "clean" not in background.lower():
        background += ", clean separation from the subject"
    enhanced["composition"]["background"] = background

    focus = enhanced["composition"]["focus"]
    if "face" not in focus.lower():
        focus += ", especially the face"
    enhanced["composition"]["focus"] = focus

    enhanced["text_suggestion"] = normalize_text_suggestion(enhanced["text_suggestion"])
    enhanced["viral_enhancer"] = {
        "exaggeration": "Boosted emotional clarity and visual contrast.",
        "curiosity": "Added intrigue through stronger action phrasing and hook positioning.",
        "intensity": "Raised urgency with punchier lighting, expression, and energy cues.",
    }
    return enhanced


def build_prompt(data: Dict[str, Any], text_override: str | None = None) -> str:
    return THUMBNAIL_TEMPLATE.format(
        subject=data["subject"]["main_object"],
        action=data["subject"]["action"],
        details=data["subject"]["details"],
        emotion=data["emotions"]["feeling"],
        expression=data["emotions"]["expression"],
        lighting=data["emotions"]["lighting"],
        energy=data["emotions"]["energy"],
        camera_angle=data["composition"]["camera_angle"],
        framing=data["composition"]["framing"],
        background=data["composition"]["background"],
        focus=data["composition"]["focus"],
        text=(text_override or data["text_suggestion"]).upper(),
    )


def build_variation_mutations(index: int) -> Dict[str, str]:
    presets = [
        {
            "camera_angle": "extreme close-up",
            "framing": "on the left third with aggressive crop",
            "background": "a blurred but high-contrast background with bright color separation",
            "focus": "the eyes and the central emotional trigger",
            "lighting": "fiery edge light, punchy highlights, crisp rim light",
        },
        {
            "camera_angle": "low-angle medium close-up",
            "framing": "centered and dominant in frame",
            "background": "a simplified cinematic background with strong depth layers",
            "focus": "the action gesture and facial tension",
            "lighting": "dramatic top light, glowing accents, extreme contrast",
        },
        {
            "camera_angle": "over-the-shoulder dramatic shot",
            "framing": "slightly off-center with strong negative space for text",
            "background": "a story-rich background with visible stakes and directional lighting",
            "focus": "the reveal moment and reaction",
            "lighting": "stormy directional light, glowing rim light, bold shadows",
        },
        {
            "camera_angle": "macro-style close-up",
            "framing": "tight crop filling the frame",
            "background": "a minimal blur background with color pop and clean separation",
            "focus": "the most shocking detail in the scene",
            "lighting": "studio punch light, reflective highlights, dramatic contrast",
        },
        {
            "camera_angle": "dynamic Dutch-angle close-up",
            "framing": "diagonal composition with foreground tension",
            "background": "a high-energy background with motion cues and cinematic haze",
            "focus": "the instant curiosity trigger",
            "lighting": "cinematic side light, electric glow, extreme contrast",
        },
    ]
    return presets[index % len(presets)]


def generate_text_variants(base_text: str, count: int) -> List[str]:
    starters = [
        base_text,
        "NO WAY",
        "SECRET TRICK",
        "YOU WON'T",
        "INSANE RESULT",
        "HIDDEN TRUTH",
        "LAST CHANCE",
    ]

    variants: List[str] = []
    for candidate in starters:
        normalized = normalize_text_suggestion(candidate)
        if normalized not in variants:
            variants.append(normalized)
        if len(variants) == count:
            break

    while len(variants) < count:
        variants.append(normalize_text_suggestion(f"{base_text} {len(variants) + 1}"))

    return variants[:count]


def generate_variations(data: Dict[str, Any], n: int = 5) -> List[Dict[str, Any]]:
    text_variants = generate_text_variants(data["text_suggestion"], n)
    variations: List[Dict[str, Any]] = []

    for index in range(n):
        variation_data = copy.deepcopy(data)
        mutation = build_variation_mutations(index)

        variation_data["composition"]["camera_angle"] = mutation["camera_angle"]
        variation_data["composition"]["framing"] = mutation["framing"]
        variation_data["composition"]["background"] = mutation["background"]
        variation_data["composition"]["focus"] = mutation["focus"]
        variation_data["emotions"]["lighting"] = mutation["lighting"]

        text_value = text_variants[index]
        variations.append(
            {
                "index": index + 1,
                "text": text_value,
                "prompt": build_prompt(variation_data, text_override=text_value),
                "changes": mutation,
            }
        )

    return variations


def build_response_payload(
    filename: str,
    context: str,
    analysis: Dict[str, Any],
    enhanced_data: Dict[str, Any],
    variations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    return {
        "image_name": filename,
        "context": context,
        "analysis": analysis,
        "enhanced_data": enhanced_data,
        "final_prompt": build_prompt(enhanced_data),
        "variations": variations,
    }


def generate_image_from_prompt(prompt: str) -> str:
    client = create_client()
    response = client.models.generate_content(
        model=IMAGE_MODEL,
        contents=[f"Generate a polished YouTube thumbnail image based on this prompt:\n\n{prompt}"],
    )

    for part in getattr(response, "parts", []) or []:
        if getattr(part, "inline_data", None) is not None:
            image = part.as_image()
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
            return f"data:image/png;base64,{encoded}"

    raise ValueError("Image generation did not return an image. Try again with a different prompt.")


@app.get("/")
def index() -> str:
    return render_template("index.html")


@app.post("/generate-thumbnail-prompt")
def generate_thumbnail_prompt() -> Any:
    try:
        image_bytes, mime_type, filename = validate_image_upload()
        context = request.form.get("context", "").strip()

        analysis = analyze_image(image_bytes, mime_type, context)
        enhanced_data = enhance_prompt(analysis)
        variations = generate_variations(enhanced_data, n=5)

        return jsonify(
            build_response_payload(
                filename=filename,
                context=context,
                analysis=analysis,
                enhanced_data=enhanced_data,
                variations=variations,
            )
        )
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.post("/generate-thumbnail-image")
def generate_thumbnail_image() -> Any:
    try:
        payload = request.get_json(silent=True) or {}
        prompt = str(payload.get("prompt", "")).strip()
        if not prompt:
            raise ValueError("Prompt is required.")

        image_data_url = generate_image_from_prompt(prompt)
        return jsonify({"prompt": prompt, "image_data_url": image_data_url})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


if __name__ == "__main__":
    app.run(debug=True)
