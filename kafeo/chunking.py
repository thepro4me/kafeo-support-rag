"""Découpage des documents : un morceau par titre « ## »."""
from pathlib import Path


def chunk_markdown(text, source):
    title, section, lines, chunks = source, "", [], []

    def close():
        body = "\n".join(lines).strip()
        if body:
            head = f"{title} > {section}" if section else title
            chunks.append({"source": source, "section": section, "content": f"{head}\n{body}"})
        lines.clear()

    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            close()
            section = line[3:].strip()
        else:
            lines.append(line)
    close()
    return chunks


def load_docs(folder):
    """Lit les .md du dossier, et rien d'autre (un lien vers tests/ est ignoré)."""
    root = Path(folder).resolve()
    chunks = []
    for path in sorted(root.glob("*.md")):
        if path.resolve().parent == root:
            chunks += chunk_markdown(path.read_text(encoding="utf-8"), path.name)
    return chunks
