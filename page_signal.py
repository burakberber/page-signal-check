"""One-page public HTML review. Python 3.9+, standard library only."""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit, urldefrag
from urllib.request import Request, urlopen

LIMIT = 5_000_000


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.directives = []
        self.canonicals = []
        self.links = []
        self.parts = []
        self.base = None
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if tag in ('template', 'noscript', 'script', 'style'):
            self.skip += 1
        if self.skip:
            return
        if tag == 'base' and self.base is None:
            self.base = a.get('href')
        if tag == 'meta' and a.get('name', '').lower().strip() in ('robots', 'googlebot'):
            self.directives.append(a.get('content', ''))
        if tag == 'link' and 'canonical' in a.get('rel', '').lower().split():
            self.canonicals.append(a.get('href', '').strip())
        if tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        if tag in ('title', 'h1', 'a'):
            self.tags.append(tag)

    def handle_endtag(self, tag):
        if tag in ('template', 'noscript', 'script', 'style'):
            self.skip = max(0, self.skip - 1)
        if not self.skip and tag in self.tags:
            self.tags.remove(tag)

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append((tuple(self.tags), data.strip()))

    def content(self, tag=None):
        return ' '.join(s for tags, s in self.parts if not tag or tag in tags)


def noindex(value):
    return bool(re.search(r'(?:^|[,\s])(noindex|none)(?=$|[,\s])', value, re.I))


def header_blocks(value):
    applies = True
    for item in value.lower().split(','):
        match = re.match(r'\s*([\w*-]+)\s*:', item)
        if match and match[1] not in ('max-snippet', 'max-video-preview',
                                       'max-image-preview', 'unavailable_after'):
            applies = match[1] in ('googlebot', '*')
            item = item[match.end():]
        if applies and noindex(item):
            return True
    return False


def canonical_key(url):
    parts = urlsplit(url)
    return parts._replace(netloc=parts.netloc.lower(), path=parts.path or '/', fragment='').geturl()


def inspect(html, url, headers=()):
    page = Page()
    page.feed(html)
    page.close()
    blocks, review = [], []
    if any(noindex(x) for x in page.directives):
        blocks.append('meta_noindex')
    if any(header_blocks(x) for x in headers):
        blocks.append('header_noindex')
    base = urljoin(url, page.base or '')
    targets = sorted({urldefrag(urljoin(base, x)).url for x in page.canonicals if x})
    if len(set(map(canonical_key, targets))) > 1:
        review.append('conflicting_canonicals')
    elif targets and canonical_key(targets[0]) != canonical_key(url):
        review.append('other_canonical')
    if '' in page.canonicals:
        review.append('empty_canonical')
    for tag in ('title', 'h1'):
        if not page.content(tag):
            review.append('missing_' + tag)
    if len(page.content()) < 120:
        review.append('limited_html_text')
    if re.search(r'captcha|just a moment|access denied|attention required', page.content('title'), re.I):
        return dict(result='unknown', reason='possible_challenge')
    links = (' '.join(page.links) + ' ' + page.content('a')).lower().replace('i̇', 'i')
    hints = {
        'contact': r'contact|ilet[iı][şs]im|tel:|mailto:',
        'team': r'doctor|physician|our.team|doktor|hekim|kadromuz|ekibimiz',
        'about': r'about|hakk[iı]m[iı]zda|kurumsal|who.we.are',
        'privacy': r'privacy|gizlilik|kvkk|ayd[iı]nlatma',
    }
    return dict(result='noindex' if blocks else 'review' if review else 'clear',
                blocks=blocks, review=review, title=page.content('title')[:180],
                canonical=targets, robots=page.directives, x_robots=list(headers),
                link_hints={k: bool(re.search(v, links)) for k, v in hints.items()})


def audit(url):
    entry = dict(url=url, utc=datetime.now(timezone.utc).isoformat(), result='unknown')
    try:
        parts = urlsplit(url)
        if parts.scheme not in ('http', 'https') or not parts.hostname or parts.username is not None:
            raise ValueError('Expected a public HTTP(S) URL without credentials')
        req = Request(url, headers={'User-Agent': 'PageSignalCheck/1.0', 'Accept': 'text/html'})
        with urlopen(req, timeout=15) as r:
            entry.update(status=r.status, final=r.url)
            if r.status != 200 or r.headers.get_content_type() != 'text/html':
                return dict(entry, reason='expected HTTP 200 HTML')
            raw = r.read(LIMIT + 1)
            if len(raw) > LIMIT:
                return dict(entry, reason='HTML exceeds 5 MB')
            html = raw.decode(r.headers.get_content_charset() or 'utf-8', 'replace')
            entry.update(inspect(html, r.url, r.headers.get_all('X-Robots-Tag', [])))
    except HTTPError as e:
        entry.update(status=e.code, reason=str(e))
    except (OSError, ValueError, LookupError) as e:
        entry.update(reason=str(e))
    return entry


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('urls', nargs='+')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    rows = [audit(url) for url in args.urls]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for row in rows:
            print(row['result'].upper(), row['url'], row.get('status', '-'))
            for k in ('reason', 'final', 'title', 'blocks', 'review', 'canonical', 'link_hints'):
                if row.get(k) or (k == 'canonical' and k in row):
                    print(' ', k, row[k])
    sys.exit(2 if any(x['result'] == 'unknown' for x in rows) else
             int(any(x['result'] != 'clear' for x in rows)))
