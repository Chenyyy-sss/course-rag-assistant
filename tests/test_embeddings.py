import math

from app.core.embeddings import HashEmbeddingProvider


def test_hash_embedding_is_deterministic_and_normalized() -> None:
    provider = HashEmbeddingProvider(dimensions=64)

    first = provider.embed_query("机器学习模型评估")
    second = provider.embed_query("机器学习模型评估")

    assert first == second
    assert math.isclose(sum(value * value for value in first), 1.0, rel_tol=1e-6)


def test_related_chinese_text_has_higher_dot_product() -> None:
    provider = HashEmbeddingProvider(dimensions=256)
    query = provider.embed_query("课程考核成绩")
    related = provider.embed_query("课程成绩考核方式")
    unrelated = provider.embed_query("神经网络图像识别")

    related_score = sum(a * b for a, b in zip(query, related))
    unrelated_score = sum(a * b for a, b in zip(query, unrelated))

    assert related_score > unrelated_score

