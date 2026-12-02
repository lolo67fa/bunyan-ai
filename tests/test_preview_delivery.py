"""The preview must render for a guest, whose cookie the sandboxed preview never sends again.

Regression for the blank preview on the live site (projects completed with QA 8/8 but the preview
showed only "BUNYAN AI" and an empty button). The preview is served with
``Content-Security-Policy: sandbox``, so the document has an opaque origin. A browser then treats
the document's own requests for style.css and app.js as cross-site and leaves out the SameSite=Lax
guest cookie: the owner check answers 404 and the app has no style and no script. Only the first
request (the iframe or tab navigation) carries the cookie.

So the preview document must be complete on its own: style and script inlined, allowed by their
SHA-256 hashes, with the sandbox and every other restriction unchanged. No LLM, network or Node.js.
"""

import base64
import hashlib
import re

import pytest
from fastapi.testclient import TestClient

from backend import artifacts, main, security, storage

SECRET = "test-session-secret-0123456789-abcdefghijklmnop"
BOOKING_AR = "أبغى موقع بسيط لإدارة الحجوزات، أضيف حجز جديد، أشوف الحجوزات، أعدل الموعد وألغي الحجز."


@pytest.fixture
def guest_mode(monkeypatch):
    monkeypatch.setenv("BUNYAN_AUTH", "guest")
    monkeypatch.setenv("BUNYAN_SESSION_SECRET", SECRET)
    monkeypatch.setenv("BUNYAN_COOKIE_SECURE", "false")  # the test client talks plain http
    for reset in (security.guest_sessions.reset, security.limits.reset, security.authenticator.reset):
        reset()
    yield
    for reset in (security.guest_sessions.reset, security.limits.reset, security.authenticator.reset):
        reset()


def generate(client, idea=BOOKING_AR):
    response = client.post("/projects", json={"prompt": idea})
    assert response.status_code == 201, response.text
    pid = response.json()["project_id"]
    assert client.post(f"/projects/{pid}/approve", json={"approved": True}).status_code == 200
    assert client.get(f"/projects/{pid}").json()["status"] == "completed"
    return pid


def on_disk(pid, name):
    return (storage.project_dir(pid) / "app" / name).read_text(encoding="utf-8")


def csp_hash(text):
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode() + "'"


def inline(html, tag):
    found = re.findall(rf"<{tag}>(.*?)</{tag}>", html, flags=re.S)
    assert len(found) == 1, f"expected exactly one inline <{tag}>"
    return found[0]


def test_guest_preview_needs_no_second_request(guest_mode):
    """Exactly the live failure: everything the app needs comes with the one cookie-carrying request."""
    owner = TestClient(main.app)
    pid = generate(owner)

    page = owner.get(f"/projects/{pid}/preview/")
    assert page.status_code == 200 and page.headers["content-type"] == "text/html; charset=utf-8"
    html = page.text

    # What the sandboxed document would still have to fetch. Without the cookie it gets 404.
    assert not re.search(r"<link[^>]+stylesheet", html), "style.css would load without the guest cookie"
    assert not re.search(r"<script[^>]+src=", html), "app.js would load without the guest cookie"
    cookieless = TestClient(main.app)  # the browser leaves the SameSite=Lax cookie out of these
    assert cookieless.get(f"/projects/{pid}/preview/app.js").status_code == 404
    assert cookieless.get(f"/projects/{pid}/preview/style.css").status_code == 404

    # The app itself is unchanged: the same style and the same code, only placed inline.
    assert inline(html, "style") == on_disk(pid, "style.css")
    assert inline(html, "script") == on_disk(pid, "app.js")
    assert 'data-testid="btn-add"' in html and 'data-testid="records-table"' in html


