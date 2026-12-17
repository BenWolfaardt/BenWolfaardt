"""A canned website: the sitemap and llms.txt the adapter reads."""

from __future__ import annotations

from collections.abc import Callable

import httpx


SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://benwolfaardt.com/</loc><lastmod>2026-12-16</lastmod></url>
  <url><loc>https://benwolfaardt.com/about</loc><lastmod>2026-12-14</lastmod></url>
  <url><loc>https://benwolfaardt.com/project/interactive-zkp</loc><lastmod>2026-07-16</lastmod></url>
  <url><loc>https://benwolfaardt.com/project/eeg-deep-learning</loc><lastmod>2026-12-10</lastmod></url>
  <url><loc>https://benwolfaardt.com/blog/avalanche-c-chain-fees</loc><lastmod>2026-11-13</lastmod></url>
  <url><loc>https://benwolfaardt.com/talk/how-north-korea-tried-to-hack-me</loc><lastmod>2026-12-15</lastmod></url>
  <url><loc>https://benwolfaardt.com/talk/web3-development-panel</loc><lastmod>2026-12-12</lastmod></url>
  <url><loc>https://benwolfaardt.com/speaking</loc><lastmod>2026-12-15</lastmod></url>
</urlset>
"""

LLMS = """# Ben Wolfaardt

## Pages

- [About](https://benwolfaardt.com/about): The story.

## Projects

- [Interactive Zero-Knowledge Proof](https://benwolfaardt.com/project/interactive-zkp): Chaum-Pedersen.
- [Deep Learning classification of EEG data](https://benwolfaardt.com/project/eeg-deep-learning): Thesis.

## Writing

- [What your wallet gets wrong about Avalanche fees](https://benwolfaardt.com/blog/avalanche-c-chain-fees): Fees.

## Speaking

- [How North Korea Tried to Hack Me](https://benwolfaardt.com/talk/how-north-korea-tried-to-hack-me): A talk.
"""


def site_handler(
    sitemap: str = SITEMAP, llms: str = LLMS, seen: list[str] | None = None
) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request.url.path)
        if request.url.path == "/sitemap.xml":
            return httpx.Response(200, text=sitemap)
        if request.url.path == "/llms.txt":
            return httpx.Response(200, text=llms)
        return httpx.Response(404)

    return handler
