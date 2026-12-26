# PrivacyGuard AI — 3-Minute Hackathon Demo Guide

> **Tagline:** Privacy-first detection. Explainable decisions. Adaptive protection.

## Before You Start (30 seconds)
1. Start both services with one command:
   ```bash
   python scripts/dev.py
   ```
2. Open **http://localhost:5173** in your browser.
   - Note: The **Demo Store** is publicly accessible right away, while security telemetry and operator controls require authentication.
3. Copy the `DEV OPERATOR TOKEN` printed in the backend terminal (or stored in `.operator_token`).
4. Click **Operator Sign In** and paste the token.
   *(Tip: Sign in before the timer starts so Security Overview, Live Traffic, Investigations, and simulator buttons are unlocked immediately during the pitch.)*

---

## Script Timeline

### 0:00 – 0:20 · Explain the Problem
> "Small e-commerce stores lose inventory visibility, server capacity, and site reliability to aggressive automated scrapers. Most bot defenses rely on invasive tracking, browser fingerprinting, or permanent IP bans that lock out real shoppers and legitimate partner integrations. **PrivacyGuard AI** solves this with minimal, privacy-first behavioral signals, explainable decisions, and temporary, adaptive rate limiting."

### 0:20 – 0:40 · Security Overview
- Stay on **Security Overview**.
- Point out the four live KPI cards (**Observed Sessions**, **Suspicious Sessions**, **Active Restrictions**, **Authorized Integrations**), the live **Traffic Activity** chart distinguishing allowed vs. HTTP 429 requests, and the **Backend connected** status.
- Briefly note: *"Every metric comes directly from our live FastAPI gateway — zero hardcoded demo data."*

### 0:40 – 1:00 · Normal & Fast Shopper Scenarios
- Click **Normal Shopper** in the Interactive Traffic Simulator panel.
- Point out requests arriving with natural pauses → **Allowed** (`low risk`).
- Click **Fast Shopper**.
- Explain: *"Even a quick shopper browsing varied products isn't blindly banned — our model evaluates timing variance, route repetition, and error rate together."*

### 1:00 – 1:20 · Authorized Automation
- Click **Authorized Bot**.
- Explain: *"This integration queries `/store/inventory` using a real server-verified credential. We never trust client-supplied flags like `X-Authorized-Bot: true`. Within its configured quota, it stays allowed — and if it exceeds quota, it still gets HTTP 429."*
- Optional bonus: visit **Demo Store** and click **Test Spoofed Bot Header** to show HTTP 401 live.

### 1:20 – 1:50 · Suspicious Scraper
- Click **Suspicious Scraper**.
- Watch the progress bar flip from allowed requests to **HTTP 429 (`Retry-After`)** in real time.
- Watch the red **Limited (429)** spike appear on the **Traffic Activity** chart.

### 1:50 – 2:10 · Investigations & Actual Enforcement
- Click **Inspect `pgs_...`** in the simulator banner (or open **Investigations**).
- Walk through the signature panel:
  - **Anomaly Score** — explicitly labeled as a relative isolation indicator, *not* bot probability.
  - **Corroborating Signals** — rate, interval, burst count, route repetition.
  - **Active Restriction Banner** — exact remaining duration and count of excess HTTP 429 rejections.
  - **Decision History** — structured reasons for every stage.
  - Point out the working **Revoke Restriction** button for human operators.

### 2:10 – 2:25 · Expiry & Reassessment
- Run **Recovery Test** (or show the **Agent Activity** timeline).
- Highlight the key policy nuance:
  > *"When a temporary limit expires, PrivacyGuard AI does NOT blindly claim recovery. It moves the session to `expired_reassessing` and only confirms recovery after three subsequent acceptable requests."*

### 2:25 – 2:40 · Privacy Controls & Cleanup
- Open **Privacy Center**.
- Show the **Collected Allowlist** (6 minimal fields) vs. **Explicitly Excluded** (IP, email, password, request body, headers, tokens, full URLs).
- Point out the live **Allowlist Filter Self-Check: Verified Pass** and retention policy (15 min inactivity TTL / 60 min max lifetime).
- Click **Run Cleanup** to demonstrate operator-triggered retention expiry.

### 2:40 – 2:55 · Honest Evaluation Results
- Open **Evaluation**.
- Walk through the side-by-side comparison across 300 disjoint synthetic test sessions:
  - Rate threshold baseline vs. Behavioral rules vs. **Isolation Forest + Policy**.
- State honestly: *"We also include a clear disclaimer that synthetic benchmarks don't establish real-world accuracy — real stores must calibrate against site-specific traffic."*

### 2:55 – 3:00 · Summarize the Value
> "PrivacyGuard AI proves small online stores can get smart, explainable, adaptive bot protection without invading customer privacy or paying for expensive cloud AI APIs."
