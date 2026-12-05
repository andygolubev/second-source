"""Ground public-statement leads in retrieved words and identifiable post editions."""

import re
import unicodedata
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit


def norm(text):
    return " ".join(unicodedata.normalize("NFKC", text).split())


# Domain filters for original-post discovery. Archive hits must still supply a
# matching quotation, author, dated record and original permalink after extraction.
PLATFORMS = {
    "Truth Social": ("truthsocial.com", "trumpstruth.org"),
    "Twitter/X": ("x.com", "twitter.com"),
    "Bluesky": ("bsky.app",),
}
PLATFORM_NAMES = {
    "Truth Social": r"\btruth\s*social\b",
    "Twitter/X": r"\b(?:Twitter|tweeted|posted on X|on (?:his|her|their) X account)\b",
    "Bluesky": r"\bBluesky\b",
}


def permalink(url):
    try:
        u = urlsplit(url)
        host = (u.hostname or "").lower().removeprefix("www.")
        if (
            u.scheme not in ("http", "https")
            or u.netloc.lower().removeprefix("www.") != host
        ):
            return ""
        path = unquote(u.path).rstrip("/")
        if host == "truthsocial.com":
            m = re.fullmatch(r"/@([\w.-]+)/(?:posts/)?(\d+)", path)
            if m:
                return f"https://{host}/@{m[1].lower()}/{m[2]}"
        if host in ("twitter.com", "x.com") and re.fullmatch(
            r"/[\w]+/status/\d+", path
        ):
            return "https://x.com" + path.lower()
        if host == "bsky.app" and re.fullmatch(r"/profile/[\w.:-]+/post/\w+", path):
            return "https://bsky.app" + path
    except ValueError:
        pass
    return ""


def reporting_credit(doc, raw=""):
    host = urlsplit(doc["url"]).hostname.removeprefix("www.")
    # Wire datelines and standalone bylines identify a reporting organization.
    # Mere mentions and photo credits do not establish syndication.
    for name, domain in (
        ("Reuters", "reuters.com"),
        ("Associated Press", "apnews.com"),
        ("AFP", "afp.com"),
    ):
        aliases = {"Associated Press": r"(?:AP|Associated Press)"}.get(name, name)
        credit = re.search(
            rf"(?im)^[^\n(]{{0,65}}\(({aliases})\)\s*[-–—]|^By[ \t]+({aliases})[ \t]*$",
            raw,
        )
        if host == domain or host.endswith("." + domain) or credit:
            return name, credit[0].strip() if credit else domain
    if host in ("twitter.com", "x.com") and permalink(doc["url"]):
        return urlsplit(doc["url"]).path.split("/")[1], ""
    return host, ""


def clean_excerpt(s):
    s = re.sub(r'^#*\s*[^:\n]{1,65} on (?:X|Twitter):\s*["“]', "", s)
    return re.split(
        r'(?<=[.!?"”])\s+More:|\s+More:\s*(?:["”]|$|https?://)',
        s,
        maxsplit=1,
        flags=re.I,
    )[0].strip()


def terms(s):
    return set(re.findall(r"[^\W_]{3,}", s.casefold())) - {
        "the",
        "and",
        "for",
        "that",
        "this",
        "was",
        "his",
        "her",
        "has",
        "with",
        "from",
        "said",
    }


_NUMBER_WORDS = dict(zip("zero one two three four five six seven eight nine ten eleven twelve".split(),
                         map(str, range(13))))
_QUANTITY = re.compile(
    r"\b(\d+(?:\.\d+)?|" + "|".join(_NUMBER_WORDS) + r")[\s-]*"
    r"(%|percent(?:age)?\b|(?:kilo|centi|milli)?(?:metres?|meters?)\b|"
    r"years?\b|months?\b|days?\b|hours?\b|minutes?\b|seconds?\b|miles?\b|kilograms?\b)"
)


def quantities(text):
    units = set()
    for value, unit in _QUANTITY.findall(text.casefold()):
        unit = unit.replace("metre", "meter").removesuffix("s")
        units.add((_NUMBER_WORDS.get(value, value), "%" if unit.startswith("percent") else unit))
    return units


def passage_rank(text, claim, words=""):
    direct = bool(words and norm(words).casefold() in norm(text).casefold())
    return direct, len(quantities(text) & quantities(claim)), len(terms(text) & terms(claim)), -len(text)


def attribution(text, context, proposed=None):
    """A model may nominate literal fields. A claim or a snippet cannot supply them."""
    platform = next(
        (k for k, rx in PLATFORM_NAMES.items() if re.search(rx, text, re.I)), ""
    )
    if not platform:
        return None
    words = proposed.words.strip(' “"”') if proposed else ""
    if not words or words.casefold() not in text.casefold():
        m = re.search(
            r'(?:said|wrote|posted|stated)[,:]?\s*["“]([^"”\n]{15,240})', text, re.I
        )
        if not m:
            m = re.search(
                r'["“]([^"”\n]{20,240})["”],?\s+.{0,50}?(?:said|wrote|posted)',
                text,
                re.I,
            )
        words = m[1] if m else ""
    words = re.split(r"(?<=[.!?])\s", words, maxsplit=1)[0].strip(' .,;”"')
    if len(terms(words)) < 3 or words.casefold() not in text.casefold():
        return None
    speaker = proposed.speaker.strip() if proposed else ""
    if not speaker or speaker.casefold() not in context.casefold():
        m = re.search(
            r"\b((?:[A-Z][\w’'-]+\s+){1,3}[A-Z][\w’'-]+)\s+(?:has\s+|publicly\s+)?(?:called|said|posted|wrote|demanded)\b",
            context,
        )
        speaker = m[1] if m else ""
    speaker = re.sub(
        r"^(?:(?:US|President|Prime Minister|Senator|CEO|Mr|Ms)\s+)+", "", speaker
    )
    if not speaker:
        return None
    return dict(platform=platform, speaker=speaker, words=words[:230])


