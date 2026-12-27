# Checks at the boundary

Validate input where it enters the system, then trust it inside.

**When:** Handling user input, config, network or files.

**Followed if:** Guards sit at the edge. Inner code has no defensive copies of the same check, and no check is missing at the edge.
