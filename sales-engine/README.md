# AllSafe AI Sales Engine — Phase 1
A local, dependency-free Node.js 20+ prototype. No Claude, paid AI API, network calls, email sends, or changes to the public site. The renderer is template-based, not a live generative model. This is a foundation, not the completed automated sales service.

## Run
From the repository root:
- `node sales-engine/core.test.mjs`
- `node sales-engine/cli.mjs generate /private/prospects.json /private/new-demo-folder`
- `node sales-engine/cli.mjs draft /private/approved.json /private/new-draft-folder`

Use paths outside the Git repository and any public hosting directory for prospect files, manifests, approvals and draft JSON. Only individual reviewed HTML previews may be published to approved access-controlled hosting; never publish the manifest or contact details.

Input JSON: object with prospects array and optional suppressedEmails array. Each prospect requires name, country ("US"), industry, city, public business email, source (HTTPS), websiteStatus ("missing" or "outdated"), observation (verified reason), reviewed (true), and existingWebsite (HTTPS when outdated). optedOut true is rejected. Verify source terms and recipient eligibility manually. Use only public business contact channels. The system checks input flags, not the underlying evidence itself.

Draft input additionally needs sender, real valid postalAddress, and approvals array: each item contains email, approved:true, previewVerified:true, previewUrl (HTTPS). Manually verify the preview matches the prospect and opens correctly. Do not use a fabricated address. Drafts include the seven-day trial, commercial disclosure and reply-to-opt-out text. The CLI never sends messages or creates Gmail drafts. Keep a durable external suppression list and daily outreach log; the batch cap is ten, NOT a durable daily quota. Do not exceed ten outreach messages per day across all runs. Check legal compliance before sending.

## Current verification
16 core assertions passed in the authoring JavaScript runtime before commit, covering escaping, no forms, noindex, eligibility, duplicate and opt-out handling, approval and draft content. The committed Node test and CLI have not yet been executed in CI or on a local Node installation. No real prospect or external account was used.

## Next phases
Permitted-source discovery; evidence-backed website audit; industry-specific original designs and browser accessibility testing; controlled preview hosting with expiry; private CRM and durable daily limits/suppression; Gmail draft integration with review; pilot with five verified prospects. No production deployment before QA. No bulk scraping of restricted sources.
