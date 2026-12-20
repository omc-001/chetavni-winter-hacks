# Chetavni · चेतावनी

**Live Demo (Desktop & Mobile):** https://omc-001.github.io/chetavni-winter-hacks/frontend/  
**Live AWS Lambda Endpoint (p-south-1):** https://gaizxm7kh3gzh3x6is35fqqesa0bzoas.lambda-url.ap-south-1.on.aws/

Chetavni turns an official IMD cold-weather press release into concise, role-based actions for a Night-Shelter Caretaker. Each action retains a verbatim source quote so a reviewer can inspect its grounding. The UI is bilingual (English/Hindi); no LLM or invented temperature threshold is used.

## Architecture

```mermaid
flowchart LR
  PDF[Official IMD PDF] --> UI[Vanilla HTML / Stitch-inspired UI]
  UI -->|GET replay / POST PDF| FN[Python 3.11 Lambda Function URL]
  FN --> P[pypdf + deterministic parser]
  P --> UI
  FN --> S3[(Private S3 bulletin bucket)]
  FN --> DB[(DynamoDB ChetavniBulletins)]
```

## Local demo

1. Install Python 3.11+ and Docker Desktop. Start Docker Desktop if you want LocalStack storage proof.
2. From this project folder, run `.\run.ps1` in PowerShell. It attempts `docker compose up -d`, starts the API on port 8000 and the static UI on port 8080, then prints the browser URL.
3. Open <http://localhost:8080/frontend/>. The replay loads automatically; **Upload IMD PDF** accepts a custom PDF.
4. Click an action to reveal its source quote. If Docker/LocalStack is unavailable, parsed results still return and storage shows `offline_fallback`.

Manual setup:

```powershell
pip install -r requirements.txt
docker compose up -d
$env:LOCALSTACK_ENDPOINT = 'http://localhost:4566'
python backend/app.py
```

In another terminal, from the project root: `python -m http.server 8080`; open <http://localhost:8080/frontend/>.

Tests: `python -m unittest backend/test_parser.py`.

## Deploy to AWS

The SAM template provisions the Lambda Function URL, private S3 bucket, and `ChetavniBulletins` DynamoDB table. In AWS, the Lambda uses its execution role and standard regional AWS endpoints; it does not point to LocalStack. The S3 bucket name and DynamoDB table name are injected from the created resources. The Lambda IAM role can write S3 objects and DynamoDB items.

Install AWS CLI v2 and AWS SAM CLI, configure an AWS profile with permission to deploy CloudFormation, Lambda, IAM roles/policies, S3, and DynamoDB, then run from the project root:

```powershell
sam build
sam deploy --guided
```

Copy the `ParserFunctionUrl` stack output. Open the frontend with the API URL query parameter (replace the placeholder with the output):

```text
https://YOUR-FRONTEND-HOST/frontend/?api=https://YOUR-FUNCTION-URL.lambda-url.YOUR-REGION.on.aws
```

For local HTML, use `http://localhost:8080/frontend/?api=<ParserFunctionUrl>`. Function URL CORS allows GET/POST from browser origins. The URL is unauthenticated for hackathon demonstration; do not put private data through a public demo endpoint.

The official replay PDF is included at `sample/imd_20_12_2026.pdf`; the original downloaded press release is also kept at the project root. Scanned PDFs without a text layer are outside this MVP.

## Data behavior

The parser extracts supported cold day and fog warnings and only keeps action items with source text present in the extracted PDF. It groups the response by region and stores the PDF in S3 plus bulletin/cards records in DynamoDB when storage is available. The footer states: “Independent prototype, not affiliated with IMD.”

