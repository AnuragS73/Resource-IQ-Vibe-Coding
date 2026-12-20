"""Local, version-pinned Sentence Transformers embeddings."""

from __future__ import annotations

import importlib.metadata
import math
import re
import unicodedata
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Protocol

from sentence_transformers import SentenceTransformer

from resourceiq.settings import ResourceIQSettings

APPROVED_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
EXPECTED_DIMENSION = 384
MAX_SEQUENCE_LENGTH = 256
NORMALIZATION_TOLERANCE = 1e-4
EMBEDDING_BATCH_SIZE = 64
MODEL_REVISION = re.compile(r"[0-9a-f]{40}\Z")


class EmbeddingError(ValueError):
    """The configured local embedding model cannot meet the approved contract."""


class Tokenizer(Protocol):
    is_fast: bool
    model_max_length: int
    do_lower_case: bool

    def encode(
        self,
        text: str,
        *,
        add_special_tokens: bool = True,
        truncation: bool = False,
    ) -> Sequence[int]: ...


class Encoder(Protocol):
    tokenizer: Tokenizer
    max_seq_length: int

    def get_embedding_dimension(self) -> int | None: ...

    def encode(
        self,
        inputs: Sequence[str],
        *,
        batch_size: int,
        convert_to_numpy: bool,
        normalize_embeddings: bool,
        precision: str,
        show_progress_bar: bool,
    ) -> object: ...


@dataclass(frozen=True, slots=True)
class EmbeddingConfig:
    model_id: str
    revision: str
    device: str
    dimension: int
    max_sequence_length: int
    tokenizer_class: str
    tokenizer_is_fast: bool
    tokenizer_do_lower_case: bool
    text_normalization: str
    add_special_tokens: bool
    normalize_embeddings: bool
    precision: str
    metric: str
    sentence_transformers_version: str
    transformers_version: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class EmbeddingAdapter:
    """Encode document and query text with one local, deterministic model."""

    def __init__(
        self,
        settings: ResourceIQSettings | None = None,
        *,
        encoder: Encoder | None = None,
    ) -> None:
        settings = settings or ResourceIQSettings()
        model_id = settings.hf_embedding_model_id
        revision = settings.hf_embedding_revision
        if model_id != APPROVED_MODEL_ID:
            raise EmbeddingError("Only the approved local embedding model is supported.")
        if not isinstance(revision, str) or not MODEL_REVISION.fullmatch(revision):
            raise EmbeddingError("An immutable approved embedding revision is required.")

        if encoder is None:
            try:
                encoder = SentenceTransformer(
                    model_id,
                    revision=revision,
                    local_files_only=True,
                    trust_remote_code=False,
                    device="cpu",
                )
            except (OSError, RuntimeError, ValueError) as error:
                raise EmbeddingError(
                    "The approved embedding model is not available in the local cache."
                ) from error

        tokenizer = encoder.tokenizer
        dimension = encoder.get_embedding_dimension()
        if (
            dimension != EXPECTED_DIMENSION
            or encoder.max_seq_length != MAX_SEQUENCE_LENGTH
            or not tokenizer.is_fast
            or tokenizer.model_max_length < MAX_SEQUENCE_LENGTH
            or tokenizer.do_lower_case is not True
        ):
            raise EmbeddingError(
                "The local model dimension, tokenizer, or sequence limit is not approved."
            )

        self._encoder = encoder
        self.tokenizer = tokenizer
        self.config = EmbeddingConfig(
            model_id=model_id,
            revision=revision,
            device="cpu",
            dimension=dimension,
            max_sequence_length=MAX_SEQUENCE_LENGTH,
            tokenizer_class=type(tokenizer).__name__,
            tokenizer_is_fast=tokenizer.is_fast,
            tokenizer_do_lower_case=tokenizer.do_lower_case,
            text_normalization="NFC",
            add_special_tokens=True,
            normalize_embeddings=True,
            precision="float32",
            metric="cosine",
            sentence_transformers_version=importlib.metadata.version(
                "sentence-transformers"
            ),
            transformers_version=importlib.metadata.version("transformers"),
        )

    def embed_texts(
        self, texts: Sequence[str]
    ) -> tuple[tuple[float, ...], ...]:
        """Return finite, normalized 384-dimensional vectors without truncation."""
        if isinstance(texts, (str, bytes)) or not texts:
            raise EmbeddingError("Embedding input must contain one or more text strings.")

        normalized_texts: list[str] = []
        for text in texts:
            if not isinstance(text, str) or not text.strip():
                raise EmbeddingError("Embedding input contains empty or invalid text.")
            normalized = unicodedata.normalize("NFC", text)
            try:
                token_count = len(
                    self.tokenizer.encode(
                        normalized,
                        add_special_tokens=True,
                        truncation=False,
                    )
                )
            except (TypeError, ValueError) as error:
                raise EmbeddingError(
                    "The approved tokenizer could not count input tokens."
                ) from error
            if token_count > self.config.max_sequence_length:
                raise EmbeddingError(
                    "Embedding input exceeds the approved 256-token limit; truncation is disabled."
                )
            normalized_texts.append(normalized)

        try:
            encoded = self._encoder.encode(
                normalized_texts,
                batch_size=EMBEDDING_BATCH_SIZE,
                convert_to_numpy=True,
                normalize_embeddings=True,
                precision="float32",
                show_progress_bar=False,
            )
        except (OSError, RuntimeError, TypeError, ValueError) as error:
            raise EmbeddingError("Local embedding generation failed.") from error

        shape = getattr(encoded, "shape", None)
        if shape != (len(normalized_texts), EXPECTED_DIMENSION):
            raise EmbeddingError("The embedding model returned an invalid vector shape.")
        to_list = getattr(encoded, "tolist", None)
        rows = to_list() if callable(to_list) else encoded
        if not isinstance(rows, list) or len(rows) != len(normalized_texts):
            raise EmbeddingError("The embedding model returned malformed vectors.")

        vectors: list[tuple[float, ...]] = []
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) != EXPECTED_DIMENSION:
                raise EmbeddingError("The embedding model returned an invalid vector dimension.")
            vector: list[float] = []
            for value in row:
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise EmbeddingError("The embedding model returned a non-numeric value.")
                number = float(value)
                if not math.isfinite(number):
                    raise EmbeddingError("The embedding model returned a non-finite value.")
                vector.append(number)
            norm = math.sqrt(sum(value * value for value in vector))
            if abs(norm - 1.0) > NORMALIZATION_TOLERANCE:
                raise EmbeddingError("The embedding model returned a non-normalized vector.")
            vectors.append(tuple(vector))

        return tuple(vectors)
