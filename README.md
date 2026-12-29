# Page Signal Check

Check the HTML a visitor receives after redirects. Spot an accidental staging directive, a canonical pointing to a different page, or a missing heading before a release.

## Technical SEO with Python

[Compare canonical and noindex examples](https://burakberber.github.io/canonical-check.html). For a repeatable data quality check, save the JSON output before and after a release. Compare the same URLs to identify changes in the HTML delivered by the server.

## Quick start

Use Python 3.9+ with the standard library. Run locally with trusted public URLs.

```sh
python3 page_signal.py https://example.org/
python3 page_signal.py --json https://example.org/ https://example.org/care > report.json
python3 -B -m unittest -v
```

## Read the results

| Result | Meaning | Next step |
| --- | --- | --- |
| NOINDEX | A robots or Googlebot meta tag or X-Robots-Tag header requests exclusion | Confirm the page should be public before changing the directive |
| REVIEW | The page needs a closer look | Check the reported fields against the rendered page |
| CLEAR | No issue triggered the checks below | Sample additional pages, including service and author pages |
| UNKNOWN | The response could not be assessed | Check the status, content type, size, or access challenge |

Exit codes are 0 for clear, 1 for review or noindex, and 2 if any URL is unknown.

### Example

A page at `https://example.org/care` with `<link rel="canonical" href="/">` produces `other_canonical`. If the service page has unique content, check whether the homepage was selected by mistake. A different canonical may be intentional for duplicate pages.

- **Canonical** checks empty, conflicting and alternate HTML targets. An empty list means no target was found. The root slash is optional. Path slashes are preserved.
- **Content** flags an empty or missing title or H1. Fewer than 120 characters of extracted text triggers a manual check for a JavaScript shell. This is a local heuristic.
- **Link hints** look for English and Turkish contact, team, about and privacy terms in link text and destinations. They do not affect the result. On clinical pages, follow the links and verify authorship, professional credentials, review dates and sources by hand.

## Scope

One request per supplied URL plus redirects, with a 15 second socket timeout and a 5 MB HTML limit. The tool reads the initial HTML and selected response headers. It does not execute JavaScript, fetch robots.txt, inspect search indexes, verify medical accuracy or predict rankings. A clear result applies only to the sampled response. Keep reports private if URLs contain sensitive data. Do not expose this local command as a public URL-fetching service.
