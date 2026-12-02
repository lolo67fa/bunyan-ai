"""Read access to the files generated for one project.

Every file is reached through a fixed table of known names, never through a
path taken from the request. A name that is not in the table, a file that has
not been generated, and a file that resolves outside the project's own folder
all give ``None``.
"""

import base64
import hashlib
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

from backend.storage import project_dir

# Artifact name (as the frontend knows it) -> path inside the project folder.
# test_report.json, project_plan.md and risks.md are listed so they are served
# once the QA and Project Manager agents write them; until then they are absent.
ARTIFACT_PATHS = {
    "requirements.json": "requirements.json",
    "architecture.json": "architecture.json",
    "index.html": "app/index.html",
    "style.css": "app/style.css",
    "app.js": "app/app.js",
    "test_report.json": "test_report.json",
    "preview_check.json": "preview_check.json",           # the preview, rendered as the user sees it
    "project_plan.md": "project_plan.md",
    "risks.md": "risks.md",
    "repair_history.json": "repair_history.json",         # only when the repair loop ran
    "test_report.initial.json": "test_report.initial.json",  # the first QA report, kept when a repair followed
}

# The generated application: the only files the preview serves.
PREVIEW_FILES = ("index.html", "style.css", "app.js")

# A download is refused unless all of these exist.
REQUIRED_FOR_DOWNLOAD = ("requirements.json", "architecture.json", "index.html", "style.css", "app.js")

MEDIA_TYPES = {
    ".json": "application/json; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
}


def media_type(name):
    return MEDIA_TYPES.get(Path(name).suffix, "application/octet-stream")


def artifact_file(project_id, name):
    """Path of a known artifact that exists for this project, else None."""
    relative = ARTIFACT_PATHS.get(name)
    if relative is None:
        return None
    root = project_dir(project_id).resolve()
    path = (root / relative).resolve()
    # A symlink planted in the folder must not lead anywhere else.
    if root not in path.parents or not path.is_file():
        return None
    return path


def preview_file(project_id, filename):
    """Path of one generated application file, else None."""
    if filename not in PREVIEW_FILES:
        return None
    return artifact_file(project_id, filename)


# The generated app is untrusted code served from the backend's own origin, so the
# preview may only use its own code: no requests to this API or to any other host.
# "sandbox" gives the preview an opaque origin even when opened in its own tab: it
# cannot read this site's storage or cookies, script the page around it, or call the
# API as the logged-in user. The app then keeps its records in memory.
_PREVIEW_POLICY = (
    "sandbox allow-scripts allow-forms allow-modals; "
    "default-src 'none'; script-src {origin}{script}; style-src {origin}{style}; img-src {origin} data:; "
    "base-uri 'none'; form-action 'none'"
)


def preview_policy(origin, document=None):
    """The preview's Content-Security-Policy for a server reached at ``origin``.

    A combined preview document (build_preview_document) also allows exactly its one inline
    script and one inline style by their hashes. 'unsafe-inline' is never allowed.
    """
    return _PREVIEW_POLICY.format(
        origin=origin,
        script=f" {document.script_hash}" if document is not None else "",
        style=f" {document.style_hash}" if document is not None else "",
    )


# How the generated index.html links its two files (templates/crud/index.html).
_STYLE_LINK = re.compile(r'<link\s+rel="stylesheet"\s+href="style\.css"\s*/?>')
_SCRIPT_TAG = re.compile(r'<script\s+src="app\.js"\s*>\s*</script>')


@dataclass(frozen=True)
class PreviewDocument:
    """index.html with style.css and app.js inside it, and the CSP hashes that allow them."""
    html: str
    style_hash: str
    script_hash: str


def _csp_hash(text):
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii") + "'"


def _text(path):
    # HTML parsing turns CRLF and CR into LF; hash exactly the text the browser will see.
    text = path.read_text(encoding="utf-8")
    return text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


def build_preview_document(index_path, style_path, script_path):
    """The preview as one self-contained document, or None if index.html is not the usual shape.

    The preview is served with CSP "sandbox", so its document has an opaque origin. A browser then
    sends its requests for style.css and app.js as cross-site requests, without the SameSite=Lax
    guest cookie, and the owner check refuses them: the app would have no style and no script.
    Putting both files inside the one document needs no second request. The code is unchanged
    except that a closing tag inside it is written so that it cannot end the element early.
    """
    html, css, js = _text(index_path), _text(style_path), _text(script_path)
    if len(_STYLE_LINK.findall(html)) != 1 or len(_SCRIPT_TAG.findall(html)) != 1:
        return None
    css = re.sub(r"</(style)", r"<\\/\1", css, flags=re.IGNORECASE)
    js = re.sub(r"</(script)", r"<\\/\1", js, flags=re.IGNORECASE).replace("<!--", "<\\!--")
    html = _STYLE_LINK.sub(lambda _: f"<style>{css}</style>", html, count=1)
    html = _SCRIPT_TAG.sub(lambda _: f"<script>{js}</script>", html, count=1)
    return PreviewDocument(html=html, style_hash=_csp_hash(css), script_hash=_csp_hash(js))


def preview_document(project_id):
    """build_preview_document for one project's generated app, or None if a file is missing."""
    paths = [preview_file(project_id, name) for name in PREVIEW_FILES]
    if any(path is None for path in paths):
        return None
    return build_preview_document(*paths)


def available_artifacts(project_id):
    """Names of the artifacts that exist right now, in table order."""
    return [name for name in ARTIFACT_PATHS if artifact_file(project_id, name) is not None]


def missing_for_download(project_id):
    return [name for name in REQUIRED_FOR_DOWNLOAD if artifact_file(project_id, name) is None]


def build_zip(project_id):
    """ZIP bytes holding every existing known artifact, laid out as on disk.

    Only files from the table are added, so nothing else that may sit in the
    data folder (other projects, state files, temporary files) can get in.
    """
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, relative in ARTIFACT_PATHS.items():
            path = artifact_file(project_id, name)
            if path is not None:
                archive.writestr(relative, path.read_bytes())
    return buffer.getvalue()
