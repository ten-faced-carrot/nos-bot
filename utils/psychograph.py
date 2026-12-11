# please don't bully my code, I'm crying anyways when I look at this.

# A smart person would have googled a tutorial, and not tried to brute-force her way through ML without understanding half of it
import asyncio
import umap
import pandas as pd
from sentence_transformers import SentenceTransformer
import hdbscan
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np
import re
from utils import stopwords
from dataclasses import dataclass
import torch

import joblib
import os


INDEX_PATH = "data/psychograph.joblib"


def save_index_sync(index, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    # Move embeddings from GPU to CPU before saving
    embeddings = index["embeddings"]

    if hasattr(embeddings, "detach"):
        embeddings = embeddings.detach().cpu().numpy()

    index["embeddings"] = embeddings

    # Write to temporary file first
    temp_path = path + ".tmp"

    joblib.dump(index, temp_path, compress=3)

    # Atomic replacement
    os.replace(temp_path, path)


async def save_index(index, path=INDEX_PATH):
    await asyncio.to_thread(
        save_index_sync,
        index,
        path
    )


def load_index_sync(path):
    if not os.path.exists(path):
        return None

    return joblib.load(path)


async def load_index(path=INDEX_PATH):
    return await asyncio.to_thread(
        load_index_sync,
        path
    )

@dataclass
class Vectorizer:
    global_vec: TfidfVectorizer
    tfidf_matrix: object
    games: pd.DataFrame

es = stopwords.stopwords("es")
it = stopwords.stopwords("it")
pt = stopwords.stopwords("pt")
en = stopwords.stopwords("en")
multilingual_stop = list(es | it | pt | en)

def recommend_games(games, embeddings, owned_ids, top_k=20):

    owned_mask = games["id"].isin(owned_ids).to_numpy()

    owned_indices = np.flatnonzero(owned_mask)
    candidate_indices = np.flatnonzero(~owned_mask)

    if len(owned_indices) == 0 or len(candidate_indices) == 0:
        return games.iloc[0:0].copy()

    # Cosine similarity (embeddings are normalized)
    similarities = (
        embeddings[candidate_indices]
        @ embeddings[owned_indices].T
    )

    # Find best matching owned game for each candidate
    best_matches = similarities.argmax(axis=1)

    scores = similarities[
        np.arange(len(similarities)),
        best_matches
    ]

    results = games.iloc[candidate_indices].copy()

    results["similarity"] = scores

    results["matched_game"] = [
        games.iloc[owned_indices[i]]["name"]
        for i in best_matches
    ]

    return (
        results
        .sort_values("similarity", ascending=False)
        .head(top_k)
        .reset_index(drop=True)
    )

def cluster_keywords(texts, n=5):
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(texts)
    scores = matrix.sum(axis=0).A1
    words = vectorizer.get_feature_names_out()
    best = scores.argsort()[::-1][:n]
    return [words[i] for i in best]

def fit_vectorizer(summaries):
    """Fits the vectorizer on game summaries"""

    vectorizer = TfidfVectorizer(
        stop_words=None,
        max_df=0.7,
        ngram_range=(1, 2),
        min_df=2
    )

    matrix = vectorizer.fit_transform(summaries)

    return vectorizer, matrix


async def build_vectorizer(db_entries):

    # Prepare game data
    df = pd.DataFrame(
        db_entries,
        columns=["id", "name", "genre", "summary"]
    )

    df["summary"] = df["summary"].fillna("")
    df["genre"] = df["genre"].fillna("")

    # Aggregate genres without losing game identity
    games = (
        df.groupby(["id", "name", "summary"], as_index=False)
        .agg({
            "genre": lambda x: sorted(set(
                g.strip() for g in x if g.strip()
            ))
        })
    )

    # Build semantic text representation
    games["text"] = games.apply(
        lambda row: (
            f"Game: {row['name']}. "
            f"Genres: {', '.join(row['genre'])}. "
            f"Summary: {row['summary']}"
        ),
        axis=1
    )

    # Only use non-empty summaries for TF-IDF
    summaries = [
        s.strip()
        for s in games["summary"]
        if len(s.strip()) >= 3
    ]

    if len(summaries) < 2:
        return Vectorizer(
            global_vec=None,
            tfidf_matrix=None,
            games=games
        )

    # Run CPU-heavy fitting outside the event loop
    global_vec, matrix = await asyncio.to_thread(
        fit_vectorizer,
        summaries
    )

    return Vectorizer(
        global_vec=global_vec,
        tfidf_matrix=matrix,
        games=games
    )

# per-cluster: score words by (cluster mean tfidf) / (global mean tfidf)
def cluster_keywords_c(cluster_texts, global_vec, main, n=6):
    X = global_vec.transform(cluster_texts)
    cluster_mean = np.asarray(X.mean(axis=0)).ravel()
    global_mean = np.asarray(
        global_vec.transform(main["body"].tolist()).mean(axis=0)
    ).ravel()
    scores = cluster_mean / (global_mean + 1e-6)
    words = global_vec.get_feature_names_out()
    return [words[i] for i in scores.argsort()[::-1][:n]]

async def load_embedding_model():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = await asyncio.to_thread(
        SentenceTransformer,
        "paraphrase-multilingual-MiniLM-L12-v2",
        device=device
    )
    print(f"Embedding model running on {device}")
    return model


# short-bucket by regex
SHORT_RULES = {
    "contact_request": r"^(dm|pm|yo+|link|manda|pasalo|info)\b",
    "affirmation":     r"^(yo|si|sí|yes|quiero|me)\b",
}
def bucket_short(s):
    s = (s or "").lower().strip()
    for label, pat in SHORT_RULES.items():
        if re.match(pat, s):
            return label
    return "other_short"
def encode_games(model, texts):
    return model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=True,
        batch_size=64
    )


async def build_embeddings(model, games):

    texts = games["text"].tolist()

    return await asyncio.to_thread(
        lambda: model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_tensor=True,
            show_progress_bar=True,
            batch_size=64
        )

    )


def fit_clusters(embeddings):

    if len(embeddings) < 20:
        return np.full(len(embeddings), -1)
    print("UMapping....")
    reducer = umap.UMAP(
        n_neighbors=min(15, len(embeddings) - 1),
        n_components=5,
        min_dist=0.0,
        metric="cosine",
        random_state=42
    )
    print("Reducing...")

    reduced = reducer.fit_transform(embeddings)
    print("HDBSCAN Running")
    clusterer = hdbscan.HDBSCAN(
        min_cluster_size=5,
        min_samples=2,
        metric="euclidean",
        cluster_selection_method="eom",
        prediction_data=True
    )

    labels =  clusterer.fit_predict(reduced)
    return reducer, clusterer, labels


async def cluster_embeddings(embeddings):

    return await asyncio.to_thread(
        fit_clusters,
        embeddings
    )

async def build_game_index(db_entries, model):

    print("Building vectorizer...")

    vectorizer_data = await build_vectorizer(db_entries)

    print("Building embeddings...")

    embeddings = await build_embeddings(
        model,
        vectorizer_data.games
    )
    embeddings_cpu = embeddings.detach().cpu().numpy()

    print("Clustering games...")


    reducer, clusterer, labels = await asyncio.to_thread(
        fit_clusters,
        embeddings.detach().cpu().numpy()
    )

    vectorizer_data.games["cluster"] = labels
    print("Returning Data")
    return {
        "games": vectorizer_data.games,
        "embeddings": embeddings,
        "reducer": reducer,
        "clusterer": clusterer,
        "vectorizer": vectorizer_data.global_vec,
        "tfidf_matrix": vectorizer_data.tfidf_matrix
    }
