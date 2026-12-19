"""Tiny HTML element index (Python stdlib only).

Every element gets its tag, attributes, start/end offsets in the source and its parent, so callers can slice the
ORIGINAL markup (mockups keep their exact HTML) and match simple CSS selectors. Good enough for design-doc HTML;
it is not a browser (no :nth-child, no sibling combinators).
"""
import html as _html
import re
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class El:
    __slots__ = ("i", "tag", "attrs", "start", "tag_end", "end", "parent", "children")

    def __init__(self, i, tag, attrs, start, tag_end, parent):
        self.i, self.tag, self.attrs, self.start, self.tag_end, self.parent = i, tag, attrs, start, tag_end, parent
        self.end, self.children = None, []

    @property
    def classes(self):
        return set((self.attrs.get("class") or "").split())

    def get(self, k, d=None):
        return self.attrs.get(k, d)

    def ancestors(self):
        p = self.parent
        while p is not None:
            yield p
            p = p.parent

    def __repr__(self):
        return f"<{self.tag}{'.' + '.'.join(sorted(self.classes)) if self.classes else ''} @{self.start}>"


class _Parser(HTMLParser):
    def __init__(self, src):
        super().__init__(convert_charrefs=True)
        self.src = src
        self.lines = [0] + [m.end() for m in re.finditer(r"\n", src)]
        self.els, self.stack = [], []

    def _off(self):
        ln, col = self.getpos()
        return self.lines[ln - 1] + col

    def _new(self, tag, attrs):
        s = self._off()
        te = s + len(self.get_starttag_text() or "")
        el = El(len(self.els), tag, {k: (v if v is not None else "") for k, v in attrs}, s, te, self.stack[-1] if self.stack else None)
        if el.parent is not None:
            el.parent.children.append(el)
        self.els.append(el)
        return el

    def handle_starttag(self, tag, attrs):
        el = self._new(tag, attrs)
        if tag in VOID:
            el.end = el.tag_end
        else:
            self.stack.append(el)

    def handle_startendtag(self, tag, attrs):
        el = self._new(tag, attrs)
        el.end = el.tag_end

    def handle_endtag(self, tag):
        if not any(x.tag == tag for x in self.stack):
            return
        s = self._off()
        e = self.src.find(">", s) + 1 or len(self.src)
        while self.stack:
            x = self.stack.pop()
            if x.tag == tag:
                x.end = e
                break
            x.end = s  # closed implicitly (e.g. an unclosed <p> or <li>)

    def close(self):
        super().close()
        for x in self.stack:
            x.end = len(self.src)
        self.stack = []


class Doc:
    """Parsed document: .src, .els (document order). Use select() / text() / outer()."""

    def __init__(self, src):
        self.src = src
        p = _Parser(src)
        p.feed(src)
        p.close()
        self.els = p.els

    def outer(self, el):
        return self.src[el.start:el.end]

    def inner(self, el):
        if el.end == el.tag_end:
            return ""
        close = self.src.rfind("</", el.tag_end, el.end)
        return self.src[el.tag_end:close if close >= 0 else el.end]

    def select(self, selector, within=None):
        """Elements matching a selector list ("a, b"), in document order, optionally only inside `within`."""
        if not selector:
            return []
        chains = [parse_selector(s) for s in split_list(selector)]
        pool = self.els if within is None else [e for e in self.els if within.start < e.start and e.end <= within.end]
        return [e for e in pool if any(match_chain(e, c) for c in chains)]

    def first(self, selector, within=None):
        r = self.select(selector, within)
        return r[0] if r else None

    def text(self, el, exclude=(), sep=" "):
        """Visible text of an element; `exclude` = elements inside it whose text is dropped."""
        cuts = sorted((x.start, x.end) for x in exclude if el.start <= x.start and x.end <= el.end)
        parts, pos = [], el.start
        for a, b in cuts:
            if a >= pos:
                parts.append(self.src[pos:a])
                pos = b
        parts.append(self.src[pos:el.end])
        return to_text("".join(parts), sep)


