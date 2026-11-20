"""Stage-stratified ligand-receptor signaling scoring on in-memory expression data.

This module implements a data-free, CellChat-style ligand-receptor (LR)
scoring utility. Given a cells-by-genes expression matrix and per-cell
context labels (for example the mapped-state labels produced by the
companion repository's state-mapping pipeline), it scores every
sender-context -> receiver-context -> LR-pair combination and optionally
assigns empirical p-values by label permutation. Scores can be computed
within one stratum or independently per progression stage.

Design notes:
    * The score follows the classic saturating communication model: each
      partner contributes a Hill term ``x / (km + x)`` on its mean
      expression, and multi-subunit receptors or ligands are summarized by
      the geometric mean of their subunit means before the Hill transform.
      An edge is strong only when the sender truly expresses the ligand and
      the receiver truly expresses every receptor subunit.
    * The utility is purely in-memory and deterministic. The only
      randomness is the label permutation used for empirical p-values,
      which is fully controlled by ``seed``.
    * Nothing here performs an empirical analysis. The module exists so the
      planned stage-resolved network construction can be developed and
      reviewed on synthetic inputs, per the repository's planning-stage
      scope.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Hashable, Sequence

import numpy as np

# Version of the curated LR-pair table shipped in ``data/lr_pairs.csv``.
# The loader refuses tables whose version differs, so the code and the
# curated input can never silently drift apart.
LR_TABLE_VERSION = "1.0"

# Default Hill half-saturation constant: expression at this level yields a
# half-maximal contribution to the communication score.
DEFAULT_KM = 0.5

_DEFAULT_TABLE_PATH = Path(__file__).resolve().parent.parent / "data" / "lr_pairs.csv"
_SUBUNIT_JOIN = "+"
_SYMBOL_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9.\-]*$")
_REQUIRED_COLUMNS = ("pair_id", "ligand", "receptor", "source", "table_version")


@dataclass(frozen=True)
class LRPair:
    """One curated ligand-receptor pair, possibly with multi-subunit sides.

    Attributes:
        pair_id: Stable identifier from the curated table (e.g. ``LR001``).
        ligand: Tuple of ligand gene symbols; more than one entry models a
            ligand complex.
        receptor: Tuple of receptor gene symbols; more than one entry
            models a receptor complex whose subunits must all be expressed.
        source: Free-text curation provenance recorded in the table.
    """

    pair_id: str
    ligand: tuple
    receptor: tuple
    source: str

    def __post_init__(self):
        """Validate the pair so malformed curations fail fast at construction.

        Raises:
            ValueError: If the identifier or source is empty, or either side
                has no subunits or contains an empty/invalid gene symbol.
        """
        if not isinstance(self.pair_id, str) or not self.pair_id.strip():
            raise ValueError("LRPair.pair_id must be a non-empty string")
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("LRPair.source must be a non-empty string")
        for side_name, side in (("ligand", self.ligand), ("receptor", self.receptor)):
            subunits = tuple(side)
            if len(subunits) == 0:
                raise ValueError(f"LRPair.{side_name} must list at least one subunit")
            for symbol in subunits:
                if not isinstance(symbol, str) or not _SYMBOL_PATTERN.match(symbol):
                    raise ValueError(
                        f"invalid {side_name} subunit symbol {symbol!r}: expected "
                        "an upper-case gene symbol"
                    )
        # Normalize to plain tuples of stripped symbols so equality and
        # hashing are insensitive to caller-supplied list/tuple variants.
        object.__setattr__(self, "ligand", tuple(s.strip() for s in self.ligand))
        object.__setattr__(self, "receptor", tuple(s.strip() for s in self.receptor))

    @property
    def ligand_symbol(self) -> str:
        """str: Ligand subunits joined into one display symbol (``A+B``)."""
        return _SUBUNIT_JOIN.join(self.ligand)

    @property
    def receptor_symbol(self) -> str:
        """str: Receptor subunits joined into one display symbol (``A+B``)."""
        return _SUBUNIT_JOIN.join(self.receptor)

    def as_dict(self) -> dict:
        """Represent the pair as a plain dictionary.

        Returns:
            dict: Keys ``pair_id``, ``ligand``, ``receptor`` (display
            symbols) and ``source``.
        """
        return {
            "pair_id": self.pair_id,
            "ligand": self.ligand_symbol,
            "receptor": self.receptor_symbol,
            "source": self.source,
        }


@dataclass(frozen=True)
class SignalingEdge:
    """One scored sender -> receiver signaling edge for one LR pair.

    Attributes:
        sender: Sender context label, taken verbatim from the input labels.
        receiver: Receiver context label, taken verbatim from the input labels.
        pair_id: Identifier of the scored LR pair.
        ligand: Display symbol of the ligand side (subunits joined).
        receptor: Display symbol of the receptor side (subunits joined).
        score: Communication score in ``[0, 1)``; larger means stronger
            joint ligand/receptor expression evidence.
        p_value: Empirical label-permutation p-value, or ``None`` when
            permutation testing was disabled.
    """

    sender: str
    receiver: str
    pair_id: str
    ligand: str
    receptor: str
    score: float
    p_value: float | None

    def as_dict(self) -> dict:
        """Represent the edge as a plain dictionary.

        Returns:
            dict: Keys matching the dataclass fields, convenient for building
            tables or serializing results downstream.
        """
        return {
            "sender": self.sender,
            "receiver": self.receiver,
            "pair_id": self.pair_id,
            "ligand": self.ligand,
            "receptor": self.receptor,
            "score": self.score,
            "p_value": self.p_value,
        }


def load_lr_pairs(path=None) -> tuple:
    """Load the curated, versioned ligand-receptor pair table.

    Args:
        path: Optional explicit path to a CSV table. When ``None`` the
            repository-versioned table at ``data/lr_pairs.csv`` is used.

    Returns:
        tuple[LRPair, ...]: The curated pairs in file order.

    Raises:
        FileNotFoundError: If the table file does not exist.
        ValueError: If required columns are missing, the table is empty, a
            row is malformed, pair identifiers repeat, a gene symbol is
            invalid, or the table version does not match
            ``LR_TABLE_VERSION``.
    """
    table_path = Path(path) if path is not None else _DEFAULT_TABLE_PATH
    if not table_path.is_file():
        raise FileNotFoundError(f"LR-pair table not found: {table_path}")

    with table_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = tuple(reader.fieldnames or ())
        missing = [c for c in _REQUIRED_COLUMNS if c not in fieldnames]
        if missing:
            raise ValueError(
                f"LR-pair table {table_path} is missing required columns: {missing}"
            )
        rows = list(reader)

    if not rows:
        raise ValueError(f"LR-pair table {table_path} contains no pairs")

    pairs = []
    seen_ids = set()
    for line_number, row in enumerate(rows, start=2):  # header is line 1
        pair_id = (row.get("pair_id") or "").strip()
        if not pair_id:
            raise ValueError(f"empty pair_id at {table_path} line {line_number}")
        if pair_id in seen_ids:
            raise ValueError(f"duplicate pair_id {pair_id!r} at line {line_number}")
        seen_ids.add(pair_id)

        version = (row.get("table_version") or "").strip()
        if version != LR_TABLE_VERSION:
            raise ValueError(
                f"LR-pair table version {version!r} at line {line_number} does not "
                f"match the version expected by this code ({LR_TABLE_VERSION!r})"
            )

        source = (row.get("source") or "").strip()
        # Complexes are stored as ``A+B``; split into per-subunit tuples.
        ligand = tuple(s.strip() for s in (row.get("ligand") or "").split(_SUBUNIT_JOIN))
        receptor = tuple(s.strip() for s in (row.get("receptor") or "").split(_SUBUNIT_JOIN))
        try:
            pairs.append(LRPair(pair_id=pair_id, ligand=ligand, receptor=receptor, source=source))
        except ValueError as exc:
            raise ValueError(f"malformed row at {table_path} line {line_number}: {exc}") from exc

    return tuple(pairs)


def score_signaling_network(expression, genes, labels, lr_pairs=None, *,
                            km=DEFAULT_KM, n_permutations=0, seed=0,
                            min_cells=2) -> list:
    """Score every sender -> receiver LR edge within one stratum.

    Args:
        expression: Array-like cells-by-genes matrix of non-negative,
            finite expression values, shape ``(n_cells, n_genes)``.
        genes: Sequence of ``n_genes`` unique, non-empty gene symbols.
        labels: Per-cell context labels of length ``n_cells``. Labels are
            used verbatim as sender/receiver contexts, so the mapped-state
            labels produced by the companion repository's state mapping can
            be passed directly. Any non-empty strings are accepted.
        lr_pairs: Sequence of :class:`LRPair` to score. When ``None``, the
            curated repository table is loaded via :func:`load_lr_pairs`.
            Pairs whose genes are absent from ``genes`` are skipped, so
            callers may pass gene panels that cover only part of the table.
        km: Hill half-saturation constant; must be a positive finite float.
        n_permutations: Number of context-label permutations used to build
            the empirical null distribution of every edge score. ``0``
            disables p-values (``p_value`` is then ``None``).
        seed: Integer seed fully determining the permutations.
        min_cells: Contexts with fewer cells than this are excluded (with
            their cells) before scoring and permutation.

    Returns:
        list[SignalingEdge]: One edge per (sender, receiver, usable pair)
        combination over retained contexts, including autocrine
        (sender == receiver) edges, sorted by descending ``score`` with
        ties broken by ``(sender, receiver, pair_id)`` ascending.

    Raises:
        ValueError: On invalid matrix shape, non-finite or negative
            expression values, gene/label length mismatches, duplicate or
            empty gene symbols, empty labels, or invalid ``km``,
            ``n_permutations``, ``seed`` or ``min_cells`` values.
        TypeError: If ``lr_pairs`` contains objects that are not
            :class:`LRPair` instances.
        FileNotFoundError: If ``lr_pairs`` is ``None`` and the default
            curated table is missing.
    """
    expr = _as_expression_matrix(expression)
    gene_symbols = _validate_genes(genes, expr.shape[1])
    context_labels = _validate_labels(labels, expr.shape[0], name="labels")
    pairs = _resolve_pairs(lr_pairs)
    km = _validate_km(km)
    n_permutations = _validate_int("n_permutations", n_permutations, minimum=0)
    seed = _validate_int("seed", seed, minimum=0)
    min_cells = _validate_int("min_cells", min_cells, minimum=1)

    # Stable context order: sorted unique labels, small contexts dropped.
    contexts, memberships, kept = _context_structure(context_labels, min_cells)
    if len(contexts) == 0:
        return []
    expr = expr[kept]

    gene_index = {symbol: i for i, symbol in enumerate(gene_symbols)}
    usable = [p for p in pairs
              if all(s in gene_index for s in p.ligand + p.receptor)]
    if not usable:
        return []

    observed = _score_all(_context_means(expr, memberships, len(contexts)),
                          gene_index, usable, km)

    p_values = None
    if n_permutations > 0:
        rng = np.random.default_rng(seed)
        exceedances = np.zeros_like(observed)
        for _ in range(n_permutations):
            # Null model: context labels are exchangeable across cells, so
            # shuffle the membership vector and recompute every edge score.
            shuffled = rng.permutation(memberships)
            null_scores = _score_all(_context_means(expr, shuffled, len(contexts)),
                                     gene_index, usable, km)
            exceedances += (null_scores >= observed)
        # Add-one smoothing keeps p-values inside (0, 1] and avoids zero.
        p_values = (1.0 + exceedances) / (1.0 + n_permutations)

    return _build_edges(contexts, usable, observed, p_values)


def score_signaling_by_stage(expression, genes, labels, stages, lr_pairs=None, *,
                             km=DEFAULT_KM, n_permutations=0, seed=0,
                             min_cells=2) -> dict:
    """Score signaling edges independently within each progression stage.

    Stage stratification keeps stage-resolved network construction honest:
    every stage is scored only from its own cells, so no cross-stage
    expression can manufacture an edge.

    Args:
        expression: Array-like cells-by-genes expression matrix, shape
            ``(n_cells, n_genes)``; same contract as
            :func:`score_signaling_network`.
        genes: Sequence of ``n_genes`` unique, non-empty gene symbols.
        labels: Per-cell context labels (e.g. companion-repository
            mapped-state labels), length ``n_cells``.
        stages: Per-cell stage labels, length ``n_cells``. Each unique
            value defines one stratum scored independently; labels are
            converted to strings and sorted for deterministic output.
        lr_pairs: Sequence of :class:`LRPair`, or ``None`` for the curated
            repository table.
        km: Hill half-saturation constant; must be positive and finite.
        n_permutations: Per-stratum permutation count for empirical
            p-values; ``0`` disables p-values.
        seed: Integer seed. Per-stratum seeds are derived from it via a
            :class:`numpy.random.SeedSequence`, so strata are independent
            yet the whole call is reproducible.
        min_cells: Contexts smaller than this are excluded within each
            stratum.

    Returns:
        dict[str, list[SignalingEdge]]: Mapping of each unique stage label
        (string form, sorted) to that stratum's edge list as returned by
        :func:`score_signaling_network`. A stratum with no usable contexts
        or pairs maps to an empty list.

    Raises:
        ValueError: On any invalid input; see
            :func:`score_signaling_network` plus stage-length mismatches
            and empty stage labels.
        TypeError: If ``lr_pairs`` contains non-:class:`LRPair` objects.
        FileNotFoundError: If ``lr_pairs`` is ``None`` and the default
            curated table is missing.
    """
    expr = _as_expression_matrix(expression)
    gene_symbols = _validate_genes(genes, expr.shape[1])
    context_labels = _validate_labels(labels, expr.shape[0], name="labels")
    stage_labels = _validate_labels(stages, expr.shape[0], name="stages")
    pairs = _resolve_pairs(lr_pairs)
    km = _validate_km(km)
    n_permutations = _validate_int("n_permutations", n_permutations, minimum=0)
    seed = _validate_int("seed", seed, minimum=0)
    min_cells = _validate_int("min_cells", min_cells, minimum=1)

    order = sorted(set(stage_labels))
    # Derive one independent, reproducible seed per stratum.
    derived = np.random.SeedSequence(seed).generate_state(len(order))

    results = {}
    for stage_value, stage_seed in zip(order, derived):
        mask = np.array([s == stage_value for s in stage_labels])
        results[stage_value] = score_signaling_network(
            expr[mask], gene_symbols,
            [context_labels[i] for i in range(len(context_labels)) if mask[i]],
            pairs, km=km, n_permutations=n_permutations,
            seed=int(stage_seed), min_cells=min_cells,
        )
    return results


def _as_expression_matrix(expression) -> np.ndarray:
    """Coerce array-like input to a validated 2-D float matrix.

    Args:
        expression: Array-like expression values.

    Returns:
        numpy.ndarray: Float array of shape ``(n_cells, n_genes)``.

    Raises:
        ValueError: If the input is not 2-D, has zero cells or genes, or
            contains non-finite or negative values.
    """
    try:
        arr = np.asarray(expression, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"expression must be a rectangular numeric matrix: {exc}") from exc
    if arr.ndim != 2:
        raise ValueError(f"expression must be 2-D (cells x genes), got {arr.ndim}-D")
    if arr.shape[0] == 0:
        raise ValueError("expression must contain at least one cell")
    if arr.shape[1] == 0:
        raise ValueError("expression must contain at least one gene")
    if not np.isfinite(arr).all():
        raise ValueError("expression must contain only finite values (no NaN/inf)")
    if (arr < 0).any():
        raise ValueError("expression values must be non-negative")
    return arr


def _validate_genes(genes, n_genes: int) -> list:
    """Validate and normalize the gene-symbol sequence against the matrix width.

    Symbols are stripped of surrounding whitespace before they are compared,
    exactly as context and stage labels are stripped in
    :func:`_validate_labels`. Without that normalization a padded symbol is
    accepted, never matches the curated table, and silently drops every
    ligand-receptor pair that references it.

    Args:
        genes: Candidate sequence of gene symbols.
        n_genes: Required length (number of matrix columns).

    Returns:
        list[str]: The stripped symbols as a list.

    Raises:
        ValueError: On length mismatch, non-string or empty symbols, or
            duplicates (which would make column lookup ambiguous).
    """
    symbols = list(genes)
    if len(symbols) != n_genes:
        raise ValueError(
            f"genes length {len(symbols)} does not match expression columns {n_genes}")
    normalized = []
    for symbol in symbols:
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError(f"gene symbols must be non-empty strings, got {symbol!r}")
        normalized.append(symbol.strip())
    if len(set(normalized)) != len(normalized):
        raise ValueError("gene symbols must be unique")
    return normalized


def _validate_labels(labels, n_cells: int, *, name: str) -> list:
    """Validate a per-cell label sequence and normalize labels to strings.

    Args:
        labels: Candidate sequence of per-cell labels.
        n_cells: Required length (number of matrix rows).
        name: Parameter name used in error messages (``labels``/``stages``).

    Returns:
        list[str]: Labels converted to stripped strings, used verbatim as
        context or stratum identifiers.

    Raises:
        ValueError: On length mismatch or empty labels.
    """
    values = list(labels)
    if len(values) != n_cells:
        raise ValueError(f"{name} length {len(values)} does not match cell count {n_cells}")
    normalized = []
    for value in values:
        text = str(value).strip()
        if not text:
            raise ValueError(f"{name} entries must be non-empty, got {value!r}")
        normalized.append(text)
    return normalized


def _resolve_pairs(lr_pairs) -> tuple:
    """Resolve the LR-pair argument to a tuple of validated pairs.

    Args:
        lr_pairs: ``None`` (load the curated table) or a sequence of
            :class:`LRPair`.

    Returns:
        tuple[LRPair, ...]: The pairs to score.

    Raises:
        TypeError: If any entry is not an :class:`LRPair`.
        ValueError: If an explicit (non-``None``) sequence is empty.
        FileNotFoundError: Propagated from :func:`load_lr_pairs`.
    """
    if lr_pairs is None:
        return load_lr_pairs()
    pairs = tuple(lr_pairs)
    if not pairs:
        raise ValueError("lr_pairs must contain at least one pair")
    for pair in pairs:
        if not isinstance(pair, LRPair):
            raise TypeError(f"lr_pairs entries must be LRPair instances, got {type(pair)!r}")
    return pairs


def _validate_km(km) -> float:
    """Validate the Hill half-saturation constant.

    Args:
        km: Candidate constant.

    Returns:
        float: The constant as a float.

    Raises:
        ValueError: If it is not a positive finite number.
    """
    value = float(km)
    if not np.isfinite(value) or value <= 0:
        raise ValueError(f"km must be a positive finite number, got {km!r}")
    return value


def _validate_int(name: str, value, *, minimum: int) -> int:
    """Validate an integer parameter with a lower bound.

    Args:
        name: Parameter name for error messages.
        value: Candidate value; booleans are rejected even though they are
            ``int`` subclasses, because ``True`` is never a sensible count.
        minimum: Smallest allowed value (inclusive).

    Returns:
        int: The validated integer.

    Raises:
        ValueError: If the value is not an integer or is below ``minimum``.
    """
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")
    return int(value)


def _context_structure(labels: list, min_cells: int):
    """Compute context order, per-cell membership, and the kept-cell mask.

    Args:
        labels: Per-cell context labels (validated strings).
        min_cells: Minimum cell count for a context to be retained.

    Returns:
        tuple: ``(contexts, memberships, kept)`` where ``contexts`` is the
        sorted list of retained context labels, ``memberships`` is an int
        array mapping each *kept* cell to its context index, and ``kept``
        is a boolean mask over the original cells. Deterministic because
        contexts are sorted rather than first-seen ordered.
    """
    counts = {}
    for label in labels:
        counts[label] = counts.get(label, 0) + 1
    contexts = sorted(label for label, n in counts.items() if n >= min_cells)
    index = {label: i for i, label in enumerate(contexts)}
    kept = np.array([label in index for label in labels])
    memberships = np.array([index[label] for label in labels if label in index],
                           dtype=int)
    return contexts, memberships, kept


def _context_means(expr: np.ndarray, memberships: np.ndarray, n_contexts: int) -> np.ndarray:
    """Compute per-context mean expression for every gene.

    Args:
        expr: Cells-by-genes expression matrix (kept cells only).
        memberships: Context index per cell, aligned with ``expr`` rows.
        n_contexts: Number of retained contexts.

    Returns:
        numpy.ndarray: Array of shape ``(n_contexts, n_genes)`` with mean
        expression per context. Group-level means are the sufficient
        statistic for the communication score, mirroring how established
        LR tools summarize expression per cell group.
    """
    means = np.zeros((n_contexts, expr.shape[1]), dtype=float)
    for i in range(n_contexts):
        means[i] = expr[memberships == i].mean(axis=0)
    return means


def _hill(x, km: float):
    """Saturating Hill term ``x / (km + x)`` mapping expression to [0, 1).

    Args:
        x: Non-negative expression value or array.
        km: Half-saturation constant; ``_hill(km, km) == 0.5``.

    Returns:
        Same shape as ``x``: the saturating transform, monotonically
        increasing in ``x`` with ``_hill(0, km) == 0``.
    """
    return x / (km + x)


def _subunit_activity(means: np.ndarray, gene_index: dict, subunits: tuple) -> np.ndarray:
    """Summarize one side (ligand or receptor) of a pair across contexts.

    Args:
        means: Per-context mean expression, shape ``(n_contexts, n_genes)``.
        gene_index: Mapping of gene symbol to column index.
        subunits: Gene symbols whose joint expression defines the side.

    Returns:
        numpy.ndarray: Per-context activity, the geometric mean of the
        subunit means. The geometric mean is deliberately strict: a complex
        is only as present as its weakest subunit, so one absent subunit
        (zero expression) zeroes the whole side.
    """
    columns = np.stack([means[:, gene_index[s]] for s in subunits], axis=0)
    return np.prod(columns, axis=0) ** (1.0 / len(subunits))


def _score_all(means: np.ndarray, gene_index: dict, pairs: tuple, km: float) -> np.ndarray:
    """Compute raw communication scores for all context pairs and LR pairs.

    Args:
        means: Per-context mean expression, shape ``(n_contexts, n_genes)``.
        gene_index: Mapping of gene symbol to column index.
        pairs: Usable :class:`LRPair` objects (all genes present).
        km: Hill half-saturation constant.

    Returns:
        numpy.ndarray: Scores with shape
        ``(n_contexts, n_contexts, n_pairs)`` indexed by
        ``[sender, receiver, pair]``. The score is the product of the
        sender's Hill-transformed ligand activity and the receiver's
        Hill-transformed receptor activity.
    """
    ligand_activity = np.stack(
        [_subunit_activity(means, gene_index, p.ligand) for p in pairs], axis=1)
    receptor_activity = np.stack(
        [_subunit_activity(means, gene_index, p.receptor) for p in pairs], axis=1)
    sender_term = _hill(ligand_activity, km)      # (n_contexts, n_pairs)
    receiver_term = _hill(receptor_activity, km)  # (n_contexts, n_pairs)
    return sender_term[:, None, :] * receiver_term[None, :, :]


def _build_edges(contexts: list, pairs: tuple, scores: np.ndarray,
                 p_values) -> list:
    """Materialize scored edges and sort them deterministically.

    Args:
        contexts: Retained context labels, aligned with score axes 0/1.
        pairs: Usable pairs, aligned with score axis 2.
        scores: Raw scores, shape ``(n_contexts, n_contexts, n_pairs)``.
        p_values: Matching empirical p-values array, or ``None`` when
            permutation testing was disabled.

    Returns:
        list[SignalingEdge]: Edges sorted by descending score with ties
        broken by ``(sender, receiver, pair_id)`` so output ordering never
        depends on dictionary or array iteration order.
    """
    edges = []
    for si, sender in enumerate(contexts):
        for ri, receiver in enumerate(contexts):
            for pi, pair in enumerate(pairs):
                edges.append(SignalingEdge(
                    sender=sender,
                    receiver=receiver,
                    pair_id=pair.pair_id,
                    ligand=pair.ligand_symbol,
                    receptor=pair.receptor_symbol,
                    score=float(scores[si, ri, pi]),
                    p_value=None if p_values is None else float(p_values[si, ri, pi]),
                ))
    edges.sort(key=lambda e: (-e.score, e.sender, e.receiver, e.pair_id))
    return edges
