# 🔐 PrivacyGuard AI

**Privacy-first bot detection and automated website protection.**

## 🌐 Live Demo

[Launch PrivacyGuard AI](YOUR_DEPLOYED_WEBSITE_URL)

## 🎯 Problem Statement

Websites and online stores face automated scraping, excessive API requests, and suspicious bot activity. Existing protection methods can collect unnecessary personal data or disrupt legitimate visitors.

## 💡 Our Solution

PrivacyGuard AI uses machine learning to detect unusual traffic behavior, explain suspicious activity, and temporarily limit excessive requests while minimizing personal data collection.

## ✨ Key Features

- **AI Bot Detection** — Isolation Forest identifies unusual behavioral patterns.
- **Privacy-First Monitoring** — Filters out sensitive personal information.
- **Automated Protection** — Temporarily rate-limits excessive requests.
- **Explainable AI** — Shows evidence behind suspicious activity.
- **Live Security Dashboard** — Monitors traffic and security decisions.
- **Recovery System** — Reassesses sessions after restrictions expire.
- **Traffic Simulator** — Demonstrates normal shoppers, authorized bots, scrapers, and recovery.
- **Report Export** — Copies findings or downloads PDF and Word reports.

## 🛠️ Tech Stack

| Category | Technology |
| --- | --- |
| Frontend | React, TypeScript, Tailwind CSS, Vite |
| Backend | Python, FastAPI |
| Machine Learning | Scikit-learn, Isolation Forest, NumPy, Joblib |
| Database | SQLite, optional Supabase |
| Visualization | Recharts, Lucide React |
| Testing | Pytest |
| Deployment | Docker, Render |
| Version Control | GitHub |

## ⚙️ How It Works

1. A visitor sends a request to a protected endpoint.
2. The privacy filter removes unnecessary sensitive information.
3. Behavioral features are calculated from request activity.
4. Isolation Forest detects unusual patterns.
5. The security agent evaluates supporting evidence.
6. The system allows, monitors, or temporarily rate-limits requests.
7. The dashboard displays findings and recovery decisions.

### AI Agent Workflow

**Observe → Analyze → Investigate → Decide → Act → Verify → Recover**

## 🏗️ Architecture

```mermaid
flowchart LR
    A[Visitor / API Client] --> B[Privacy Gateway]
    B --> C[Behavioral Analysis]
    C --> D[Isolation Forest]
    D --> E[Security Agent]
    E --> F[Allow / Monitor / Rate Limit]
    E --> G[Sanitized Storage]
    G --> H[Security Dashboard]
    H --> I[Findings and Reports]
```

## 👥 Who Can Use It?

- **E-commerce owners** — Reduce excessive product scraping.
- **Security teams** — Investigate suspicious traffic.
- **API developers** — Monitor abnormal request behavior.
- **Website administrators** — Review automated protection decisions.

## 🚀 How to Test the Demo

1. Open the live application.
2. Sign in with an authorized operator token.
3. Select **Security Overview**.
4. Run **Normal Shopper**.
5. Run **Suspicious Scraper**.
6. Open **Investigations** to view the evidence.
7. Run **Recovery Test**.
8. Export the findings report.

Regular visitors can browse the Demo Store without signing in.

## 📊 Evaluation Results

Measured on 300 held-out synthetic sessions.

| Metric | Result |
| --- | --- |
| Accuracy | 95.3% |
| Precision | 87.7% |
| Recall | 100% |
| False-positive rate | 7.0% |
| F1 Score | 93.5% |

These results reflect synthetic testing. Real-world performance requires further validation.

## 🔒 Privacy and Security

- No raw IP addresses stored in behavioral telemetry.
- No passwords or authorization tokens stored in telemetry.
- No device fingerprinting.
- Short-lived pseudonymous session IDs.
- Secure operator authentication.
- Automatic data retention cleanup.

## 🌟 What Makes PrivacyGuard AI Different?

- Combines machine learning with explainable security rules.
- Minimizes personal data collection.
- Uses temporary restrictions with recovery reassessment.
- Supports authorized integrations.
- Runs without paid AI APIs.

## 💻 Run Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm --prefix frontend ci
python -m ml.train
python -m ml.evaluate
python scripts/dev.py
```

Open `http://localhost:5173`.

## 🧪 Testing

```bash
python -m pytest -v
npm --prefix frontend run build
```

## ☁️ Deployment

The project includes a `Dockerfile` and `render.yaml` for deployment on [Render](https://dashboard.render.com/).

Connect the GitHub repository through Render Blueprints and deploy the service.

## ⚠️ Current Limitations

- The prototype protects its integrated Demo Store.
- Other websites require backend gateway integration.
- Evaluation currently uses synthetic traffic.
- Multi-company accounts and distributed enforcement are future improvements.

## 🏆 Hackathon Project

PrivacyGuard AI demonstrates how machine learning, privacy engineering, and automated security decisions can protect web applications while keeping decisions understandable.

---

**PrivacyGuard AI — Privacy-first detection. Explainable decisions. Adaptive protection.**
