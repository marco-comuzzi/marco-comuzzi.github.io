"""Dec 2026 dark redesign preservation check.

Run from the repository root: python3 _tests/check_redesign.py [baseline-ref]
(default baseline: master, i.e. the live site before the redesign).

Every original content line, page front matter and link must survive, except
for the explicitly listed changes requested by Marco on 2 Dec 2026
(including the follow-up typo fixes, talk line breaks, and two editor roles).
"""
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys

baseline = sys.argv[1] if len(sys.argv) > 1 else "master"
FACULTY = "https://ie.unist.ac.kr/ie/people/people.do"

def original(path):
    return subprocess.check_output(["git", "show", f"{baseline}:{path}"], text=True)

def content_lines(source):
    lines = []
    for line in source.split("---", 2)[2].splitlines():
        line = line.strip()
        if not line or line.startswith("<"):
            continue
        lines.append(" ".join(re.sub(r"^#+\s*|\s*#+$", "", line).split()))
    return Counter(lines)

links = lambda s: Counter(re.findall(r"\]\(([^)]+)\)|href=\"([^\"]+)\"", s))

# Approved content edits: (old line or None, new line)
PUB_EDITS = [
    ('ACM Transactions on Intelligent Systems and Technology, 17(5), n.100 pp. 1-23.', '[DOI](https://doi.org/10.1145/3810944)'),
    ('ACM Journal on Data and Information Quality, 17(2), Article 6.', '[DOI](https://doi.org/10.1145/3743144)'),
    ('Proc. 23rd Int. Conf. on Business Process Management (BPM), pp. 505-522.', '[DOI](https://doi.org/10.1007/978-3-032-02867-9_30)'),
]
PUB_ADDITIONS = {
    "2026": "I-DiDD: A Tool for the Incremental Discovery of Data-Aware Declare Models",
    "2025": "Towards Conversational Actionability in AI-Augmented Business Process Management Systems",
    "2024": "Process mining: from descriptive to predictive and prescriptive data-driven analysis",
}
HOME_ADDITIONS = [
    "I am also the Chair of the Steering Committee of the [Asia-Pacific Process Intelligence (APPI) Network](https://appinetwork.org).",
    "* **December 2026** The [ASPAI 2027](https://aspaiconference.org/2027) Call for Papers has been published. I am one of the PC Chairs.",
    "* **December 2026** I will be attending [ICPM 2027](https://icpmconference.org/2027/) in Italy in February 2027. See you there!",
]
HOME_REMOVALS = ["* TBA", "* TBA"]  # placeholders replaced by the two news items

# Typo fixes approved 2 Dec 2026 (exact substring replacements applied to the baseline).
TYPO_FIXES = {
    "_pages/about.md": [
        ("blockchcain", "blockchain"),
    ],
    "_pages/teaching.md": [
        ("logistic regeression", "logistic regression"),
        ("conformanc checking", "conformance checking"),
        ("predcitive process", "predictive process"),
        ("## Predctive Process Monitoring", "## Predictive Process Monitoring"),
        ("and anomlay detection", "and anomaly detection"),
    ],
    "_pages/cv.md": [
        ("University of Lichtenstein, Vaduz, Lichtenstein",
         "University of Liechtenstein, Vaduz, Liechtenstein"),
        ("Science and Technology(UNIST)", "Science and Technology (UNIST)"),
    ],
}

EDITED_VOLUMES = [
    "Edited volumes",
    "C. Cappiello, **M. Comuzzi**, M. Mecella, P. Plebani, and M. Vitali (Eds.) (2026) Retrospective and Prospective Views on Information Systems Engineering: Contributions in Honor of Barbara Pernici on the Occasion of Her Retirement. Springer Nature Switzerland. [DOI](https://doi.org/10.1007/978-3-032-19578-4)",
    "**M. Comuzzi**, D. Grigori, M. Sellami, and Z. Zhou (Eds.) (2025) Cooperative Information Systems: 30th International Conference, CoopIS 2024, Porto, Portugal, November 19–21, 2024, Proceedings. Lecture Notes in Computer Science, vol. 15506, Springer Nature Switzerland. [DOI](https://doi.org/10.1007/978-3-031-81375-7)",
]