def test_inline_code_is_allowed_by_hash_and_the_sandbox_is_unchanged(guest_mode):
    owner = TestClient(main.app)
    pid = generate(owner)
    response = owner.get(f"/projects/{pid}/preview/")
    policy = response.headers["content-security-policy"]
    html = response.text

    assert policy.startswith("sandbox allow-scripts allow-forms allow-modals;")
    assert "allow-same-origin" not in policy and "'unsafe-inline'" not in policy and "'unsafe-eval'" not in policy
    assert "default-src 'none'" in policy and "base-uri 'none'" in policy and "form-action 'none'" in policy
    script_src = re.search(r"script-src ([^;]+)", policy).group(1).split()
    style_src = re.search(r"style-src ([^;]+)", policy).group(1).split()
    assert csp_hash(inline(html, "script")) in script_src
    assert csp_hash(inline(html, "style")) in style_src
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "no-store"
    assert "x-frame-options" not in response.headers


def test_preview_is_still_private_to_its_owner(guest_mode):
    owner, other = TestClient(main.app), TestClient(main.app)
    pid = generate(owner)
    other.get("/")  # another visitor with their own cookie
    assert other.get(f"/projects/{pid}/preview/").status_code == 404
    assert other.get(f"/projects/{pid}/preview/index.html").status_code == 404


def test_reloading_index_html_by_name_gives_the_same_complete_document(guest_mode):
    owner = TestClient(main.app)
    pid = generate(owner)
    assert owner.get(f"/projects/{pid}/preview/index.html").text == owner.get(f"/projects/{pid}/preview/").text


def test_download_keeps_the_separate_files(guest_mode):
    """Only the preview is combined; the ZIP holds the generated files exactly as they are."""
    import io
    import zipfile

    owner = TestClient(main.app)
    pid = generate(owner)
    archive = zipfile.ZipFile(io.BytesIO(owner.get(f"/projects/{pid}/download").content))
    assert archive.read("app/index.html") == (storage.project_dir(pid) / "app" / "index.html").read_bytes()
    assert 'href="style.css"' in on_disk(pid, "index.html") and 'src="app.js"' in on_disk(pid, "index.html")


# ---------- the document builder ----------

INDEX = ('<!doctype html><html><head><link rel="stylesheet" href="style.css"></head>'
         '<body><main id="m"></main><script src="app.js"></script></body></html>')


def build(tmp_path, index=INDEX, css="body{color:red}", js="init();"):
    for name, text in (("index.html", index), ("style.css", css), ("app.js", js)):
        (tmp_path / name).write_text(text, encoding="utf-8", newline="")
    return artifacts.build_preview_document(tmp_path / "index.html", tmp_path / "style.css", tmp_path / "app.js")


def test_builder_inlines_both_files(tmp_path):
    doc = build(tmp_path)
    assert doc.html == ('<!doctype html><html><head><style>body{color:red}</style></head>'
                        '<body><main id="m"></main><script>init();</script></body></html>')
    assert doc.script_hash == csp_hash("init();") and doc.style_hash == csp_hash("body{color:red}")


def test_builder_cannot_be_broken_out_of_by_a_closing_tag(tmp_path):
    """Text that would end the inline element early is escaped; the code means the same."""
    doc = build(tmp_path, css='a::after{content:"</style><script>x()</script>"}',
                js="const s = '</script><img src=x>'; const c = '<!-- x';")
    assert doc.html.count("</script>") == 1 and doc.html.count("</style>") == 1
    assert "<\\/script>" in doc.html and "<\\/style>" in doc.html and "<\\!--" in doc.html
    assert doc.script_hash == csp_hash(inline(doc.html, "script"))
    assert doc.style_hash == csp_hash(inline(doc.html, "style"))


def test_builder_hashes_what_the_browser_will_see(tmp_path):
    """HTML parsing turns CRLF into LF; the hash must match the parsed text."""
    doc = build(tmp_path, js="a();\r\nb();\r\n", css="p{}\r\n")
    assert "\r" not in doc.html
    assert doc.script_hash == csp_hash("a();\nb();\n") and doc.style_hash == csp_hash("p{}\n")


def test_builder_leaves_an_unexpected_page_alone(tmp_path):
    """An index.html that does not link the two files in the usual way is not rewritten."""
    assert build(tmp_path, index="<!doctype html><p>no links</p>") is None
    two = INDEX.replace("</body>", '<script src="app.js"></script></body>')
    assert build(tmp_path, index=two) is None
