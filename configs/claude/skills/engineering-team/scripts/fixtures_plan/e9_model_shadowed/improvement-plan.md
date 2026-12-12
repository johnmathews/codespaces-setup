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
- **Model:** sonnet (not haiku: the unit edits the eviction path)
- **Effort:** default
- **Dependencies:** none
- **Acceptance criteria:** `test_cache_evicts_at_cap` passes.

The setting it reads:

```yaml
model: claude-haiku-5-5
effort: low
```

## W2: Document the cache setting

Model: see the line at the gate.

1. **ID:** W2
2. **Model:** haiku
3. **Effort:** default
4. **Dependencies:** W1
5. **Acceptance criteria:** `docs/config.md` §2 names the setting and its default.
