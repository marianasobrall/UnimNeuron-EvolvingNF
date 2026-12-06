"""Change which rule is removed when a candidate exceeds the budget."""

import numpy as np

from src.instrumented import InstrumentedSafe

POLICIES = ("support", "lru", "fifo")


class RetentionSafe(InstrumentedSafe):
    """Instrumented Safe model where the rule removed at the limit depends on `policy`.

    support  the original choice: the rule with the lowest support, which is usually
             the new rule itself (it starts with support 1).
    lru      keep the new rule and remove the resident rule that was dominant at
             prediction the longest time ago.
    fifo     keep the new rule and remove the oldest resident rule.
    """

    def __init__(self, *args, policy="support", **kwargs):
        if policy not in POLICIES:
            raise ValueError(f"Unknown policy: {policy}")
        super().__init__(*args, **kwargs)
        self.policy = policy
        self._last_dominant = {}

    def _compute_rule_activations_and_dists(self, x):
        """For LRU, remember the sample at which each rule last won a prediction."""
        activations, distances = super()._compute_rule_activations_and_dists(x)
        if self.policy == "lru" and self._predicting and activations.size:
            winner = int(np.argmax(activations))
            if activations[winner] > 0:
                # K counts the samples already learned, so K + 1 is the sample being predicted.
                self._last_dominant[self._ids[id(self.rules[winner])]] = self.K + 1
        return activations, distances

    def _update_one(self, x, y):
        """Forget LRU timestamps of rules that no longer exist (evicted or merged)."""
        super()._update_one(x, y)
        if self.policy == "lru":
            self._last_dominant = {
                rid: self._last_dominant[rid]
                for rid in self._ids.values() if rid in self._last_dominant
            }

    def _create_rule(self, x, y, sigma):
        # Let the original method add the rule without applying the budget, then remove the rule chosen by this policy.
        """Add the candidate as the original model does, then apply this policy if the limit is
        exceeded.
        """
        limit = self.max_rules
        self.max_rules = None
        try:
            super()._create_rule(x, y, sigma)
        finally:
            self.max_rules = limit
        if limit is not None and self.n_rules_ > limit:
            del self.rules[self._eviction_index()]

    def _eviction_index(self):
        """Return the position in `self.rules` of the rule to remove."""
        if self.policy == "support":
            # Same choice as the original model: lowest support, first on ties.
            supports = np.array([rule.support for rule in self.rules], dtype=int)
            return int(np.argmin(supports))
        
        # The candidate is the last rule in the list; LRU and FIFO never remove it.
        residents = [self._ids[id(rule)] for rule in self.rules[:-1]]
        if not residents:
            return 0
        if self.policy == "fifo":
            return min(range(len(residents)), key=residents.__getitem__)
        return min(range(len(residents)), key=lambda i: (
            # Rules that were never dominant count as time 0 and leave first; ties go to the
            # oldest ID.
            self._last_dominant.get(residents[i], 0), residents[i]
        ))
