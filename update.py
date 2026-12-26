from __future__ import annotations

from datetime import datetime
from pathlib import Path
import argparse
import re
import shutil
import subprocess

BASE = Path(__file__).resolve().parent

HEAD_START = "<!-- AURUM_OG_HEAD_START -->"
HEAD_END = "<!-- AURUM_OG_HEAD_END -->"
BODY_START = "<!-- AURUM_SUITE_BODY_START -->"
BODY_END = "<!-- AURUM_SUITE_BODY_END -->"

DEFAULT_LIVE_URL = "https://tripti-weds-shubh.vercel.app"
CONTACT_PHONE_WA = "919910888417"
INSTAGRAM_URL = "https://www.instagram.com/triptikeshubhdin?dmpr=d29lbzRwNjBmejd2"
TARGET_HASHTAG = "#triptikeshubhdin"
TARGET_VENUE = "Crystal Hall by Red Carpets Continental"
TARGET_WEDDING_VENUE = "THE AURUM"
TARGET_WEDDING_ADDR = "RAJ NAGAR EXTENSION"
TARGET_WEDDING_CITY = "GHAZIABAD"
TARGET_WEDDING_MAP_URL = "https://maps.google.com/?q=The+Aurum+Raj+Nagar+Extension+Ghaziabad"
OG_BANNER_OVERRIDE = "Banner-og.jpg?v=3"
PHOTO_CAPTION = "Tripti &amp; Shubh • Forever Begins"

EVENT_IMAGE_MAP = {
    "2027-01-30": "Mata ki Chowki.jpeg",
    "2027-02-05": "Sagan ceremony.jpeg",
    "2027-02-08": "Mehendi.jpeg",
    "2027-02-09": "Wedding.jpeg",
}

SAGAN_BOX_HTML = """<div class="event-details-box">
  <p><strong>SAGAN CEREMONY:</strong> 5:30 PM</p>
  <p><strong>DINNER:</strong> 8:00 PM ONWARDS</p>
  <p><strong>EVENING:</strong> DRINKS, DANCE &amp; DINE</p>
</div>"""

WEDDING_BOX_HTML = """<div class="wedding-sub-timings">
  <div><strong>RECEPTION OF BARAAT:</strong> 4:00 PM</div>
  <div><strong>PHERE:</strong> 5:00 PM</div>
  <div><strong>DRINKS &amp; DINNER:</strong> 8:00 PM ONWARDS</div>
</div>"""


def detect_banner_file() -> str:
    for candidate in (
        "Banner.png",
        "Banner.jpeg",
        "Banner.jpg",
        "Banner.webp",
        "banner.png",
        "banner.jpg",
        "Shaadi.jpeg",
    ):
        if (BASE / candidate).exists():
            return candidate
    return "Banner.png"


def detect_image_file(stem: str, default_ext: str) -> str:
    for ext in (default_ext, ".png", ".jpg", ".jpeg", ".webp"):
        candidate = f"{stem}{ext}"
        if (BASE / candidate).exists():
            return candidate
    return f"{stem}{default_ext}"


def read_and_optional_backup(path: Path, make_backup: bool) -> str:
    if not path.exists():
        return ""
    content = path.read_text(encoding="utf-8", errors="ignore")
    if make_backup:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        bak = path.with_name(f"{path.name}.bak_{stamp}")
        bak.write_text(content, encoding="utf-8")
    return content


def build_share_urls(banner_file: str, base_url: str) -> tuple[str, str]:
    clean_base = (base_url or DEFAULT_LIVE_URL).strip().rstrip("/")
    if not clean_base.startswith(("http://", "https://")):
        clean_base = DEFAULT_LIVE_URL
    share_banner = (
        OG_BANNER_OVERRIDE
        if banner_file.lower().startswith("banner.") and (BASE / "Banner-og.jpg").exists()
        else banner_file
    )
    return f"{clean_base}/", f"{clean_base}/{share_banner}"


def strip_and_replace_phones(text: str) -> str:
    text = re.sub(
        r"https?://(?:wa\.me|api\.whatsapp\.com/send\?phone=)(?:\d*/?)+",
        f"https://wa.me/{CONTACT_PHONE_WA}",
        text,
    )
    text = re.sub(r"tel:\+?[\d\s\-]{7,16}", f"tel:{CONTACT_PHONE_WA}", text)
    return text


def remove_div_by_class(html: str, class_name: str) -> str:
    pattern = re.compile(
        rf'<div[^>]*class=["\'][^"\']*\b{re.escape(class_name)}\b[^"\']*["\'][^>]*>',
        re.IGNORECASE,
    )
    while True:
        m = pattern.search(html)
        if not m:
            break
        depth = 1
        pos = m.end()
        tag_re = re.compile(r"</?div\b[^>]*>", re.IGNORECASE)
        for tm in tag_re.finditer(html, pos):
            if tm.group(0).startswith("</"):
                depth -= 1
                if depth == 0:
                    end_pos = tm.end()
                    start_pos = m.start()
                    while start_pos > 0 and html[start_pos - 1] in " \t":
                        start_pos -= 1
                    html = html[:start_pos] + html[end_pos:]
                    break
            else:
                depth += 1
        else:
            break
    return html


