import os
from pathlib import Path
from typing import List

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Optional: language-aware splitting for code (better chunk boundaries)
try:
    from langchain_text_splitters import Language  # type: ignore

    HAVE_LANGUAGE_SPLITTER = True
except Exception:
    HAVE_LANGUAGE_SPLITTER = False


DATA_PATH = Path("data")
DB_PATH = Path("vector_db")

# What we ingest
PDF_EXTS = {".pdf"}
TEXT_EXTS = {
    ".txt",
    ".md",
    ".rst",
    ".log",
    ".csv",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
}
CODE_EXTS = {
    ".py",
    ".java",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".go",
    ".rs",
    ".cpp",
    ".c",
    ".h",
    ".hpp",
    ".cs",
    ".kt",
    ".swift",
    ".rb",
    ".php",
    ".scala",
    ".sql",
    ".sh",
    ".ps1",
}

# Exclude noisy folders (especially when pointing at a repo)
SKIP_DIR_NAMES = {
    ".git",
    ".github",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    "target",
    ".idea",
    ".vscode",
    ".pytest_cache",
    ".mypy_cache",
}


def should_skip_dir(path: Path) -> bool:
    return any(part in SKIP_DIR_NAMES for part in path.parts)


def load_pdfs(root: Path) -> List:
    docs = []
    for p in root.rglob("*"):
        if should_skip_dir(p):
            continue
        if p.is_file() and p.suffix.lower() in PDF_EXTS:
            loader = PyPDFLoader(str(p))
            docs.extend(loader.load())
    return docs


def load_text_and_code(root: Path) -> List:
    docs = []
    for p in root.rglob("*"):
        if should_skip_dir(p):
            continue
        if not p.is_file():
            continue

        ext = p.suffix.lower()
        if ext in TEXT_EXTS or ext in CODE_EXTS:
            # TextLoader returns 1 Document for the whole file
            loader = TextLoader(str(p), encoding="utf-8", autodetect_encoding=True)
            docs.extend(loader.load())
    return docs


def split_documents(docs: List) -> List:
    # Default splitter (good for general text)
    default_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
    )

    if not HAVE_LANGUAGE_SPLITTER:
        return default_splitter.split_documents(docs)

    # If Language is available, do slightly better splitting for .py/.java
    py_splitter = RecursiveCharacterTextSplitter.from_language(
        language=Language.PYTHON,
        chunk_size=1000,
        chunk_overlap=200,
    )
    java_splitter = RecursiveCharacterTextSplitter.from_language(
        language=Language.JAVA,
        chunk_size=1200,
        chunk_overlap=200,
    )

    out = []
    for d in docs:
        src = (d.metadata.get("source") or "").lower()
        if src.endswith(".py"):
            out.extend(py_splitter.split_documents([d]))
        elif src.endswith(".java"):
            out.extend(java_splitter.split_documents([d]))
        else:
            out.extend(default_splitter.split_documents([d]))
    return out


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"DATA_PATH '{DATA_PATH}' not found.")

    print(f"Loading documents from: {DATA_PATH.resolve()}")
    docs = []
    docs.extend(load_pdfs(DATA_PATH))
    docs.extend(load_text_and_code(DATA_PATH))

    if not docs:
        print("No documents found to ingest.")
        return

    print(f"Loaded {len(docs)} raw documents. Splitting...")
    chunks = split_documents(docs)
    print(f"Created {len(chunks)} chunks.")

    print("Creating embeddings + persisting Chroma DB...")
    embedding = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    db = Chroma.from_documents(
        chunks,
        embedding,
        persist_directory=str(DB_PATH),
    )
    db.persist()
    print(f"Embedding complete. DB saved to: {DB_PATH.resolve()}")


if __name__ == "__main__":
    main()