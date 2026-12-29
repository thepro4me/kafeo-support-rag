from kafeo.chunking import chunk_markdown, load_docs

DOC = """# Livraison Kafeo

## Délais
- Standard : 2 à 4 jours.

## Colis abîmé
Signaler sous 3 jours.
"""


def test_one_chunk_per_section_with_document_title():
    chunks = chunk_markdown(DOC, "livraison.md")
    assert [c["section"] for c in chunks] == ["Délais", "Colis abîmé"]
    assert chunks[1] == {
        "source": "livraison.md",
        "section": "Colis abîmé",
        "content": "Livraison Kafeo > Colis abîmé\nSignaler sous 3 jours.",
    }


def test_document_without_sections_is_one_chunk():
    chunks = chunk_markdown("# CGV\n\n1. Vendeur.\n2. Prix.\n", "cgv.md")
    assert [c["content"] for c in chunks] == ["CGV\n1. Vendeur.\n2. Prix."]


def test_text_before_first_section_is_kept():
    chunks = chunk_markdown("# T\n\nIntro.\n\n## S\nx\n", "t.md")
    assert [c["content"] for c in chunks] == ["T\nIntro.", "T > S\nx"]


def test_load_docs_never_reads_outside_the_docs_folder(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "docs" / "a.md").write_text("# A\nbon", encoding="utf-8")
    (tmp_path / "tests" / "mails.md").write_text("# M\nsecret", encoding="utf-8")
    (tmp_path / "docs" / "lien.md").symlink_to(tmp_path / "tests" / "mails.md")
    assert [c["source"] for c in load_docs(tmp_path / "docs")] == ["a.md"]