def replace_div_inner_by_id(html: str, div_id: str, new_inner: str) -> str:
    pattern = re.compile(
        rf'<div[^>]*\bid=["\']{re.escape(div_id)}["\'][^>]*>',
        re.IGNORECASE,
    )
    m = pattern.search(html)
    if not m:
        return html
    depth = 1
    pos = m.end()
    tag_re = re.compile(r"</?div\b[^>]*>", re.IGNORECASE)
    for tm in tag_re.finditer(html, pos):
        if tm.group(0).startswith("</"):
            depth -= 1
            if depth == 0:
                return html[: m.end()] + new_inner + html[tm.start() :]
        else:
            depth += 1
    return html


def remove_divs_by_class_within(fragment: str, class_name: str) -> str:
    pattern = re.compile(
        rf'<div[^>]*class=["\'][^"\']*\b{re.escape(class_name)}\b[^"\']*["\'][^>]*>',
        re.IGNORECASE,
    )
    while True:
        m = pattern.search(fragment)
        if not m:
            break
        depth = 1
        pos = m.end()
        tag_re = re.compile(r"</?div\b[^>]*>", re.IGNORECASE)
        for tm in tag_re.finditer(fragment, pos):
            if tm.group(0).startswith("</"):
                depth -= 1
                if depth == 0:
                    end_pos = tm.end()
                    start_pos = m.start()
                    while start_pos > 0 and fragment[start_pos - 1] in " \t":
                        start_pos -= 1
                    fragment = fragment[:start_pos] + fragment[end_pos:]
                    break
            else:
                depth += 1
        else:
            break
    return fragment


