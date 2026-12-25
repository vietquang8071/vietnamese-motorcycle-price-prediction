# DC-03.7.2 — HTTP Acquisition Design v1.0

The transport accepts one explicitly authorized URL and returns decoded HTML
or a failure. It owns connection reuse, pacing, timeouts, redirect checks,
response validation and cleanup. It does not discover pages, persist data,
interpret listing JSON or invoke the [offline collector](dc_03_5_offline_collection.md).

## Request policy

| Setting | Default and behavior |
|---|---|
| Method and execution | Sequential synchronous GET through one requests session per client |
| Connect / read timeouts | 5 / 15 seconds per attempt. These do not bound total elapsed time. |
| Minimum interval | 5 seconds between request starts on one client, including redirects and retries |
| Retry budget | Two additional attempts shared across one call's redirect chain |
| Backoff | After each retryable failure wait the interval multiplied by 1 then 2, normally 5 then 10 seconds. Apply the longer of backoff and remaining spacing. |
| Text encoding | Strict UTF-8 by default |
| Access | Check permission before every send. No implicit redirect permission. |

The [implementation](dc_03_7_3_http_client.md) uses an empty default allowlist,
exact HTTPS destinations and an explicit Chotot block while the
[permission review](dc_03_7_1_governance.md) is unresolved.

## Response decisions

| Result | Action |
|---|---|
| 200 | Require text/html, successful decoding and an HTML root element. Return the original decoded text. |
| 301, 302, 303, 307, 308 | Resolve Location against the current URL. Reject missing, malformed, looping or unapproved destinations. |
| 400, 401, 403, 404 | Fail immediately. |
| 429 | Stop immediately and retain the Retry-After header if supplied. |
| 500, 502, 503, 504 or connection/read timeout | Retry within the shared budget, then fail. |
| Other responses, TLS failures or other connection errors | Fail without retry. |

Errors must exclude response bodies and credentials from messages. The
transport performs no automatic challenge handling. A syntactically valid
HTML page may still contain an error or challenge. Successful transport
alone cannot establish a valid listing page or permission to use its contents.
