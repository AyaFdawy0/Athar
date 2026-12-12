# DocuMind — AI Document Assistant (RAG)

A Flask web application that extends a basic OpenAI Chat Completion project with Retrieval-Augmented Generation (RAG). Users upload PDF, DOCX (Microsoft Word), TXT, or Markdown files, ask questions, and receive answers grounded in semantically retrieved document passages.

## Features

- Upload multiple PDF, TXT, and MD documents.
- Extract text from PDF, DOCX, TXT, and Markdown documents (PDF page numbers are preserved; Word paragraphs and tables are extracted).
- Split text into overlapping chunks.
- Generate embeddings using `text-embedding-3-small` by default.
- Retrieve the most relevant passages using cosine similarity.
- Send retrieved context and the user's question to the configured Chat Completion model.
- Display source filenames, PDF page numbers, similarity scores, token usage, and estimated API cost.
- Switch between document-grounded RAG mode and general chat mode.
- Remove documents from the knowledge base.
- Responsive dashboard UI.

## Requirements

- Python 3.10+
- An OpenAI API key with access to the selected chat and embedding models.
- Internet connection for API requests.

## Setup (Windows)

1. Extract the project ZIP.
2. Open the project folder in VS Code.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   ```

4. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

5. Create your local environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

6. Open `.env` and replace `your_api_key_here` with your own API key. Confirm that `OPENAI_MODEL` is a model ID available to your account. Update the per-million-token prices to match the current pricing for the selected models.

7. Run the application:

   ```powershell
   python app.py
   ```

8. Open `http://127.0.0.1:5000` in your browser.

## Setup (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your API key, model ID, and correct prices.
python app.py
```

## How to use

1. Open the dashboard.
2. In **Document library**, upload one or more `.pdf`, `.docx`, `.txt`, or `.md` files.
3. Wait until indexing completes.
4. Keep **Document mode** enabled.
5. Ask a question that can be answered from the uploaded documents.
6. Read the answer and expand **Retrieved sources** to inspect the passages used.
7. Turn Document mode off to use the original general Chat Completion behavior.

## Project structure

```text
AI_Document_Assistant_RAG/
├── app.py
├── rag.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── TECHNICAL_DOCUMENTATION.md
├── TESTING.md
├── BRIDGE_CHECKLIST.md
├── documents/
│   ├── company_handbook.md
│   └── product_faq.txt
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── script.js
```

## Important implementation notes

- The vector index is in memory. Original uploaded files are saved in `documents/` and re-indexed when the Flask process starts. The embeddings themselves are regenerated at startup.
- The app is intended as a small lab demonstration, not a production multi-user service.
- Scanned/image-only PDFs may not contain extractable text. They require OCR before upload.
- Similarity scores are ranking signals, not proof that a passage answers the question.
- API costs are estimates. Correct prices must be entered in `.env`; model pricing can change.
- Do not upload confidential or sensitive documents to an external API unless you are authorized to do so.
- Never share or commit `.env`. Only `.env.example` belongs in the submission.
