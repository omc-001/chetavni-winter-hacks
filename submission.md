# Winter Hacks submission kit — Chetavni

## Project title

Chetavni · चेतावनी

## One-line pitch

Source-grounded cold-weather action briefs for India’s night-shelter caretakers, built from official IMD bulletins.

## Copy-ready write-up

Chetavni helps night-shelter caretakers act on dense, technical winter weather bulletins. It parses an official IMD press-release PDF into region-specific Cold Day and Dense Fog warnings, then presents concise English/Hindi actions with a clickable trace to the exact source sentence. It uses deterministic parsing and prewritten translations, so it does not invent weather thresholds or medical advice.

The demo uses the official IMD press release dated 20 Dec 2026. A caretaker can select a region, switch languages, listen to an action, check off shift tasks, and copy a brief. The parser uses pypdf and verifies that quoted actions occur in extracted PDF text.

The deployment configuration targets Python 3.11 Lambda Function URLs, private S3 bulletin storage, and DynamoDB bulletin/card records. Local development uses the same storage interface with LocalStack; when storage is unavailable, the parser still returns its result and clearly labels the fallback. Chetavni is an independent prototype and is not affiliated with IMD.

**Important before submitting:** the SAM deployment has been prepared but not deployed to AWS yet. LocalStack was offline during the last check. Describe the current demo as a local prototype unless you deploy it and confirm real S3/DynamoDB writes first.

## Demo video plan (under 3 minutes)

1. Show replay load for 20 Dec 2026 and select Uttar Pradesh.
2. Show the Cold Day and Dense Fog action lists.
3. Click a cold action; show the exact quoted sentence in Grounded Source Trace.
4. Switch to Hindi, check a shift item, show readiness and Copy Brief.
5. Explain Lambda, S3, and DynamoDB from `template.yaml`. Say clearly whether the recording used LocalStack or deployed AWS.

Record a screen capture with narration and keep the final video under 3 minutes. The written script is in `demo-script.md`.

## Submission checklist

- [ ] Public source repository URL (create/push the project to GitHub or another accepted host).
- [ ] Project write-up (copy the section above and fill any required platform fields).
- [ ] Demo video URL, under 3 minutes.
- [ ] Optional deployed demo URL, if you deploy it.
- [ ] Confirm account/student eligibility statements truthfully on the event form.
- [ ] Check any requested team member details and submit before the form deadline.

Do not claim the AWS storage pipeline is live unless you have verified S3 and DynamoDB writes in the deployed environment.