DAY = re.compile(
    r"\b(?:Jan\w*|Feb\w*|Mar\w*|Apr\w*|May|Jun\w*|Jul\w*|Aug\w*|Sep\w*|Oct\w*|Nov\w*|Dec\w*)\s+\d{1,2},?\s+\d{4}\b|\b\d{4}-\d{2}-\d{2}",
    re.I,
)


def calendar_day(text):
    match = DAY.search(text)
    if match:
        for fmt in ("%Y-%m-%d", "%B %d %Y", "%b %d %Y"):
            try:
                return datetime.strptime(match[0].replace(",", ""), fmt).date()
            except ValueError:
                continue
    return None


def search_terms(lead, claim):
    day = DAY.search(claim)
    return f'"{lead["words"]}" {lead["speaker"]} {lead["platform"]} {day[0] if day else ""}'.strip()


def original_link(raw):
    # Restrict to the field or hyperlink that the record labels as its original.
    for line in raw.splitlines():
        if re.search(r"\bOriginal (?:URL|Post)\b", line, re.I):
            for url in re.findall(r"https?://[^\s|)<>\]]+", line):
                if permalink(url):
                    return url
    return ""


def post_date(raw):
    fields = re.findall(r"(?im)\bOriginal Post Date[ \t]*[|:][ \t]*([^|\n]+)", raw)
    return next((v.strip() for v in fields if calendar_day(v)), "")


class ArchiveTable(HTMLParser):
    """Read visible table cells without confusing capture and publication dates."""

    def __init__(self):
        super().__init__()
        self.field = None
        self.row = []
        self.metadata = {}

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        if tag in ("td", "th"):
            self.field = []

    def handle_data(self, data):
        if self.field is not None:
            self.field.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.field is not None:
            self.row.append(norm("".join(self.field)))
            self.field = None
        if tag == "tr" and len(self.row) == 2:
            self.metadata[self.row[0].casefold()] = self.row[1]


def post_proof(doc, raw, lead, quotes, question=""):
    """Verify the same utterance in the primary post or an archive's record."""
    direct = permalink(doc["url"])
    original = doc["url"] if direct else original_link(raw)
    key = permalink(original)
    if not key or urlsplit(key).hostname not in PLATFORMS[lead["platform"]][:2]:
        return None
    quote = next(
        (q for q in quotes if lead["words"].casefold() in norm(q).casefold()), None
    )
    if not quote:
        return None
    # Bind the attributed speaker to the account on the original permalink.
    parts = urlsplit(key).path.split("/")
    handle = parts[2].split(".")[0] if parts[1] == "profile" else parts[1].lstrip("@")
    name = re.sub(r"[^\w]", "", lead["speaker"].casefold())
    account = re.sub(r"[^\w]", "", handle.casefold())
    if account not in (name, "real" + name):
        return None
    if not direct:
        stamp = post_date(raw)
        if not stamp:
            return None
    else:
        label = re.search(
            r"(?im)(?:\bPosted|\bPublished)(?:\*|:|\s)+([^\n]{4,100})", raw
        )
        if not label or not re.search(r"\b\d{4}\b", label[1]):
            return None
        stamp = label[1].strip()
    expected = calendar_day(question)
    if not calendar_day(stamp) or (expected and expected != calendar_day(stamp)):
        return None
    return dict(
        key=key,
        url=original,
        method="direct" if direct else "archive",
        timestamp=stamp,
        quote=quote,
    )


DISMISSAL = re.compile(r"\b(?:fired|sacked|dismissed|terminated|ousted)\b", re.I)


def dismissal_gap(claim, quote, verdict="supports"):
    """Check a completed-dismissal assertion against what the passage actually says."""
    if not DISMISSAL.search(claim):
        return False
    # "The engine fired" and "the court dismissed the appeal" are different events.
    if not re.search(
        r"\b(?:CEO|chief|employees?|executives?|workers?|staff|board|coach|manager)\b",
        claim,
        re.I,
    ) and not re.search(
        r"\b(?:fired|sacked|dismissed|ousted)\s+[A-Z][\w-]+\s+[A-Z][\w-]+\b", claim
    ):
        return False
    hypothetical = r"\b(?:should|must|could|would|may|might|to)\s+(?:be|get)\s+(?:fired|sacked|dismissed|terminated|ousted)\b"
    remaining = re.sub(hypothetical, "", quote, flags=re.I)
    if DISMISSAL.search(remaining):
        return False
    if verdict == "contradicts":
        return bool(
            re.search(r"\b(?:resign\w*|step down|should go)\b", remaining, re.I)
            or remaining != quote
        )
    return True
