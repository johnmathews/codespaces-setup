# Every local stack signs in with the same demo account

> Purpose
>
> Why the engineering-team skill now gives every local stack one standard demo login, and the edge cases the rule covers.

## 1. Why

The user had to look up a different local login for each app before trying a change. The user asked on 2026-12-07 for one account across every project and local demo stack:

- Email `demo@example.com`
- Password `demo-password`
- Username `demo`

## 2. What changed

1. `references/local-stack.md` has a new §3, "Sign in with the standard demo login", which is the rule's home. The old §3 and §4 are now §4 and §5.
2. The seed in §5 creates this account instead of "one demo account with known credentials".
3. Phase 4 Step 0 points at it. `rule-ownership.md` maps it.

## 3. Edge cases the rule settles

- **Create it with a seed.** A seed stores the hash and marks the email verified, so password-strength rules, breached-password lists and email confirmation cannot block it. `example.com` never receives mail, so a sign-up that waits for a confirmation email never finishes.
- **An app refuses a value:** use the closest value it accepts, write it to `.dev-login`, and say what changed. The app's real validation is never weakened to fit.
- **Local only.** The values are public, so the account is open to anyone who can reach the app. It is never created on a preview, staging or production.
- **Committing.** The values may be committed in a seed or fixture, since they are not a secret. That is the one exception to "never commit credentials".
- **The user's own local account** stays as it is. The demo account goes beside it.
