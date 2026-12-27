- Specs: when an input must pass a check on one path (positive, finite,
  matching id), require the same check on every other path that takes it. When
  records are keyed by some fields, say what happens when a request matches the
  key but differs in another field that changes its meaning (include it in the
  key or reject it).
