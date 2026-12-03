# SilanGuard network-engine scope decision

## Current product boundary
The application currently presents itself as an experimental DNS-manipulation protection tool. Its current Android service and local Python proxy are not a complete VPN tunnel and do not provide a verified IP-hiding guarantee.

## Decision for this development cycle
Do not add a general-purpose multi-protocol tunnel engine or public proxy-node subscription feed in this update. That would materially expand the product beyond its documented DNS-protection purpose and would add a large native-runtime, lifecycle, privacy, and supply-chain surface before the existing connection reliability issue has been resolved on real devices.

## Safe next implementation boundary
1. Keep resolver discovery limited to explicitly documented DNS-over-HTTPS resolver endpoints, not arbitrary proxy or tunnel nodes.
2. Require HTTPS, validate DNS wire responses and question/transaction matching, retain source/provenance metadata, and never log credentials or private configuration.
3. Treat latency and availability as measurements only; neither proves operator trustworthiness.
4. Require user consent before switching the active resolver.
5. Keep protocol/engine selectors out of the existing UI until a separate product-scope review and real-device validation are complete.

## Acceptance gates before any future native engine
- Confirm the product requirement and user-visible behavior without replacing existing screens or menus.
- Review upstream maintenance, exact release, license and all transitive native dependencies.
- Verify Android ABI support, foreground-service lifecycle, resource use, and update/signing compatibility.
- Isolate the engine behind a narrow adapter interface and test start, readiness, stop, restart, and failure recovery.
- Do not silently import or activate remotely sourced configurations.
- Do not describe the app as a full VPN or claim IP protection until packet routing and leak tests prove those properties.

This is a scope and safety decision, not a claim that additional tunnel protocols have been implemented.
