# Chetavni — 2.5-minute demo

**0:00–0:20 | Why it exists**  
“IMD cold-weather bulletins are detailed, but shelter staff need a quick, trustworthy handoff. Chetavni turns the warning into a caretaker brief and preserves the exact source sentence behind each action.”

**0:20–0:50 | Load a real bulletin**  
Run `run.ps1` and open the printed localhost page. The 20 Dec 2026 official IMD replay loads automatically. Show Uttar Pradesh, its cold day and fog warnings, and the region selector. Then point out that a new PDF can be uploaded.

**0:50–1:25 | Trace an action**  
Click a cold day action and show the exact quoted sentence in Grounded Source Trace. Switch to Hindi. Explain that source wording remains intact while the caretaker action also has a fixed Hindi rendering.

**1:25–1:50 | Shelter workflow**  
Check a couple of tasks, show Shift Readiness, demonstrate Listen, and copy the brief. Mention the footer disclaimer.

**1:50–2:15 | AWS data path**  
Show the architecture: Python 3.11 Lambda Function URL parses with pypdf and deterministic rules, S3 stores the PDF, and DynamoDB stores bulletin and card records. For local demo, LocalStack runs the same storage calls; if it is unavailable, the app marks storage `offline_fallback` and keeps the parsed bulletin available.

**2:15–2:30 | Close**  
“Chetavni makes a weather warning easier to act on without hiding where the guidance came from. It is an independent prototype, not affiliated with IMD.”
