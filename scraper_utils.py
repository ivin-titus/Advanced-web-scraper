"""Shared scraping utilities.

This module consolidates all HTTP fetching, BeautifulSoup parsing, and common
result formatting used by both the CLI (main.py) and the FastAPI service
(api.py).

Public functions are thin wrappers around the internal :func:`_scrape_generic`.
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, Optional

import os

import requests
from bs4 import BeautifulSoup

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/117.0.0.0 Safari/537.36"
    )
}


class ScraperError(Exception):
    """Raised when fetching/parsing fails.

    Attributes:
        original: The underlying exception, if any.
    """

    def __init__(self, message: str, *, original: Optional[BaseException] = None) -> None:
        super().__init__(message)
        self.original = original


def _scrape_generic(
    url: str,
    *,
    headers: Optional[dict[str, str]] = None,
    timeout: int = 60,
    parser: str = "html.parser",
    expect_json: bool = False,
    extractor: Optional[Callable[[Any], Any]] = None,
) -> Any:
    """Fetch a URL and return extracted data.

    This is the single place where network I/O, timeouts, HTML parsing, and
    baseline error handling are implemented.

    Args:
        url: Target URL.
        headers: Optional headers merged with :data:`DEFAULT_HEADERS`.
        timeout: Requests timeout in seconds.
        parser: BeautifulSoup parser name.
        expect_json: When True, parse response as JSON instead of HTML.
        extractor: Optional callable that converts the parsed document into the
            desired return structure.

    Returns:
        The extracted result (if extractor is provided), otherwise a
        BeautifulSoup instance (HTML) or decoded JSON payload.

    Raises:
        ScraperError: If the request fails, status is non-2xx, or parsing fails.
    """

    merged_headers = dict(DEFAULT_HEADERS)
    if headers:
        merged_headers.update(headers)

    try:
        response = requests.get(url, headers=merged_headers, timeout=timeout)
        response.raise_for_status()

        parsed: Any
        if expect_json:
            parsed = response.json()
        else:
            parsed = BeautifulSoup(response.text, parser)

        return extractor(parsed) if extractor else parsed
    except Exception as exc:  # noqa: BLE001 - centralised exception wrapping
        raise ScraperError("Error in scraping the data", original=exc) from exc


def _append_lines(file_path: str, lines: Iterable[str]) -> None:
    """Append lines to a file, creating parent directories if needed."""

    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "a", encoding="utf-8") as f:
        for line in lines:
            f.write(f"{line}\n")


def _format_indexed_items(items: Iterable[str]) -> list[dict[str, Any]]:
    """Format a sequence of strings as a 1-indexed API response list."""

    return [{"id": i + 1, "data": item} for i, item in enumerate(items)]


def _split_text_items(text: str, *, split_items: bool) -> list[str]:
    """Split text into items using the legacy separator convention."""

    return text.split(" | ") if split_items else [text]


def scrape_by_element(url: str, element: str, *, timeout: int = 40) -> list[dict[str, Any]] | str:
    """Scrape a page by HTML element/tag name.

    This is the API-friendly replacement for the old ``srape`` function.

    Args:
        url: Target URL.
        element: Tag name (e.g. "div", "span", "table").
        timeout: Request timeout in seconds.

    Returns:
        - For ``table``: a list of objects shaped like
          ``{"id": int, "data": {"header": [...], "data": [[...], ...]}}``.
        - For other elements: a list of ``{"id": int, "data": str}``.
        - On error: a stringified exception (backwards-compatible with the
          previous API behaviour).
    """

    def _extract(soup: BeautifulSoup) -> list[dict[str, Any]]:
        if element == "table":
            results: list[dict[str, Any]] = []
            tables = soup.find_all("table")
            for i, table in enumerate(tables, start=1):
                rows = table.find_all("tr")
                if not rows:
                    results.append({"id": i, "data": {"header": [], "data": []}})
                    continue

                header = [th.text.strip() for th in rows[0].find_all("th")]
                data = [
                    [td.text.strip() for td in row.find_all("td")]
                    for row in rows[1:]
                ]
                results.append({"id": i, "data": {"header": header, "data": data}})
            return results

        elements = soup.find_all(element)
        if not elements:
            return [{"id": "", "data": "No such element found"}]

        return _format_indexed_items(el.get_text(strip=True) for el in elements)

    try:
        return _scrape_generic(url, timeout=timeout, extractor=_extract)
    except ScraperError as exc:
        return str(exc.original or exc)


def scrape_by_class(
    url: str,
    _class: str,
    *,
    timeout: int = 600,
    split_items: bool = True,
) -> list[dict[str, Any]] | str:
    """Scrape a page by CSS class.

    Args:
        url: Target URL.
        _class: Class name to search for.
        timeout: Request timeout in seconds.
        split_items: When True, split each matched element's text on ``" | "``.

    Returns:
        A list of ``{"id": int, "data": str}`` on success, or an error string.
    """

    def _extract(soup: BeautifulSoup) -> list[dict[str, Any]]:
        elements = soup.find_all(class_=_class)
        results: list[str] = []

        for el in elements:
            text = el.get_text(separator=" | ", strip=True)
            results.extend(_split_text_items(text, split_items=split_items))

        return _format_indexed_items(results)

    try:
        return _scrape_generic(url, timeout=timeout, extractor=_extract)
    except ScraperError:
        return "Error in scraping the data"


def scrape_by_id(
    url: str,
    _id: str,
    *,
    timeout: int = 600,
    split_items: bool = True,
) -> list[dict[str, Any]] | str:
    """Scrape a page by element ID.

    Args:
        url: Target URL.
        _id: ID attribute value.
        timeout: Request timeout in seconds.
        split_items: When True, split extracted text on ``" | "``.

    Returns:
        A list of ``{"id": int, "data": str}`` on success. If the ID is not
        found, returns the same message string as the legacy implementation.
    """

    def _extract(soup: BeautifulSoup) -> list[dict[str, Any]] | str:
        element = soup.find(id=_id)
        if not element:
            return "No elements found with the specified class."

        text = element.get_text(separator=" | ", strip=True)
        items = _split_text_items(text, split_items=split_items)
        return _format_indexed_items(items)

    try:
        return _scrape_generic(url, timeout=timeout, extractor=_extract)
    except ScraperError:
        return "Error in scraping the data"


def scrape_links(
    url: str,
    *,
    timeout: int = 600,
    output_file: Optional[str] = None,
) -> list[str] | str:
    """Extract all <a href="..."> links from a page.

    Args:
        url: Target URL.
        timeout: Request timeout in seconds.
        output_file: Optional file path to append extracted links to.

    Returns:
        A list of link strings on success, or an error string.
    """

    def _extract(soup: BeautifulSoup) -> list[str]:
        links = [str(a.get("href")) for a in soup.find_all("a")]
        if output_file:
            _append_lines(output_file, links)
        return links

    try:
        return _scrape_generic(url, timeout=timeout, extractor=_extract)
    except ScraperError:
        return "Error in scraping the data"


def scrape_archive_docs(
    url: str,
    *,
    timeout: int = 60,
    output_file: Optional[str] = None,
    write_placeholder_if_empty: bool = True,
) -> list[str] | str | BaseException:
    """Fetch archived PDF document URLs for a domain using the Wayback CDX API.

    This is the unified replacement for the old ``dork`` function.

    Args:
        url: Target URL (scheme is ignored).
        timeout: Request timeout in seconds.
        output_file: Optional file to append discovered document links to.
        write_placeholder_if_empty: When True and no documents are found, write
            ``"no documents found"`` to output_file (matches the legacy API
            behaviour).

    Returns:
        A list of document URLs on success.
        If no documents are found, returns an empty list.
        On error, returns the underlying exception object (backwards compatible
        with the legacy API implementation).
    """

    if url.startswith("https://"):
        url2 = url.replace("https://", "", 1)
    elif url.startswith("http://"):
        url2 = url.replace("http://", "", 1)
    else:
        url2 = url

    cdx_url = (
        "https://web.archive.org/cdx/search/cdx?"
        f"url={url2}&collapse=urlkey&matchType=prefix&"
        "filter=mimetype:application/pdf&collapse=digest&output=json"
    )

    def _extract(payload: Any) -> list[str]:
        if not payload:
            if output_file and write_placeholder_if_empty:
                _append_lines(output_file, ["no documents found"])
            return []

        links: list[str] = []
        for row in payload:
            try:
                timestamp = f"{row[1]}if_"
                original = row[2]
                links.append(f"https://web.archive.org/web/{timestamp}/{original}")
            except Exception:
                continue

        if output_file:
            _append_lines(output_file, links)
        return links

    try:
        return _scrape_generic(cdx_url, timeout=timeout, expect_json=True, extractor=_extract)
    except ScraperError as exc:
        return exc.original or exc


# Backwards-compatible aliases (internal code and external imports).
srape = scrape_by_element
scrape = scrape_by_class
idScrape = scrape_by_id
scrapeId = scrape_by_id
dork = scrape_archive_docs
