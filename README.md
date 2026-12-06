# Utility Bill Decoder

Upload a redacted K-Electric, LESCO or IESCO electricity bill to view its printed charges, taxes and payable amounts. Ask questions about the same bill. The app and batch runner share the extraction schema and prompts in `decoder.py`.

## Folder structure

```text
.
├── README.md
├── Data/
│   ├── AI App Challenge — Participant Guide.pdf
│   ├── train/bills/       # Sample bills for trying the app
│   └── test/
│       ├── bills/         # Official test bill images
│       └── csv/           # Level 1 and Level 2 input templates
├── source/
│   ├── app.py            # Streamlit interface
│   ├── batch.py          # Generates both result CSVs
│   ├── decoder.py        # Shared Gemini extraction and answering logic
│   ├── requirements.txt # Python dependencies
│   ├── .env.example      # Example Gemini settings
│   └── development.md    # Development record
├── .venv/                # Local Python environment, created during setup
└── output/               # Result CSVs, created by the batch runner
```

Your private Gemini settings go in `source/.env`.

## Setup

Run from the submission root. Install Python 3.12 first if `python3.12 --version` is unavailable. The macOS system `python3` may be older. After activation, `python3` should report version 3.12.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r source/requirements.txt
cp -n source/.env.example source/.env
```

Set your Gemini API key in `source/.env`. Set `GEMINI_MODEL` to a Gemini model available to your account that accepts image input and structured outputs. Then load the settings and start the app.

```sh
set -a
source source/.env
set +a
python3 -m streamlit run source/app.py
```

## Generate the challenge results

The supplied test images are in `Data/test/bills/` and the templates are in `Data/test/csv/`. With the environment loaded as above, run:

```sh
python3 source/batch.py --test Data/test --output output
```

The runner processes each bill once for extraction and once for its questions, preserving both templates' row and column order. It stages the results after all API calls succeed.

## AI usage

- Runtime model default: Gemini 3 Flash Preview through the Google Gemini generateContent REST API. `GEMINI_MODEL` overrides the default.
- Coding assistant: OpenAI Codex.
- Separate OCR or invoice extraction services: none.
- Runtime API prompts: `EXTRACT` and `ANSWER` in `source/decoder.py`.

## Design and limitations

The extraction uses constrained JSON. The answering pass sees the image to recover bill history and rates omitted from Level 1. Arithmetic and abstention are model-generated and can be inaccurate, particularly with blurry scans, small tables and tilted bills. Uploaded images are sent to Gemini. Use redacted copies. The app holds the current bill result in session state.

The challenge asks for a development trajectory. `source/development.md` records the user prompt and implementation decisions. The full user-visible session can be exported separately if required.
