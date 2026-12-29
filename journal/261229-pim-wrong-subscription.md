# pim names the right subscription for a misplaced resource group

A work repo's `.azure-pim.toml` listed resource groups from three subscriptions under one. A
subscription-wide eligibility covers any resource group name, so `pim` matched it and failed with a
message about group membership instead. `up` now asks Azure whether the resource group exists there, and
when it doesn't, names the subscription that has it. Anything but a clear "not found" is ignored.

It landed after `18afdd6`, the same day's fix for eligibilities that come through a group.

Confirmed live: `pup` activated four roles held through groups, on resource groups in two subscriptions,
and `pim status` showed them. `pim down` is still untested against the real tenant.
