"""Synthetic tests for ``src/signaling.py``.

All tests run on small synthetic expression matrices with planted
ligand-receptor conversations whose ground truth is known by
construction. No real data is used anywhere, in line with the
repository's planning-stage scope.
"""

import math
import unittest

import numpy as np

from src.signaling import (
    DEFAULT_KM,
    LR_TABLE_VERSION,
    LRPair,
    SignalingEdge,
    load_lr_pairs,
    score_signaling_by_stage,
    score_signaling_network,
    _hill,
)

# Compact gene panel: planted ligand/receptor genes plus inert noise genes.
GENES = ["TGFB1", "TGFBR1", "TGFBR2", "CX3CL1", "CX3CR1",
         "APOE", "LRP1", "NOISE1", "NOISE2"]

HIGH = 2.0   # expression of a planted ligand/receptor in its home context
LOW = 0.1    # background expression everywhere else


def _test_pairs():
    """Three synthetic LR pairs covering a complex and two simple receptors.

    Returns:
        tuple[LRPair, ...]: Pairs whose genes all exist in ``GENES``.
    """
    return (
        LRPair("P_TGFB", ("TGFB1",), ("TGFBR1", "TGFBR2"), "synthetic test"),
        LRPair("P_CX3C", ("CX3CL1",), ("CX3CR1",), "synthetic test"),
        LRPair("P_APOE", ("APOE",), ("LRP1",), "synthetic test"),
    )


def _planted_dataset(n_per_context=6, high=HIGH, low=LOW, contexts=None,
                     overrides=None):
    """Build a synthetic matrix with two planted signaling conversations.

    Planted ground truth (positional, so it follows the ``contexts``
    argument): ``contexts[0]`` (sender, high TGFB1) -> ``contexts[2]``
    (receiver, high TGFBR1 and TGFBR2) via pair ``P_TGFB``, and
    ``contexts[2]`` (sender, high CX3CL1) -> ``contexts[1]`` (receiver,
    high CX3CR1) via pair ``P_CX3C``.

    Every other gene/context combination sits at the background level, and
    cells within a context are exact copies so results are deterministic.

    Args:
        n_per_context: Cells per context.
        high: Planted expression level.
        low: Background expression level.
        contexts: Optional override of the four default context labels;
            planting is positional, so any four distinct labels work.
        overrides: Optional dict mapping ``(context, gene)`` to an explicit
            value, applied last (used to break complexes or zero genes).

    Returns:
        tuple: ``(expression, labels)`` with ``expression`` an
        ``(4 * n_per_context, len(GENES))`` numpy array and ``labels`` the
        per-cell context labels.
    """
    if contexts is None:
        contexts = ["Mic.DAM", "Mic.homeo", "Exc.L2/3", "Oli.1"]
    gene_index = {g: i for i, g in enumerate(GENES)}
    planted = {
        (contexts[0], "TGFB1"): high,
        (contexts[2], "TGFBR1"): high,
        (contexts[2], "TGFBR2"): high,
        (contexts[2], "CX3CL1"): high,
        (contexts[1], "CX3CR1"): high,
    }
    if overrides:
        planted.update(overrides)

    rows, labels = [], []
    for context in contexts:
        row = np.full(len(GENES), low)
        for (ctx, gene), value in planted.items():
            if ctx == context and gene in gene_index:
                row[gene_index[gene]] = value
        for _ in range(n_per_context):
            rows.append(row.copy())
            labels.append(context)
    return np.array(rows), labels


def _edge_lookup(edges):
    """Index an edge list by (sender, receiver, pair_id) for assertions.

    Args:
        edges: Iterable of SignalingEdge.

    Returns:
        dict: ``{(sender, receiver, pair_id): SignalingEdge}``.
    """
    return {(e.sender, e.receiver, e.pair_id): e for e in edges}


