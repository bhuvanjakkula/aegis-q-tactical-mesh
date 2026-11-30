# Internal security review — Aegis Relay v0.8

Date: 26 October 2026. Reviewer: the same AI assistant that implemented this project. This is a source review and local test exercise, not independent assurance, certification or authorization for sensitive use.

## Decision

**Not approved for sensitive operational use.** The implementation provides a functional basis for a deliberately limited, supervised pilot using synthetic data after the local controls below have been checked. Passing tests establishes only the behaviors tested on this host. It does not establish cryptographic protocol security or operational reliability on other systems.

## Scope and threat model

Reviewed the PQC envelope composition, independent-vault exchange, pinned contacts and revocation, replay recording, signed receipts, SQLite transactions, folder intake, output publication and session closure. Assumed that exchange files and their filenames are attacker-controlled. Public contact trust requires a separate human verification channel. Host administrators, malware in the user session, compromised private keys and replacement/rollback of the whole vault remain outside the protections established here.

The cryptographic path uses PyCA ML-KEM-768, HKDF-SHA384, AES-256-GCM and ML-DSA-65. Sender signatures cover routing headers, key capsule, nonce and ciphertext. Context strings distinguish message, contact-card, evidence and receipt signatures. Recipient fingerprints and pinned signing keys are checked before decapsulation. Each message encapsulates fresh secret material. These observations are an implementation review, not a proof of the composition.

## Findings addressed in v0.8

| Finding | Impact | Change and evidence |
|---|---|---|
| No enforced exclusive vault ownership | Two cooperating app processes could race provisioning or state changes. SQLite locking alone does not enforce a single session. | Added an OS-backed advisory lease before opening a persistent vault. A subprocess regression checks rejection while open and successful reopening after close. Wrong-passphrase failures also release the lease. |
| Existing output collision used an unbounded read | A very large pre-existing output file could exhaust memory during receipt publication. | Compare expected size and file type before a bounded read. Regression verifies collision rejection without an unbounded `read_bytes` call. |
| Input JSON accepted duplicate names and non-finite values | Ambiguous file interpretation and unnecessary parser attack surface. No demonstrated signature forgery. | Reject duplicate keys, non-finite constants, non-object roots, oversized input and excessive structure. Parser regression tests cover rejection cases. |

The lease coordinates cooperating processes on one local filesystem. It is not protection against administrators, alternate software that ignores it, filesystem aliases, network storage or synchronization-based writers. The lease file contains no secret; do not delete or replace it while the vault is in use.

## Verified locally

49 automated backend tests passed. Coverage includes actual PQC primitive operations, altered signature/header/capsule/ciphertext rejection, distinct recipient private keys, public-contact fingerprint verification, wrong-recipient and unknown-sender rejection, persistent replay rejection, strict expiry, signed receipt binding, restart persistence, failure rollback, revocation, protected policy edits/deletion, live file processing, receipt recovery, parser limits, output collisions and cross-process vault exclusion.

The separate desktop smoke check tests interface construction and inactivity closure. It does not inspect accessibility, packaging across operating systems or full human workflows. The exact planner is checked against 35 small exhaustive allocation cases; it is separate from independent-vault transport and is not a network delivery guarantee.

## Open issues that block sensitive deployment

- Custom envelope and contact/receipt composition has not received an independent protocol review, security proof, interoperability assessment or external penetration test. Standardized primitives do not certify the application.
- Persistent recipient and signing keys have no complete rotation, cryptographic erasure, compromise recovery or distributed revocation lifecycle. No forward secrecy or post-compromise healing is established.
- Replay and revocation protection depend on the current local database. Restoring an old database can resurrect old state. Signed snapshots do not enforce monotonicity or stop rollback.
- Python does not guarantee erasure of immutable key or plaintext copies. Closing the app drops its references; it does not establish protection against RAM acquisition, swap, crash dumps or a compromised OS.
- Host access permissions, full-disk encryption, endpoint patching, clock integrity, backup confidentiality and independent evidence retention have not been verified on the user's deployment devices.
- Source is in a OneDrive workspace. A live database should be on private local storage outside sync folders. Only encrypted exchange files should enter explicitly chosen transfer folders.
- Intake is bounded to ten candidates per scan among the first 500 directory entries, with no long-term retention/quota policy. It is unsuitable for an attacker-flooded shared folder or high-volume unattended service. Polling occurs on the UI thread and can stall on slow storage.
- Atomic publication requires local hard-link support and does not promise durability across all power-loss/filesystem combinations. Receipts attest application acceptance, not a human reading or fulfilling a request.
- Dependency versions are pinned, but a full advisory scan, wheel/hash-locked dependency inventory, signed build/update process and reproducible release process have not been completed.

## Sources consulted

- NIST PQC migration guidance: https://pages.nist.gov/nccoe-migration-post-quantum-cryptography/
- NIST PQC standards overview: https://www.nist.gov/pqc
- PyCA known security limitations: https://cryptography.io/en/stable/limitations/
- PyCA security policy: https://cryptography.io/en/50.0.2/security/

These sources support migration and primitive/runtime limitations. None reviews or endorses this application.
