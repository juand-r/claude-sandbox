"""Word-to-class maps for the hierarchical head (Experiment 2, docs/EXP2_plan.md).

freq_classes      classes of roughly equal unigram mass, frequent words first (frequency binning).
kmeans_classes    spherical k-means on a set of word vectors (e.g. the embeddings of a trained model).
nearest_classes   each word goes to the class whose vector is nearest by cosine (the dynamic partition).
"""
import torch
import torch.nn.functional as F

KMEANS_ITERS = 30


def freq_classes(counts, n_classes):
    """Sort words by count (descending); word w goes to class floor(n_classes * mass of words before w).

    Very frequent words can take a class each, and some class indices may stay empty; the
    hierarchical head gives empty classes no probability.
    """
    order = torch.argsort(counts.double(), descending=True, stable=True)
    p = counts.double()[order] / counts.sum()
    before = torch.cumsum(p, 0) - p
    cls = torch.clamp((before * n_classes).floor().long(), max=n_classes - 1)
    class_of = torch.empty_like(cls)
    class_of[order] = cls
    return class_of


def nearest_classes(word_vecs, class_vecs):
    """Index of the nearest class vector (cosine) for each word vector."""
    return (F.normalize(word_vecs, dim=-1) @ F.normalize(class_vecs, dim=-1).T).argmax(-1)


def kmeans_classes(word_vecs, n_classes, seed=0, iters=KMEANS_ITERS):
    """Spherical k-means. Returns (class_of, centroids). Empty clusters keep their previous centroid."""
    x = F.normalize(word_vecs.float(), dim=-1)
    g = torch.Generator().manual_seed(seed)
    cent = x[torch.randperm(len(x), generator=g)[:n_classes]].clone()
    for _ in range(iters):
        assign = (x @ cent.T).argmax(-1)
        sums = torch.zeros_like(cent).index_add_(0, assign, x)
        nonempty = torch.bincount(assign, minlength=n_classes) > 0
        cent[nonempty] = F.normalize(sums[nonempty], dim=-1)
    return (x @ cent.T).argmax(-1), cent
