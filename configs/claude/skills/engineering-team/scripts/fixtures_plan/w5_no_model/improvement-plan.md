---
plan: cache-fix
units:
  - id: W1
    title: Cap the cache size
  - id: W2
    title: Document the cache setting
---

# Improvement plan

## Non-goals

- Not replacing the cache library.

## W1: Cap the cache size

- **ID:** W1
- **Model:** sonnet
- **Effort:** default
- **Dependencies:** none
- **Acceptance criteria:** `test_cache_evicts_at_cap` passes.

## W2: Document the cache setting

- **ID:** W2
- **Model:** inherit
- **Dependencies:** W1
- **Acceptance criteria:** `docs/config.md` §2 names the setting and its default.

The cache model and effort of tuning it are discussed in the ADR. (Prose is not a field.)