def to_text(markup, sep=" "):
    s = re.sub(r"<(style|script|svg)\b.*?</\1>", " ", markup, flags=re.S | re.I)
    if sep != " ":
        s = re.sub(r"<(br|/?(div|p|li|tr|td|th|h\d|section|header|footer|button|ul|ol))\b[^>]*>", sep, s, flags=re.I)
    s = _html.unescape(re.sub(r"<[^>]+>", " ", s)).replace(" ", " ")
    if sep != " ":
        s = re.sub(r"\s*" + re.escape(sep.strip()) + r"(\s*" + re.escape(sep.strip()) + r")*\s*", sep, s)
        s = s.strip(" " + sep.strip())
    return re.sub(r"[ \t\r\n]+", " ", s).strip()


# ───────────────────────── selectors ─────────────────────────
_COMPOUND = re.compile(r"^(?P<tag>[a-zA-Z][\w-]*|\*)?(?P<rest>(?:[.#][\w-]+|\[[^\]]+\]|:not\([^)]*\))*)$")


def split_list(selector):
    out, depth, buf = [], 0, ""
    for ch in selector:
        depth += ch in "([" and 1 or (ch in ")]" and -1 or 0)
        if ch == "," and depth == 0:
            out.append(buf.strip())
            buf = ""
        else:
            buf += ch
    if buf.strip():
        out.append(buf.strip())
    return out


def parse_selector(sel):
    """'div.a > .b [x=y]' → [(None, compound), ('>', compound), (' ', compound)]"""
    sel = re.sub(r"\s*>\s*", " > ", sel.strip())
    toks, chain, comb = sel.split(), [], None
    for t in toks:
        if t == ">":
            comb = ">"
            continue
        m = _COMPOUND.match(t)
        if not m:
            raise ValueError(f"unsupported selector part {t!r} in {sel!r}")
        rest = m["rest"] or ""
        comp = {"tag": (m["tag"] or "*").lower(), "cls": re.findall(r"\.([\w-]+)", re.sub(r"\[[^\]]*\]|:not\([^)]*\)", "", rest)),
                "id": (re.findall(r"#([\w-]+)", re.sub(r"\[[^\]]*\]|:not\([^)]*\)", "", rest)) or [None])[0],
                "attrs": [_attr(a) for a in re.findall(r"\[([^\]]+)\]", re.sub(r":not\([^)]*\)", "", rest))],
                "not": [parse_selector(n)[-1][1] for n in re.findall(r":not\(([^)]*)\)", rest)]}
        chain.append((comb if chain else None, comp))
        comb = " "
    return chain


def _attr(a):
    m = re.match(r"^\s*([\w:-]+)\s*(?:([~^$*|]?=)\s*['\"]?(.*?)['\"]?)?\s*$", a)
    return (m[1].lower(), m[2], m[3]) if m else (a.lower(), None, None)


def match_compound(el, c):
    if c["tag"] != "*" and el.tag != c["tag"]:
        return False
    if c["id"] and el.attrs.get("id") != c["id"]:
        return False
    if c["cls"] and not set(c["cls"]) <= el.classes:
        return False
    for k, op, v in c["attrs"]:
        if k not in el.attrs:
            return False
        val = el.attrs[k]
        if op == "=" and val != v or op == "~=" and v not in val.split() or op == "^=" and not val.startswith(v) \
                or op == "$=" and not val.endswith(v) or op == "*=" and v not in val:
            return False
    return not any(match_compound(el, n) for n in c["not"])


def match_chain(el, chain):
    def rec(e, i):
        comb, comp = chain[i]
        if not match_compound(e, comp):
            return False
        if i == 0:
            return True
        if comb == ">":
            return e.parent is not None and rec(e.parent, i - 1)
        return any(rec(a, i - 1) for a in e.ancestors())
    return rec(el, len(chain) - 1)
