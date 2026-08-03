import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from app.core.config import settings
import structlog

logger = structlog.get_logger()

# modelo de embeddings local — corre en CPU, sin costo
_embedding_model = None
_chroma_client = None
_collection = None


def get_embedding_model() -> SentenceTransformer:
    global _embedding_model
    if _embedding_model is None:
        logger.info("loading_embedding_model", model=settings.embedding_model)
        _embedding_model = SentenceTransformer(settings.embedding_model)
        logger.info("embedding_model_loaded")
    return _embedding_model


def get_chroma_client() -> chromadb.PersistentClient:
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(
            path=settings.chroma_persist_path,
            settings=Settings(anonymized_telemetry=False),
        )
    return _chroma_client


def get_collection():
    global _collection
    if _collection is None:
        client = get_chroma_client()
        _collection = client.get_or_create_collection(
            name=settings.chroma_collection_name,
            metadata={"hnsw:space": "cosine"},  # distancia coseno para texto
        )
    return _collection


def embed_text(text: str) -> list[float]:
    """Convierte texto en vector numérico."""
    model = get_embedding_model()
    return model.encode(text, normalize_embeddings=True).tolist()


def embed_job_offer(job_id: int, title: str, company: str, description: str) -> str:
    """
    Guarda una oferta en ChromaDB.
    El texto que se embedea combina título + empresa + descripción (primeros 1000 chars).
    Devuelve el ID del documento en ChromaDB.
    """
    collection = get_collection()
    chroma_id = f"job_{job_id}"

    text = f"{title} {company} {description[:1000]}"
    embedding = embed_text(text)

    # upsert — si ya existe lo actualiza, si no lo crea
    collection.upsert(
        ids=[chroma_id],
        embeddings=[embedding],
        metadatas=[{
            "job_id": job_id,
            "title": title,
            "company": company or "",
        }],
        documents=[text],
    )

    logger.info("job_embedded", job_id=job_id, chroma_id=chroma_id)
    return chroma_id


def search_similar_jobs(
    query_text: str,
    n_results: int = 10,
    exclude_ids: list[int] | None = None,
) -> list[int]:
    """
    Busca ofertas similares al texto del query (perfil del usuario).
    Devuelve lista de job_ids ordenados por relevancia.
    """
    collection = get_collection()

    if collection.count() == 0:
        logger.warning("chroma_collection_empty")
        return []

    embedding = embed_text(query_text)

    results = collection.query(
        query_embeddings=[embedding],
        n_results=min(n_results, collection.count()),
        include=["metadatas", "distances"],
    )

    job_ids = []
    for metadata, distance in zip(
        results["metadatas"][0],
        results["distances"][0],
    ):
        job_id = metadata["job_id"]
        similarity = round(1 - distance, 3)  # coseno: 1=idéntico, 0=diferente

        if exclude_ids and job_id in exclude_ids:
            continue

        logger.info("chroma_result", job_id=job_id, similarity=similarity, title=metadata["title"])
        job_ids.append(job_id)

    return job_ids


def is_duplicate(title: str, company: str, description: str, threshold: float = 0.97) -> bool:
    """
    Detecta si una oferta ya existe en ChromaDB por similitud muy alta.
    threshold 0.97 = 97% similar = duplicado.
    """
    collection = get_collection()

    if collection.count() == 0:
        return False

    text = f"{title} {company} {description[:1000]}"
    embedding = embed_text(text)

    results = collection.query(
        query_embeddings=[embedding],
        n_results=1,
        include=["distances"],
    )

    if results["distances"] and results["distances"][0]:
        similarity = 1 - results["distances"][0][0]
        return similarity >= threshold

    return False