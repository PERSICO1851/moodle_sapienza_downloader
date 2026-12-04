#!/usr/bin/env python3
"""Scarica i PDF raggiungibili dalla pagina di un corso Moodle."""

import argparse
from email.message import Message
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urljoin, urlsplit, urlunsplit

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright


class MoodleLinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        for attribute in ("href", "src", "data"):
            value = attributes.get(attribute)
            if value:
                self.links.append(value)


def origin(url):
    parts = urlsplit(url)
    return parts.scheme, parts.netloc


def clean_url(url):
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ""))


def is_candidate(url, course_origin, forum_id=None):
    parts = urlsplit(url)
    if (parts.scheme, parts.netloc) != course_origin:
        return False

    path = unquote(parts.path).lower()
    query = unquote(parts.query).lower()
    return (
        ".pdf" in path
        or ".pdf" in query
        or "/mod/resource/view.php" in path
        or "/mod/folder/view.php" in path
        or "/mod/forum/discuss.php" in path
        or (
            forum_id is not None
            and "/mod/forum/view.php" in path
            and parse_qs(parts.query).get("id", [None])[0] == forum_id
        )
    )


def filename_from_response(response, index):
    headers = response.headers
    disposition = headers.get("content-disposition", "")
    message = Message()
    message["content-disposition"] = disposition
    filename = message.get_filename()

    if not filename:
        filename = unquote(Path(urlsplit(response.url).path).name)
    filename = Path(filename.replace("\x00", "")).name

    if not filename or filename in (".", ".."):
        filename = f"analisi1_{index:03}.pdf"
    elif not filename.lower().endswith(".pdf"):
        filename += ".pdf"
    return filename


def unique_path(directory, filename):
    path = directory / filename
    stem, suffix = path.stem, path.suffix
    number = 2
    while path.exists():
        path = directory / f"{stem}_{number}{suffix}"
        number += 1
    return path


def main():
    parser = argparse.ArgumentParser(
        description="Scarica i PDF da una pagina corso Moodle autenticata."
    )
    parser.add_argument("url", help="URL della pagina del corso Analisi 1")
    parser.add_argument(
        "-o", "--output", default="pdf_analisi1", help="Cartella di destinazione"
    )
    args = parser.parse_args()

    course_url = args.url
    course_origin = origin(course_url)
    if course_origin[0] not in ("http", "https") or not course_origin[1]:
        parser.error("specifica un URL Moodle http:// o https:// valido")

    output_dir = Path(args.output).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)
    profile_dir = Path.home() / ".moodle-analisi1-playwright"

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            accept_downloads=True,
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(course_url, wait_until="domcontentloaded")
        input(
            "Nel browser fai login, apri la pagina del corso e attendi che carichi; "
            "poi premi Invio qui. "
        )

        page.wait_for_load_state("domcontentloaded")
        current_url = page.url
        current_url = clean_url(current_url)
        current_parts = urlsplit(current_url)
        forum_id = parse_qs(current_parts.query).get("id", [None])[0]
        candidates = page.locator(
            "a[href], iframe[src], embed[src], object[data]"
        ).evaluate_all(
            """elements => elements.flatMap(element =>
                ["href", "src", "data"]
                    .map(attribute => element.getAttribute(attribute))
                    .filter(Boolean)
            )"""
        )

        queue = []
        seen = set()
        if "/mod/forum/view.php" in current_parts.path.lower() and forum_id:
            seen.add(current_url)
            queue.append(current_url)
        for link in candidates:
            absolute_url = clean_url(urljoin(current_url, link))
            if (
                is_candidate(absolute_url, course_origin, forum_id)
                and absolute_url not in seen
            ):
                seen.add(absolute_url)
                queue.append(absolute_url)

        downloaded = 0
        while queue:
            url = queue.pop(0)
            try:
                response = context.request.get(url, timeout=60_000)
                body = response.body()
            except PlaywrightError as error:
                print(f"Errore nel recupero di {url}: {error}")
                continue

            content_type = response.headers.get("content-type", "").lower()
            disposition = response.headers.get("content-disposition", "").lower()
            looks_like_pdf = (
                body.startswith(b"%PDF-")
                or "application/pdf" in content_type
                or ".pdf" in unquote(urlsplit(response.url).path).lower()
                or ".pdf" in disposition
            )

            if looks_like_pdf and not content_type.startswith("text/html"):
                downloaded += 1
                destination = unique_path(
                    output_dir, filename_from_response(response, downloaded)
                )
                destination.write_bytes(body)
                print(f"Scaricato: {destination}")
                continue

            if "text/html" in content_type:
                link_parser = MoodleLinkParser()
                link_parser.feed(body.decode("utf-8", errors="replace"))
                for link in link_parser.links:
                    absolute_url = clean_url(urljoin(response.url, link))
                    if (
                        absolute_url not in seen
                        and is_candidate(absolute_url, course_origin, forum_id)
                    ):
                        seen.add(absolute_url)
                        queue.append(absolute_url)

        context.close()

    print(f"Completato: {downloaded} PDF salvati in {output_dir.resolve()}")


if __name__ == "__main__":
    main()