for path in ["_pages/about.md", "_pages/publications.md", "_pages/teaching.md", "_pages/cv.md", "_pages/talks.md"]:
    old, new = original(path), Path(path).read_text()
    assert old.split("---", 2)[1] == new.split("---", 2)[1], f"Front matter changed: {path}"
    for before, after in TYPO_FIXES.get(path, []):
        assert before in old, f"Baseline typo not found in {path}: {before}"
        assert after in new, f"Typo fix missing in {path}: {after}"
        assert before not in new, f"Typo still present in {path}: {before}"
        old = old.replace(before, after)
    # Talk entries: <br> tags only, to keep title/date/venue on separate lines.
    if path == "_pages/talks.md":
        old = old.replace("<br>", "")
        new = new.replace("<br>", "")
    old_lines, new_lines = content_lines(old), content_lines(new)
    if path == "_pages/about.md":
        for line in HOME_REMOVALS:
            old_lines[line] -= 1
        for line in HOME_ADDITIONS:
            assert new_lines[line] == 1, f"Missing home addition: {line}"
            new_lines[line] -= 1
        assert f'<a href="{FACULTY}">UNIST faculty profile</a>' in new
        assert "mountain.jpeg" not in new
    if path == "_pages/publications.md":
        for anchor, doi in PUB_EDITS:
            [old_line] = [l for l in old_lines if l.endswith(anchor)]
            new_line = f"{old_line} {doi}"
            assert new_lines[new_line] == 1, f"Approved DOI edit missing: {doi}"
            old_lines[old_line] -= 1
            old_lines[new_line] += 1
        for year, title in PUB_ADDITIONS.items():
            [added] = [l for l in new_lines if title in l]
            section = re.findall(r"^### (\d{4})$", new[: new.index(title)], re.M)[-1]
            assert section == year, f"{title} placed under {section}, expected {year}"
            new_lines[added] -= 1
        assert "## Edited volumes" in Path(path).read_text()
        assert 'href="#edited-volumes"' in Path(path).read_text()
        for line in EDITED_VOLUMES:
            assert new_lines[line] == 1, f"Missing edited-volume line: {line}"
            new_lines[line] -= 1
    old_lines, new_lines = +old_lines, +new_lines
    assert old_lines == new_lines, f"Unexpected wording change in {path}: lost={old_lines - new_lines} added={new_lines - old_lines}"
    assert not links(old) - links(new) - Counter({("/images/mountain.jpeg", ""): 1}), f"Links lost in {path}"
    print("PASS preserved wording, front matter and links:", path)

config = Path("_config.yml").read_text()
assert "marco-avatar.jpg" in config and "marco-new.JPG" not in config
assert f'unist_profile    : "{FACULTY}"' in config
for img in ["marco-portrait.jpg", "marco-avatar.jpg", "unist-campus-aerial.jpg", "unist-campus-lake.jpg", "unist-campus-autumn.jpg"]:
    assert Path("images", img).stat().st_size < 700_000, f"{img} not web-compressed"
assert not Path("images/mountain.jpeg").exists() and not Path("images/marco-new.JPG").exists()
assert "author.unist_profile" in Path("_includes/author-profile.html").read_text()
assert 'replace: " at ", "@"' in Path("_includes/author-profile.html").read_text()
assert 'aria-label="Toggle navigation"' in Path("_includes/masthead.html").read_text()
assert 'href="#main"' in Path("_layouts/default.html").read_text()
for layout in ("single", "archive"):
    assert 'id="main" role="main" tabindex="-1"' in Path(f"_layouts/{layout}.html").read_text()
print("PASS photos, faculty profile link, skip target and navigation hooks")