class PlantedRecoveryTest(unittest.TestCase):
    """The core acceptance behavior: planted conversations must be recovered."""

    def test_planted_conversations_are_the_top_two_edges(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        top_two = {(e.sender, e.receiver, e.pair_id) for e in edges[:2]}
        self.assertEqual(top_two, {
            ("Mic.DAM", "Exc.L2/3", "P_TGFB"),
            ("Exc.L2/3", "Mic.homeo", "P_CX3C"),
        })

    def test_planted_scores_match_hand_computed_values(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        lookup = _edge_lookup(edges)
        # hill(2.0, 0.5) = 0.8 on both sides -> 0.8 * 0.8 = 0.64.
        expected = 0.8 * 0.8
        self.assertAlmostEqual(
            lookup[("Mic.DAM", "Exc.L2/3", "P_TGFB")].score, expected, places=12)
        self.assertAlmostEqual(
            lookup[("Exc.L2/3", "Mic.homeo", "P_CX3C")].score, expected, places=12)

    def test_planted_edges_dominate_background(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        lookup = _edge_lookup(edges)
        planted_scores = [
            lookup[("Mic.DAM", "Exc.L2/3", "P_TGFB")].score,
            lookup[("Exc.L2/3", "Mic.homeo", "P_CX3C")].score,
        ]
        background = [e.score for k, e in lookup.items()
                      if k not in {("Mic.DAM", "Exc.L2/3", "P_TGFB"),
                                   ("Exc.L2/3", "Mic.homeo", "P_CX3C")}]
        # The strongest possible background edge pairs one planted side with
        # background on the other: hill(2.0)*hill(0.1) = 0.8/6 ~ 0.133, so a
        # 3x margin is exact and robust for the 0.64 planted score.
        self.assertGreater(min(planted_scores), 3.0 * max(background))

    def test_reverse_direction_is_much_weaker(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        lookup = _edge_lookup(edges)
        forward = lookup[("Mic.DAM", "Exc.L2/3", "P_TGFB")].score
        reverse = lookup[("Exc.L2/3", "Mic.DAM", "P_TGFB")].score
        self.assertGreater(forward, 10.0 * reverse)

    def test_permutation_pvalues_flag_planted_edges(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs(),
                                        n_permutations=199, seed=7)
        lookup = _edge_lookup(edges)
        self.assertLessEqual(lookup[("Mic.DAM", "Exc.L2/3", "P_TGFB")].p_value, 0.05)
        self.assertLessEqual(lookup[("Exc.L2/3", "Mic.homeo", "P_CX3C")].p_value, 0.05)

    def test_background_edges_are_not_significant(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs(),
                                        n_permutations=199, seed=7)
        background_p = [e.p_value for e in edges
                        if (e.sender, e.receiver, e.pair_id) not in {
                            ("Mic.DAM", "Exc.L2/3", "P_TGFB"),
                            ("Exc.L2/3", "Mic.homeo", "P_CX3C")}]
        self.assertGreater(float(np.median(background_p)), 0.5)


class ScoringMechanicsTest(unittest.TestCase):
    """Unit-level checks of the Hill/complex scoring machinery."""

    def test_hill_function_properties(self):
        self.assertEqual(_hill(0.0, DEFAULT_KM), 0.0)
        self.assertAlmostEqual(_hill(DEFAULT_KM, DEFAULT_KM), 0.5)
        self.assertLess(_hill(0.2, 0.5), _hill(0.8, 0.5))
        self.assertLess(_hill(10.0, 0.5), 1.0)  # saturates below 1

    def test_complex_receptor_uses_geometric_mean(self):
        # Break the receptor complex symmetry: one subunit high, one low.
        expr, labels = _planted_dataset(overrides={("Exc.L2/3", "TGFBR2"): LOW})
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        lookup = _edge_lookup(edges)
        # receptor activity = sqrt(2.0 * 0.1); score = hill(2)*hill(sqrt(0.2)).
        expected = 0.8 * (math.sqrt(0.2) / (0.5 + math.sqrt(0.2)))
        self.assertAlmostEqual(
            lookup[("Mic.DAM", "Exc.L2/3", "P_TGFB")].score, expected, places=12)

    def test_zero_subunit_zeroes_whole_complex(self):
        expr, labels = _planted_dataset(overrides={("Exc.L2/3", "TGFBR2"): 0.0})
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        lookup = _edge_lookup(edges)
        self.assertEqual(lookup[("Mic.DAM", "Exc.L2/3", "P_TGFB")].score, 0.0)

    def test_pair_with_missing_gene_is_skipped(self):
        expr, labels = _planted_dataset()
        genes = [g for g in GENES if g != "TGFBR2"]
        expr = expr[:, [GENES.index(g) for g in genes]]
        edges = score_signaling_network(expr, genes, labels, _test_pairs())
        pair_ids = {e.pair_id for e in edges}
        self.assertNotIn("P_TGFB", pair_ids)   # needs TGFBR2
        self.assertIn("P_CX3C", pair_ids)      # fully present
        self.assertIn("P_APOE", pair_ids)

    def test_all_zero_expression_gives_all_zero_scores(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(np.zeros_like(expr), GENES, labels,
                                        _test_pairs())
        self.assertTrue(all(e.score == 0.0 for e in edges))

    def test_autocrine_edges_are_included(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        self.assertTrue(any(e.sender == e.receiver for e in edges))

    def test_edge_count_is_contexts_squared_times_pairs(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        self.assertEqual(len(edges), 4 * 4 * 3)

    def test_edges_sorted_by_score_then_stable_tiebreak(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        keys = [(-e.score, e.sender, e.receiver, e.pair_id) for e in edges]
        self.assertEqual(keys, sorted(keys))

    def test_min_cells_excludes_small_contexts(self):
        expr, labels = _planted_dataset()
        # Give Oli.1 a single cell so it drops out at min_cells=2.
        keep = [i for i, l in enumerate(labels)
                if l != "Oli.1" or i == labels.index("Oli.1")]
        expr, labels = expr[keep], [labels[i] for i in keep]
        edges = score_signaling_network(expr, GENES, labels, _test_pairs(),
                                        min_cells=2)
        self.assertTrue(all(e.sender != "Oli.1" and e.receiver != "Oli.1"
                            for e in edges))
        self.assertEqual(len(edges), 3 * 3 * 3)

    def test_expression_accepts_plain_nested_lists(self):
        expr, labels = _planted_dataset()
        as_lists = expr.tolist()
        from_array = score_signaling_network(expr, GENES, labels, _test_pairs())
        from_lists = score_signaling_network(as_lists, GENES, labels, _test_pairs())
        self.assertEqual(from_array, from_lists)

    def test_as_dict_roundtrip_fields(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        edge = _edge_lookup(edges)[("Mic.DAM", "Exc.L2/3", "P_TGFB")]
        payload = edge.as_dict()
        self.assertEqual(set(payload), {"sender", "receiver", "pair_id", "ligand",
                                        "receptor", "score", "p_value"})
        self.assertEqual(payload["receptor"], "TGFBR1+TGFBR2")
        self.assertIsNone(payload["p_value"])


class PermutationBehaviorTest(unittest.TestCase):
    """Determinism and statistical sanity of the permutation machinery."""

    def test_pvalue_is_none_when_permutations_disabled(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs(),
                                        n_permutations=0)
        self.assertTrue(all(e.p_value is None for e in edges))

    def test_pvalues_stay_in_unit_interval(self):
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels, _test_pairs(),
                                        n_permutations=99, seed=3)
        self.assertTrue(all(0.0 < e.p_value <= 1.0 for e in edges))

    def test_same_seed_reproduces_everything(self):
        expr, labels = _planted_dataset()
        first = score_signaling_network(expr, GENES, labels, _test_pairs(),
                                        n_permutations=99, seed=11)
        second = score_signaling_network(expr, GENES, labels, _test_pairs(),
                                         n_permutations=99, seed=11)
        self.assertEqual(first, second)

    def test_seed_changes_pvalues_but_not_scores(self):
        expr, labels = _planted_dataset()
        first = score_signaling_network(expr, GENES, labels, _test_pairs(),
                                        n_permutations=99, seed=1)
        second = score_signaling_network(expr, GENES, labels, _test_pairs(),
                                         n_permutations=99, seed=2)
        self.assertEqual([e.score for e in first], [e.score for e in second])

    def test_constant_expression_yields_pvalue_one(self):
        # Under a constant matrix every permutation reproduces the observed
        # scores exactly, so the add-one p-value is exactly 1 everywhere.
        expr, labels = _planted_dataset()
        constant = np.full_like(expr, 0.7)
        edges = score_signaling_network(constant, GENES, labels, _test_pairs(),
                                        n_permutations=49, seed=5)
        self.assertTrue(all(e.p_value == 1.0 for e in edges))


class StageStratificationTest(unittest.TestCase):
    """Stage-stratified scoring must isolate each stage's own cells."""

    def _two_stage_dataset(self):
        """Same contexts in two stages; the planted talk exists only late."""
        expr, labels = _planted_dataset()
        stages = ["late"] * len(labels)
        # Early-stage copies of the same contexts with no planted signal:
        # every gene at background, so no strong edge can form there.
        early_expr = np.full_like(expr, LOW)
        early_labels = list(labels)
        early_stages = ["early"] * len(early_labels)
        return (np.vstack([expr, early_expr]),
                labels + early_labels,
                stages + early_stages)

    def test_stage_keys_and_planted_recovery_per_stage(self):
        expr, labels, stages = self._two_stage_dataset()
        results = score_signaling_by_stage(expr, GENES, labels, stages,
                                           _test_pairs())
        self.assertEqual(sorted(results), ["early", "late"])
        late_top = {(e.sender, e.receiver, e.pair_id) for e in results["late"][:2]}
        self.assertEqual(late_top, {("Mic.DAM", "Exc.L2/3", "P_TGFB"),
                                    ("Exc.L2/3", "Mic.homeo", "P_CX3C")})
        early_lookup = _edge_lookup(results["early"])
        # In the early stage nothing was planted: all edges stay at the
        # background level, far below the planted late-stage score.
        self.assertTrue(all(e.score < 0.1 for e in results["early"]))
        self.assertLess(early_lookup[("Mic.DAM", "Exc.L2/3", "P_TGFB")].score, 0.1)

    def test_by_stage_matches_direct_call_on_subset(self):
        expr, labels, stages = self._two_stage_dataset()
        results = score_signaling_by_stage(expr, GENES, labels, stages,
                                           _test_pairs())  # no permutations
        mask = [i for i, s in enumerate(stages) if s == "early"]
        direct = score_signaling_network(
            expr[mask], GENES, [labels[i] for i in mask], _test_pairs())
        self.assertEqual(results["early"], direct)

    def test_stage_with_only_tiny_contexts_returns_empty_list(self):
        expr, labels = _planted_dataset(n_per_context=1)
        stages = ["s1"] * len(labels)
        results = score_signaling_by_stage(expr, GENES, labels, stages,
                                           _test_pairs(), min_cells=2)
        self.assertEqual(results, {"s1": []})


class ValidationTest(unittest.TestCase):
    """Every invalid input must fail loudly with an informative error."""

    def setUp(self):
        self.expr, self.labels = _planted_dataset()
        self.pairs = _test_pairs()

    def test_negative_expression_rejected(self):
        bad = self.expr.copy()
        bad[0, 0] = -0.5
        with self.assertRaises(ValueError):
            score_signaling_network(bad, GENES, self.labels, self.pairs)

    def test_non_finite_expression_rejected(self):
        for fill in (np.nan, np.inf):
            bad = self.expr.copy()
            bad[0, 0] = fill
            with self.assertRaises(ValueError):
                score_signaling_network(bad, GENES, self.labels, self.pairs)

    def test_one_dimensional_expression_rejected(self):
        with self.assertRaises(ValueError):
            score_signaling_network(np.zeros(5), GENES, self.labels, self.pairs)

    def test_zero_cells_rejected(self):
        with self.assertRaises(ValueError):
            score_signaling_network(np.zeros((0, len(GENES))), GENES, [], self.pairs)

    def test_ragged_expression_rejected(self):
        with self.assertRaises(ValueError):
            score_signaling_network([[1.0], [1.0, 2.0]], GENES, ["a", "b"],
                                    self.pairs)

    def test_gene_length_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            score_signaling_network(self.expr, GENES[:-1], self.labels, self.pairs)

    def test_duplicate_genes_rejected(self):
        genes = list(GENES)
        genes[0] = genes[1]
        with self.assertRaises(ValueError):
            score_signaling_network(self.expr, genes, self.labels, self.pairs)

    def test_empty_gene_symbol_rejected(self):
        genes = list(GENES)
        genes[0] = "  "
        with self.assertRaises(ValueError):
            score_signaling_network(self.expr, genes, self.labels, self.pairs)

    def test_label_length_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            score_signaling_network(self.expr, GENES, self.labels[:-1], self.pairs)

    def test_empty_label_rejected(self):
        labels = list(self.labels)
        labels[0] = ""
        with self.assertRaises(ValueError):
            score_signaling_network(self.expr, GENES, labels, self.pairs)

    def test_bad_km_rejected(self):
        for bad in (0.0, -1.0, np.inf, np.nan):
            with self.assertRaises(ValueError):
                score_signaling_network(self.expr, GENES, self.labels,
                                        self.pairs, km=bad)

    def test_bad_n_permutations_rejected(self):
        for bad in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                score_signaling_network(self.expr, GENES, self.labels,
                                        self.pairs, n_permutations=bad)

    def test_bad_min_cells_rejected(self):
        with self.assertRaises(ValueError):
            score_signaling_network(self.expr, GENES, self.labels,
                                    self.pairs, min_cells=0)

    def test_stage_length_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            score_signaling_by_stage(self.expr, GENES, self.labels,
                                     ["only-one"], self.pairs)

    def test_empty_stage_label_rejected(self):
        stages = ["s"] * len(self.labels)
        stages[3] = "   "
        with self.assertRaises(ValueError):
            score_signaling_by_stage(self.expr, GENES, self.labels, stages,
                                     self.pairs)

    def test_non_lrpair_entries_rejected(self):
        with self.assertRaises(TypeError):
            score_signaling_network(self.expr, GENES, self.labels,
                                    ["not-a-pair"])

    def test_empty_lr_pairs_rejected(self):
        with self.assertRaises(ValueError):
            score_signaling_network(self.expr, GENES, self.labels, [])

    def test_malformed_pair_construction_rejected(self):
        with self.assertRaises(ValueError):
            LRPair("P_BAD", (), ("TGFB1",), "synthetic test")
        with self.assertRaises(ValueError):
            LRPair("P_BAD", ("tgfb1",), ("TGFBR1",), "synthetic test")
        with self.assertRaises(ValueError):
            LRPair(" ", ("TGFB1",), ("TGFBR1",), "synthetic test")


class GeneSymbolNormalizationTest(unittest.TestCase):
    """Gene symbols must be normalized the way context labels are."""

    def test_padded_symbol_matches_the_explicit_pairs(self):
        # A symbol with surrounding whitespace used to be accepted and then
        # never matched the curated table, so every pair that referenced it
        # was silently dropped and the caller received an empty edge list.
        expr, labels = _planted_dataset()
        genes = [" " + gene for gene in GENES]
        edges = score_signaling_network(expr, genes, labels, _test_pairs())
        self.assertEqual(len(edges), 4 * 4 * 3)
        lookup = _edge_lookup(edges)
        self.assertAlmostEqual(
            lookup[("Mic.DAM", "Exc.L2/3", "P_TGFB")].score, 0.64, places=12)

    def test_padded_symbol_matches_the_default_curated_table(self):
        expr, labels = _planted_dataset()
        genes = [" " + gene for gene in GENES]
        edges = score_signaling_network(expr, genes, labels)
        tgfb_id = next(p.pair_id for p in load_lr_pairs()
                       if p.ligand == ("TGFB1",))
        lookup = _edge_lookup(edges)
        self.assertAlmostEqual(
            lookup[("Mic.DAM", "Exc.L2/3", tgfb_id)].score, 0.64, places=12)

    def test_symbols_differing_only_by_whitespace_are_duplicates(self):
        # The docstring of the validator rejects duplicates because they make
        # column lookup ambiguous; two symbols that differ only by padding
        # are the same gene and must be rejected the same way.
        expr, labels = _planted_dataset()
        genes = list(GENES)
        genes[1] = genes[0] + " "
        with self.assertRaises(ValueError):
            score_signaling_network(expr, genes, labels, _test_pairs())


class MappedStateLabelTest(unittest.TestCase):
    """Contexts must accept companion-repository mapped-state labels as-is."""

    def test_free_form_state_labels_used_verbatim(self):
        contexts = ["Mic-DAM.2 (mapped)", "Mic/homeo.1", "Exc L2/3 IT", "Oli.1"]
        expr, labels = _planted_dataset(contexts=contexts)
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        lookup = _edge_lookup(edges)
        planted = lookup[("Mic-DAM.2 (mapped)", "Exc L2/3 IT", "P_TGFB")]
        self.assertAlmostEqual(planted.score, 0.64, places=12)
        seen_contexts = {e.sender for e in edges} | {e.receiver for e in edges}
        self.assertEqual(seen_contexts, set(contexts))

    def test_numeric_like_labels_are_stringified(self):
        contexts = ["101", "202", "303", "404"]
        expr, labels = _planted_dataset(contexts=contexts)
        edges = score_signaling_network(expr, GENES, labels, _test_pairs())
        self.assertIn(("101", "303", "P_TGFB"), _edge_lookup(edges))


class CuratedTableTest(unittest.TestCase):
    """The versioned curated LR-pair table shipped with the repository."""

    def test_default_table_loads_and_is_sized(self):
        pairs = load_lr_pairs()
        self.assertGreaterEqual(len(pairs), 20)

    def test_default_table_contains_well_known_pairs(self):
        pairs = load_lr_pairs()
        index = {(p.ligand, p.receptor) for p in pairs}
        self.assertIn((("TGFB1",), ("TGFBR1", "TGFBR2")), index)
        self.assertIn((("CX3CL1",), ("CX3CR1",)), index)
        self.assertIn((("APOE",), ("LRP1",)), index)

    def test_table_ids_unique_and_symbols_uppercase(self):
        pairs = load_lr_pairs()
        ids = [p.pair_id for p in pairs]
        self.assertEqual(len(ids), len(set(ids)))
        for pair in pairs:
            for symbol in pair.ligand + pair.receptor:
                self.assertEqual(symbol, symbol.upper())
                self.assertTrue(symbol.strip())

    def test_table_loader_used_by_default_scoring(self):
        # Scoring without an explicit pair list must consult the curated
        # table: the planted TGFB conversation is part of that table.
        expr, labels = _planted_dataset()
        edges = score_signaling_network(expr, GENES, labels)
        lookup = _edge_lookup(edges)
        curated_ids = {p.pair_id for p in load_lr_pairs()}
        tgfb_id = next(p.pair_id for p in load_lr_pairs()
                       if p.ligand == ("TGFB1",))
        self.assertAlmostEqual(
            lookup[("Mic.DAM", "Exc.L2/3", tgfb_id)].score, 0.64, places=12)
        self.assertTrue({e.pair_id for e in edges} <= curated_ids)

    def test_loader_rejects_version_mismatch(self):
        self._write_tmp_and_expect(
            "pair_id,ligand,receptor,source,table_version\n"
            "LRX,TGFB1,TGFBR1,test,0.9\n")

    def test_loader_rejects_missing_column(self):
        self._write_tmp_and_expect(
            "pair_id,ligand,receptor,table_version\n"
            "LRX,TGFB1,TGFBR1,1.0\n")

    def test_loader_rejects_duplicate_ids(self):
        self._write_tmp_and_expect(
            "pair_id,ligand,receptor,source,table_version\n"
            "LRX,TGFB1,TGFBR1,test,1.0\n"
            "LRX,APOE,LRP1,test,1.0\n")

    def test_loader_rejects_lowercase_symbol(self):
        self._write_tmp_and_expect(
            "pair_id,ligand,receptor,source,table_version\n"
            "LRX,Tgfb1,TGFBR1,test,1.0\n")

    def test_loader_rejects_header_only_file(self):
        self._write_tmp_and_expect(
            "pair_id,ligand,receptor,source,table_version\n")

    def test_loader_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            load_lr_pairs("/nonexistent/path/lr_pairs.csv")

    def test_version_constant_is_string(self):
        self.assertIsInstance(LR_TABLE_VERSION, str)
        self.assertTrue(LR_TABLE_VERSION.strip())

    def _write_tmp_and_expect(self, content):
        """Write a temp CSV and assert the loader rejects it with ValueError.

        Args:
            content: Full CSV text to write.
        """
        import tempfile
        import os
        with tempfile.NamedTemporaryFile(
                "w", suffix=".csv", delete=False, newline="") as handle:
            handle.write(content)
            path = handle.name
        try:
            with self.assertRaises(ValueError):
                load_lr_pairs(path)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
