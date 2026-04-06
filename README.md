# AI Thumbnail Prompt Generator from Image

## Project structure

```text
project/
|-- app.py
|-- requirements.txt
|-- .env
|-- README.md
|-- templates/
|   |-- index.html
|   `-- result.html
`-- static/
    |-- css/
    |   `-- styles.css
    `-- js/
        `-- app.js
```

## Backend functions

- `analyze_image(image_bytes, mime_type, context="")`
- `enhance_prompt(data)`
- `build_prompt(data, text_override=None)`
- `generate_variations(data, n=5)`

## Example API endpoint

### `POST /generate-thumbnail-prompt`

Multipart form-data fields:

- `image`: required image file
- `context`: optional text context

### `POST /generate-thumbnail-image`

JSON body fields:

- `prompt`: required final thumbnail prompt

## Example input

```bash
curl -X POST http://127.0.0.1:5000/generate-thumbnail-prompt ^
  -F "image=@example.jpg" ^
  -F "context=YouTube video about survival challenge"
```

## Example output JSON

```json
{
  "image_name": "example.jpg",
  "context": "YouTube video about survival challenge",
  "analysis": {
    "subject": {
      "main_object": "mud-covered man",
      "action": "holding a broken compass",
      "details": "wet jacket, exhausted face, dirt on hands"
    },
    "emotions": {
      "feeling": "fear",
      "expression": "wide eyes and tense jaw",
      "lighting": "cold storm light with sharp rim light",
      "energy": "survival urgency"
    },
    "composition": {
      "camera_angle": "close-up",
      "framing": "slightly off-center",
      "background": "rainy forest blurred behind him",
      "focus": "the face and broken compass"
    },
    "text_suggestion": "LOST HERE",
    "image_hook": "A desperate survival moment creates instant curiosity."
  },
  "enhanced_data": {
    "subject": {
      "main_object": "mud-covered man",
      "action": "holding a broken compass in a dramatic moment",
      "details": "wet jacket, exhausted face, dirt on hands, hyper-clear focal detail, thumbnail-friendly contrast, oversized emotional readability"
    },
    "emotions": {
      "feeling": "fear",
      "expression": "wide eyes and tense jaw, highly expressive facial reaction",
      "lighting": "cold storm light with sharp rim light, extreme contrast",
      "energy": "survival urgency, viral tension"
    },
    "composition": {
      "camera_angle": "close-up",
      "framing": "slightly off-center",
      "background": "rainy forest blurred behind him, clean separation from the subject",
      "focus": "the face and broken compass"
    },
    "text_suggestion": "LOST HERE",
    "image_hook": "A desperate survival moment creates instant curiosity.",
    "viral_enhancer": {
      "exaggeration": "Boosted emotional clarity and visual contrast.",
      "curiosity": "Added intrigue through stronger action phrasing and hook positioning.",
      "intensity": "Raised urgency with punchier lighting, expression, and energy cues."
    }
  },
  "final_prompt": "Create a highly clickable YouTube thumbnail...",
  "variations": [
    {
      "index": 1,
      "text": "LOST HERE",
      "prompt": "Create a highly clickable YouTube thumbnail...",
      "changes": {
        "camera_angle": "extreme close-up",
        "framing": "on the left third with aggressive crop",
        "background": "a blurred but high-contrast background with bright color separation",
        "focus": "the eyes and the central emotional trigger",
        "lighting": "fiery edge light, punchy highlights, crisp rim light"
      }
    }
  ]
}
```

## Generate image from final prompt

```bash
curl -X POST http://127.0.0.1:5000/generate-thumbnail-image ^
  -H "Content-Type: application/json" ^
  -d "{\"prompt\":\"Create a highly clickable YouTube thumbnail...\"}"
```

## Run locally

1. Create `.env`

```env
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_IMAGE_MODEL=gemini-2.5-flash-image
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Start the app

```bash
python app.py
```

4. Open the UI

```text
http://127.0.0.1:5000
```