def remove_unwanted_sections(html: str) -> str:
    body_pat = re.compile(rf"\s*{re.escape(BODY_START)}.*?{re.escape(BODY_END)}\s*", re.DOTALL)
    html = body_pat.sub("\n", html)
    html = re.sub(r'<section[^>]*id=["\']aurum-luxury-suite["\'][^>]*>.*?</section>', "", html, flags=re.DOTALL)
    html = re.sub(
        r'\s*(?:<!--[^>]*BOARDING PASS RSVP[^>]*-->\s*)?<section[^>]*class=["\'][^"\']*rsvp-section[^"\']*["\'][^>]*>.*?</section>',
        "",
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    html = re.sub(
        r'\s*(?:<!--[^>]*POSTCARD FOOTER[^>]*-->\s*)?<footer[^>]*class=["\'][^"\']*postcard-footer[^"\']*["\'][^>]*>.*?</footer>',
        "",
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    html = re.sub(
        r'(?:<!--[^>]*OUR STORY[^>]*-->\s*)?<section[^>]*class=["\'][^"\']*story-section[^"\']*["\'][^>]*>.*?</section>\s*(?:<div class="lotus-divider"[^>]*>.*?</div>\s*)?',
        "",
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    html = remove_div_by_class(html, "shagun-lifafa-section")
    html = remove_div_by_class(html, "aashirwad-wall-box")
    html = remove_div_by_class(html, "guest-personal-pill")
    return html


def ensure_standalone_instagram_button(html: str) -> str:
    insta_block = (
        '\n        <div class="instagram-standalone-wrap">\n'
        f'          <a href="{INSTAGRAM_URL}" target="_blank" rel="noopener noreferrer" class="instagram-standalone-btn">\n'
        '            📸 Follow @triptikeshubhdin on Instagram\n'
        '          </a>\n'
        '        </div>'
    )
    html = re.sub(
        r'<a[^>]*class=["\'][^"\']*instagram-btn[^"\']*["\'][^>]*>.*?</a>',
        "",
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if 'class="instagram-standalone-btn"' not in html:
        target = '<div class="heart-sync-box">'
        if target in html:
            html = html.replace(target, target + insta_block, 1)
    return html


def _replace_card_timing_with_box(html: str, date_attr: str, box_html: str) -> str:
    card_pat = re.compile(
        rf'(<div class="event-card[^"]*"[^>]*data-event-date="{re.escape(date_attr)}"[^>]*>)(.*?)(<div class="venue-block\b)',
        re.DOTALL | re.IGNORECASE,
    )

    def _patch_card(m: re.Match) -> str:
        open_tag, body, venue_tag = m.group(1), m.group(2), m.group(3)
        body = remove_divs_by_class_within(body, "event-details-box")
        body = remove_divs_by_class_within(body, "wedding-sub-timings")
        if date_attr != "2027-02-09":
            body = re.sub(r'<p class="event-time">.*?</p>\s*', "", body, flags=re.DOTALL | re.IGNORECASE)
        indented = "\n\n          " + box_html.replace("\n", "\n          ") + "\n\n          "
        if date_attr == "2027-02-09":
            day_pat = re.compile(r'(<p class="event-time">.*?</p>)', re.DOTALL | re.IGNORECASE)
            if day_pat.search(body):
                body = day_pat.sub(rf"\1{indented}", body, count=1)
                return f"{open_tag}{body}{venue_tag}"
        date_pat = re.compile(r'(<p class="event-date">.*?</p>)', re.DOTALL | re.IGNORECASE)
        if date_pat.search(body):
            body = date_pat.sub(rf"\1{indented}", body, count=1)
        else:
            body = indented + body
        return f"{open_tag}{body}{venue_tag}"

    return card_pat.sub(_patch_card, html, count=1)


def patch_event_images(html: str) -> str:
    for date_attr, img_name in EVENT_IMAGE_MAP.items():
        card_pat = re.compile(
            rf'(<div class="event-card[^"]*"[^>]*data-event-date="{re.escape(date_attr)}"[^>]*>.*?<img\s+src=")[^"]+(")',
            re.DOTALL | re.IGNORECASE,
        )
        html = card_pat.sub(rf"\g<1>{img_name}\2", html, count=1)
    return html


def patch_wedding_venue(html: str) -> str:
    venue_block = (
        '<div class="venue-block">\n'
        '            <span class="venue-lbl">VENUE</span>\n'
        f'            <h4 class="venue-name">{TARGET_WEDDING_VENUE}</h4>\n'
        f'            <p class="venue-addr">{TARGET_WEDDING_ADDR}</p>\n'
        f'            <p class="venue-city">{TARGET_WEDDING_CITY}</p>\n'
        '            <br/>\n'
        f'            <a href="{TARGET_WEDDING_MAP_URL}" target="_blank" rel="noopener" class="map-btn"><span>📍</span> VIEW ON MAPS</a>\n'
        '          </div>'
    )
    card_pat = re.compile(
        r'(<div class="event-card[^"]*"[^>]*data-event-date="2027-02-09"[^>]*>.*?)(<div class="venue-block\b.*?</div\s*>\s*</div>)',
        re.DOTALL | re.IGNORECASE,
    )
    return card_pat.sub(lambda m: m.group(1) + venue_block + "\n        </div>", html, count=1)


def patch_venue_numbers(html: str) -> str:
    replacements = (
        (
            r'(?<!<span class="venue-num">)\b3RD\b(?!</span>)(\s+FLOOR,\s*MAHARANI\s+HOTEL)',
            r'<span class="venue-num">3RD</span>\1',
        ),
        (
            r'(?<!<span class="venue-num">)\bR-13/80\b(?!</span>)(,\s*RAJ\s+NAGAR)',
            r'<span class="venue-num">R-13/80</span>\1',
        ),
    )
    for pattern, repl in replacements:
        html = re.sub(pattern, repl, html, flags=re.IGNORECASE)
    return html


def verify_index_integrity(html: str) -> None:
    for marker in ("</body>", "</html>", 'id="ashirwadWallCard"'):
        if marker not in html:
            raise RuntimeError(f"index.html integrity check failed: missing {marker}")


def patch_index_html(banner_file: str, base_url: str, make_backup: bool) -> None:
    path = BASE / "index.html"
    html = read_and_optional_backup(path, make_backup)
    if not html:
        return

    og_url, og_image = build_share_urls(banner_file, base_url)
    og_url_tag = f'\n  <meta property="og:url" content="{og_url}" />' if og_url else ""
    og_secure_tag = (
        f'\n  <meta property="og:image:secure_url" content="{og_image}" />'
        if og_image.startswith("https://")
        else ""
    )

    head_meta = f"""
  <meta name="description" content="Together with Grover Family, celebrate Tripti &amp; Shubh on 9 February 2027 in Ghaziabad. {TARGET_HASHTAG}" />
  <link rel="canonical" href="{og_url}" />
  <meta property="og:type" content="website" />{og_url_tag}
  <meta property="og:site_name" content="Royal Wedding Invitation" />
  <meta property="og:title" content="Tripti Weds Shubh | Royal Wedding Invitation" />
  <meta property="og:description" content="9 February 2027 • {TARGET_VENUE}, Ghaziabad. 30 Jan Mata Ki Chowki, 5 Feb Sagan, 8 Feb Mehndi, 9 Feb Wedding." />
  <meta property="og:image" content="{og_image}" />{og_secure_tag}
  <meta property="og:image:alt" content="Tripti and Shubh Royal Wedding Banner" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="Tripti Weds Shubh | Royal Wedding Invitation" />
  <meta name="twitter:description" content="9 February 2027 • {TARGET_VENUE}, Ghaziabad. {TARGET_HASHTAG}" />
  <meta name="twitter:image" content="{og_image}" />
""".strip()

    wrapped_head = f"{HEAD_START}\n{head_meta}\n{HEAD_END}"
    head_pat = re.compile(rf"{re.escape(HEAD_START)}.*?{re.escape(HEAD_END)}", re.DOTALL)
    if head_pat.search(html):
        html = head_pat.sub(lambda _: wrapped_head, html, count=1)

    html = remove_unwanted_sections(html)
    html = html.replace("#ShubhKiTripti", TARGET_HASHTAG).replace("#shubhkitripti", TARGET_HASHTAG)
    html = ensure_standalone_instagram_button(html)
    html = (
        html.replace("Sachdeva &amp; Grover Family", "Grover Family")
        .replace("Sachdeva & Grover Family", "Grover Family")
        .replace("Sachdeva Family", "Grover Family")
    )

    html = re.sub(
        r'(<div class="event-card[^"]*"[^>]*data-event-date="2027-02-05"[^>]*>.*?<h4 class="venue-name">).*?(</h4>)',
        rf"\g<1>{TARGET_VENUE.upper()}\2",
        html,
        count=1,
        flags=re.DOTALL,
    )
    html = _replace_card_timing_with_box(html, "2027-02-05", SAGAN_BOX_HTML)
    html = _replace_card_timing_with_box(html, "2027-02-09", WEDDING_BOX_HTML)
    html = patch_event_images(html)
    html = patch_wedding_venue(html)
    html = patch_venue_numbers(html)

    caricature_file = detect_image_file("Caricature", ".jpeg")
    html = re.sub(
        r'(<div class="caricature-frame">\s*<img\s+src=")[^"]+(")',
        rf"\g<1>{caricature_file}\2",
        html,
        count=1,
        flags=re.DOTALL,
    )

    slide_photo = detect_image_file("one", ".jpeg")
    single_slide = (
        '\n            <div class="photo-slide active" data-index="0">\n'
        f'              <img src="{slide_photo}" alt="{PHOTO_CAPTION}" class="lightbox-trigger" decoding="async" />\n'
        '              <span class="zoom-hint-badge">🔍</span>\n'
        '            </div>\n          '
    )
    html = replace_div_inner_by_id(html, "carouselTrack", single_slide)

    html = remove_div_by_class(html, "carousel-dots")
    html = strip_and_replace_phones(html)
    verify_index_integrity(html)
    path.write_text(html, encoding="utf-8")


def verify_script_syntax(path: Path) -> None:
    node = shutil.which("node")
    if not node:
        return
    res = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"script.js syntax check failed:\n{res.stderr.strip()}")


def patch_script_js(make_backup: bool) -> None:
    path = BASE / "script.js"
    js = read_and_optional_backup(path, make_backup)
    if not js:
        return
    js = re.sub(
        r"const\s+RSVP_WHATSAPP_NUMBER\s*=\s*['\"][^'\"]*['\"]",
        f'const RSVP_WHATSAPP_NUMBER = "{CONTACT_PHONE_WA}"',
        js,
    )
    js = re.sub(
        r"https://wa\.me/\d+\$\{RSVP_WHATSAPP_NUMBER\}",
        r"https://wa.me/${RSVP_WHATSAPP_NUMBER}",
        js,
    )
    js = js.replace("#ShubhKiTripti", TARGET_HASHTAG).replace("#shubhkitripti", TARGET_HASHTAG)
    js = strip_and_replace_phones(js)
    path.write_text(js, encoding="utf-8")
    verify_script_syntax(path)


def check_media_assets(banner_file: str) -> None:
    for name in (
        "song.mp3",
        banner_file,
        "Caricature.jpeg",
        "Gate.jpeg",
        "Open.jpeg",
        "one.jpeg",
        "Mata ki Chowki.jpeg",
        "Sagan ceremony.jpeg",
        "Mehendi.jpeg",
        "Wedding.jpeg",
    ):
        p = BASE / name
        print(f"[check] {name}: {'FOUND' if p.exists() else 'MISSING'}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Safely patch bride-side wedding invite files.")
    parser.add_argument(
        "--base-url",
        default=DEFAULT_LIVE_URL,
        help=f"Live HTTPS base URL (default: {DEFAULT_LIVE_URL})",
    )
    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="Skip creating .bak_* files",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    make_backup = not args.no_backup
    banner_file = detect_banner_file()
    patch_index_html(banner_file, args.base_url, make_backup)
    patch_script_js(make_backup)
    check_media_assets(banner_file)
    print("Safely updated index.html and script.js")


if __name__ == "__main__":
    main()