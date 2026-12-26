# 🔐 PrivacyGuard AI

**Privacy-first bot detection. Explainable decisions. Adaptive protection.**

PrivacyGuard AI is an intelligent bot detection and response system for e-commerce websites. It identifies suspicious automated activity using behavioral signals while minimizing the collection of personal data.

## 🌐 Live Demo

- [🚀 Open PrivacyGuard AI](https://privacyguard-ai.onrender.com/)
- [⚖️ Judge Demo](https://privacyguard-ai.onrender.com/#judge)
- [💻 GitHub Repository](https://github.com/hasinikyasaram/PrivacyGuard-AI)

## ⚖️ How Judges Can Test

1. Open the [Live Website](https://privacyguard-ai.onrender.com/).
2. Select **Try as Judge** for the read-only demonstration.
3. Choose **Suspicious Scraper** to explore detection and rate limiting.
4. Open **Investigations** to inspect behavioral evidence and anomaly scores.
5. Visit **Agent Activity** to understand the agent's decisions.
6. Explore **Recovery Test** to see how restrictions expire and recovery is reassessed.
7. Open **Privacy Center** to verify data protection controls.
8. Visit **Evaluation** to review measured model results.

**Judges do not need an operator token to explore the Judge Demo.**

Operator access is reserved for authorized users who need to control the live system.

## 🎯 Problem Statement

Automated bots can scrape product catalogs, overload APIs, and disrupt online stores. Traditional protection can collect excessive personal information or mistakenly restrict legitimate shoppers.

PrivacyGuard AI addresses this through privacy-conscious behavioral analysis and explainable, temporary enforcement.

## 💡 Our Solution

The system analyzes request patterns such as:

- Request frequency
- Time between requests
- Repeated route access
- Burst activity
- Error rates

An Isolation Forest model identifies unusual behavior. A policy engine checks supporting evidence before allowing, monitoring, or temporarily rate-limiting requests.

## ✨ Key Features

| Feature | Description |
|---|---|
| AI Bot Detection | Detects unusual behavioral patterns using Isolation Forest |
| Privacy Protection | Filters unnecessary personal data before analysis |
| Explainable AI | Shows the evidence behind detection decisions |
| Adaptive Response | Temporarily rate-limits suspicious requests |
| Recovery Monitoring | Reassesses behavior after restrictions expire |
| Traffic Simulator | Demonstrates five controlled traffic scenarios |
| Security Dashboard | Interactive monitoring and investigation |
| Report Export | Exports findings for review |
| Judge Demo | Read-only exploration without operator credentials |

## 🔄 How It Works

```mermaid
flowchart LR
    A[Incoming Requests] --> B[Privacy Filter]
    B --> C[Behavioral Analysis]
    C --> D[Isolation Forest]
    D --> E[Decision Agent]
    E --> F[Allow / Monitor / Rate Limit]
    E --> G[Dashboard and Reports]
    F --> H[Recovery Reassessment]
    H --> C
```

### AI Agent Workflow

**Observe → Analyze → Investigate → Decide → Act → Verify → Recover**

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI | Tailwind CSS, Lucide, Recharts |
| Backend | Python, FastAPI, Uvicorn |
| Machine Learning | Scikit-learn, Isolation Forest, NumPy |
| Database | SQLite, optional Supabase |
| Testing | Pytest |
| Deployment | Docker, Render |
| Version Control | Git, GitHub |

All core detection functionality runs without paid AI APIs.

## 📊 Model Evaluation

Measured on 300 held-out synthetic sessions.

| Metric | Result |
|---|---:|
| Accuracy | 95.3% |
| Precision | 87.7% |
| Recall | 100% |
| F1 Score | 93.5% |
| False Positive Rate | 7.0% |

These results come from simulated traffic. Real-world deployments require additional validation.

## 🛡️ Privacy and Security

- Minimal, allowlisted telemetry
- No raw IP addresses or passwords stored in detection telemetry
- Short-lived pseudonymous session identifiers
- Automatic retention cleanup
- Protected operator endpoints
- Secure session cookies and CSRF protection
- Temporary restrictions with HTTP 429 and Retry-After
- No permanent automated bans

## 👥 Who Can Use It?

- E-commerce store owners
- API developers
- Security monitoring teams
- Small businesses protecting web applications
- Researchers studying privacy-conscious bot detection

## 📁 Project Structure

```text
PrivacyGuard-AI/
├── backend/
├── frontend/
├── ml/
├── simulator/
├── migrations/
├── scripts/
├── tests/
├── Dockerfile
├── render.yaml
├── requirements.txt
└── README.md
```

## 💻 Run Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm --prefix frontend install
python scripts/dev.py
```

Open [localhost:5173](http://localhost:5173).

## 🧪 Run Tests

```bash
python -m pytest -v
```

Build the frontend:

```bash
npm --prefix frontend run build
```

Reproduce evaluation:

```bash
python -m ml.evaluate
```

## 🚀 Deployment

The project includes a Dockerfile and Render Blueprint.

- [Render Dashboard](https://dashboard.render.com/)
- [Live Application](https://privacyguard-ai.onrender.com/)
- [Deployment Documentation](https://render.com/docs/your-first-deploy)

## ⚠️ Current Limitations

- Evaluation uses synthetic traffic.
- The current deployment uses single-instance enforcement.
- Production-scale deployments require shared state and further testing.

## 🔗 Project Links

- [Live Application](https://privacyguard-ai.onrender.com/)
- [Judge Demo](https://privacyguard-ai.onrender.com/#judge)
- [Source Code](https://github.com/hasinikyasaram/PrivacyGuard-AI)

---

**PrivacyGuard AI — Intelligent protection with privacy at its core.**
