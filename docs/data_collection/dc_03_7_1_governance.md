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
- Automated collection, retention, model training and redistribution rights
  remain unconfirmed. Public visibility and educational intent alone do not
  authorize these uses.

## Owner-provided robots.txt evidence

The project owner supplied the following excerpt attributed to
[www.chotot.com/robots.txt](https://www.chotot.com/robots.txt).
No independent retrieval or verification date is available.

```text
User-agent: *
Content-Signal: search=yes, ai-input=yes, ai-train=no
Disallow: /*page=
Disallow: /*limit=
Disallow: /*price=
Disallow: /*sort=
```

The supplied wildcard rules disallow URLs matching the four patterns,
including query-based pagination using `page=`. The project treats
`ai-train=no` as a negative training signal. Neither `search=yes` nor
`ai-input=yes` grants permission to collect a dataset or train a model.
This excerpt concerns the www host. It does not establish the rules for
xe.chotot.com or authorize other paths. The client continues to block
chotot.com and all its subdomains.

Before enabling access, document the applicable host's dated robots.txt
rules, terms, collection permission, permitted paths and limits, and
privacy and retention requirements. Confirm training rights separately.
Never bypass a denial, CAPTCHA, rate limit or access control. Until those
questions are resolved, use permitted offline snapshots and synthetic tests.
See the [HTTP design](dc_03_7_2_http_design.md) for the enforcement boundary.
