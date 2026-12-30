"""Les valeurs sensibles sont assemblées à l'exécution : ce fichier est lui-même scanné."""

import subprocess

import check_confidential as check
import pytest

SAMPLES = {
    "private-ip": "serveur 192.168." + "1.20",
    "internal-host": "http://nas" + ".lan/partage",
    "home-path": "/Users/" + "alice/modele.step",
    "email": "alice" + "@domaine.fr",
    "phone": "06 12 " + "34 56 78",
    "address": "12 rue " + "des Lilas",
    "secret": "ghp_" + "a" * 36,
}


@pytest.mark.parametrize("rule", SAMPLES)
def test_each_rule_reports_its_sample(rule):
    assert rule in check.rules_hit(SAMPLES[rule], [])


@pytest.mark.parametrize(
    "line",
    [
        "Co-Authored-By: Claude <noreply@anthropic.com>",
        ".claude/settings.local.json",
        '<line x1="8.660536" y1="38.495886" x2="0.0612345678" />',
        "uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1",
        "Poser les 2 vis en place.",
    ],
)
def test_ordinary_lines_pass(line):
    assert check.rules_hit(line, []) == []


def test_private_terms_are_matched_without_being_printed(tmp_path):
    (tmp_path / "a.md").write_text("chez MARTIN\n")
    found = check.scan_files(tmp_path, ["a.md"], ["martin"])
    assert found == ["a.md:1: private-term"]


def test_a_line_added_then_removed_is_still_reported(tmp_path):
    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(["git", *identity, *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "base")
    git("tag", "base")
    (tmp_path / "a.txt").write_text(SAMPLES["private-ip"] + "\n")
    git("add", "a.txt")
    git("commit", "-q", "-m", "add")
    git("rm", "-q", "a.txt")
    git("commit", "-q", "-m", "remove")
    found = check.scan_commits(tmp_path, "base..HEAD", [])
    assert len(found) == 1 and found[0].endswith("private-ip")


def test_the_repository_is_clean():
    assert check.scan_files(check.ROOT, check.tracked(check.ROOT), []) == []
