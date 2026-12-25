# DC-03.7.1 — Governance & Source Permission Review

**Decision — keep Chotot HTTP acquisition disabled.** This review records
the available offline evidence. Authorization remains unresolved.

The intended use is personal, non-commercial education. Store any permitted
dataset privately. Do not redistribute the dataset, raw HTML or seller
information. These project restrictions establish no third-party permission.

## Evidence and gaps

- The [problem definition](../problem_definition.md) identifies Chotot as a
  candidate. The [DC-02 review](dc_02_single_page_extraction.md) recorded
  no permission evidence for collection or reuse.
- The five saved listing pages each contain a robots meta tag with
  `index, follow`. That page metadata says nothing about applicable
  robots.txt path restrictions for a particular crawler.
- No saved robots.txt or record of its specific directives was found in the
  repository. The applicable user agents, restricted paths and rule dates
  remain unverified. No live check was performed. Do not infer that any
  listing path or query is allowed.
- Automated collection, retention, model training and redistribution rights
  remain unconfirmed. Public visibility and educational intent alone do not
  authorize these uses.

Before enabling access, document the applicable host's dated robots.txt
rules, terms, collection permission, permitted paths and limits, and
privacy and retention requirements. Confirm training rights separately.
Never bypass a denial, CAPTCHA, rate limit or access control. Until those
questions are resolved, use permitted offline snapshots and synthetic tests.
See the [HTTP design](dc_03_7_2_http_design.md) for the enforcement boundary.
