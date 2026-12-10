# Illegal states unrepresentable

Shape the types and data so a bad combination cannot be written.

**When:** Designing a type, a function signature or a stored record.

**Followed if:** A reader can't construct the bad state without the compiler or a check refusing it; no comment is needed to warn them.
