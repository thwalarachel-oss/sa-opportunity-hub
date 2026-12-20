# sa-opportunity-hub
 SA Opportunity Hub

**Your Next Opportunity Starts Here.**  
*Real Opportunities. Practical Guidance. A Better Future.*

Live website: [https://www.saopportunity.co.za](https://www.saopportunity.co.za)  
WhatsApp Community: [Join SA Opportunity Hub on WhatsApp](YOUR_WHATSAPP_INVITE_LINK)

---

## Overview

SA Opportunity Hub is a mobile-first South African opportunities and career guidance platform covering:

- **Bursaries & Scholarships**
- **Jobs & Vacancies**
- **Learnerships & Internships**
- **Business Funding & Grants**
- **Government & Private Tenders**
- **Business Opportunities**
- **Practical Career & Business Guides** (NSFAS, CIPC, CV writing, motivation letters, and more)

## Architecture & Data Pipeline

- **Frontend:** Lightweight static HTML/CSS/JS deployed via **Vercel** directly from this GitHub repository.
- **Live Data Feed:** Pulls verified opportunities from Google Sheets via a Google Apps Script `/exec` endpoint with 15-minute `sessionStorage` caching.
- **Automated Backup Sync:** GitHub Actions (`.github/workflows/sync-opportunities.yml`) runs daily at **06:00 SAST (04:00 UTC)** and commits `data/opportunities.json` as a static fallback.
- **Lifecycle & Archiving:** Expired opportunities are marked **Closed** and moved to the **Archived (Closed)** filter rather than deleted.
- **Forms:** Newsletter (POPIA-compliant) and advertiser enquiry forms submit directly to Google Sheets.

## Trust & Verification

Every listing includes verification status labels, official source links, and scam-prevention notices. **SA Opportunity Hub never charges application fees.**

## Repository Structure

- `index.html` — Main single-page discovery platform
- `data/opportunities.json` — Daily synced fallback dataset
- `.github/workflows/sync-opportunities.yml` — Automated daily sync job
- `logo.png` — Official brand logo
- `*-guide.html`, `about.html`, `contact.html`, `privacy.html` — Evergreen guides and legal pages

---

© 2026 SA Opportunity Hub · [www.saopportunity.co.za](https://www.saopportunity.co.za)


