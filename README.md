# Aegis Relay v0.8

## Internal review and operationalization

Read **SECURITY-REVIEW.md** for reviewed boundaries, fixed findings, evidence and remaining blockers. Read **OPERATIONS.md** for a two-endpoint synthetic-data pilot, failure response and sensitive-use approval gates. This review was performed by the same assistant that authored the code; it is not independent assurance.

v0.8 enforces a cooperating-process exclusive vault lease, bounds reads when checking an existing output file, and strictly rejects ambiguous/oversized JSON input. Run `python preflight.py --vault YOUR_LOCAL_VAULT_PATH` for runtime and source-integrity inventory plus real PQC primitive self-tests. The command deliberately returns exit code 2 with a sensitive-use non-approval decision; it does not test host access permissions or replace a security assessment.

## New in v0.7: contact containment and unattended-vault protection

Use **Manage / revoke contacts** in the exchange window to revoke a compromised or lost-device contact. Revocation persists across restarts and blocks new sends, incoming acceptance, recipient acknowledgments, and pending automatic receipt publication. Historical inbox messages remain readable. Re-enrolling the same public card cannot silently undo revocation. Explicit reactivation requires re-entering the independently verified fingerprint; a compromised key should remain revoked, with a fresh independently provisioned vault enrolled instead.

Contact policies are AES-GCM protected with per-contact associated data. A missing or altered policy blocks that contact. Missing policy initialization markers on existing policy tables stop initialization rather than silently resetting trust. Revocation and its audit record are committed in one transaction. This is local containment; it does not broadcast revocations, rotate remote keys, invalidate already exported ciphertext or erase files held by another party. Previously exported signed receipts remain historical evidence.

**Lock vault & close** closes application windows, stops their event loop and removes application-held cipher, signer and exchange-key references. The main application and live demo also close after five minutes without keyboard/click activity; polling and file arrivals do not reset that timer. Reopen the persistent vault and enter its passphrase to resume. An inactivity lock discards unsaved composer text; a demo's temporary state is lost when it closes. Plaintext widgets are destroyed on close. Python and the OS do not guarantee zeroization of memory copies, swap or crash dumps.

Expired or future-dated transfer rejections now report local time and signed sender timestamps to help diagnose device-clock mismatch. The receiver still rejects them; it does not relax the validity window automatically.

Trust-policy encryption is not protection against a fully compromised host or replacement/rollback of the entire database and its schema. Preserve independently trusted signed evidence and backups. Local inactivity lock is not an OS screen lock or hardware enclave. Contact revocation is not post-compromise healing.

Verification: `python -m unittest -v` for backend tests; `python ui_smoke.py` for desktop construction and automatic idle-lock behavior.

## New in v0.6: live folder delivery

Double-click **Start-Live-Demo.cmd** for an interactive two-vault demonstration using actual ML-KEM/ML-DSA operations and actual local file intake. Send requests, pause/resume delivery, inject a malformed file, and watch pending/received/acknowledged/rejected counts update every second. The demo creates independent temporary vaults, enrolls test contacts through its own trusted harness, and exchanges only synthetic support messages locally. No external messages are sent. Keys and temporary files disappear when closed.

For persistent operation, open **Independent vault exchange** in the regular app. Choose an incoming folder and optionally a separate folder for automatically publishing recipient receipts, then select **Start live intake**. Polling runs every two seconds while the window is open. Importing contacts still requires explicit independent fingerprint verification; the monitor never trusts public cards automatically.

Intake waits until a file has the same size and modification time across two observations. A persistent SHA-256 content ledger avoids repeated processing. Accepted messages are stored encrypted, receipt writes retry after output failures, and already accepted envelopes are reconciled against their exact stored contents after a restart. Rejected files are recorded with reasons and left untouched. After resolving a problem such as missing contact enrollment, use **Retry rejected files**. The UI displays the latest 100 intake records; it does not silently delete source files.

Outgoing files and automatic receipts use a temporary file, flush/fsync, and atomic hard-link publication that refuses overwrites. This requires a filesystem supporting hard links, such as local NTFS. Some synchronized/network/removable folders do not support this; use local folders and transfer files separately if publication fails. Receipt-output collisions remain pending rather than replacing existing files. Monitoring processes at most ten candidates per tick among the first 500 directory entries enumerated, and accepts JSON files up to 250 KB. Keep intake folders dedicated and below that entry limit. Polling can be delayed by slow storage or crypto operations; it is not a real-time service.

Folder selection and enabling the monitor authorize local processing and receipt writes in those folders. The monitor does not configure a remote connection or file synchronization. A third-party synchronized folder has its own privacy and delivery properties. Pause monitoring before changing folders. Original transfer history and intake records persist in the vault, but folder configuration must be selected again after restarting. No background service runs when the application is closed.

## New in v0.5: independent vault exchange

The new **Independent vault exchange** window supports real offline encrypted file exchange between separate vaults with different passphrases. It uses the same ML-KEM-768, ML-DSA-65 and AES-256-GCM primitives. Recipient private keys stay in the recipient vault; the sender needs only a public contact card. This file-based path is separate from the original local delivery simulation and its continuity planner.

### Two-vault walkthrough

1. Open `Start-Aegis.cmd`, create/unlock your persistent vault, and select **Independent vault exchange**.
2. Open `Start-Second-Vault.cmd` to create/unlock a distinct `second-vault.sqlite3`. Use a different passphrase. This can also run on another computer after copying the project and installing requirements.
3. In each exchange window choose **Export my public card**. Exchange the public JSON cards. Compare the full 64-character fingerprints over an independently trusted channel, such as in person. A card's own fingerprint is not evidence of its owner's identity.
4. Select **Enroll verified contact** in each window and enter the fingerprint independently obtained for the other vault. Cards bind recipient encryption and sender signing public keys with a self-signature. Manual pinning supplies identity trust.
5. Select the contact, type a message, and choose **Encrypt to selected contact**. Move the resulting encrypted JSON file to the recipient, for example using removable media. No server is involved.
6. The recipient chooses **Import encrypted message**. The application rejects unknown senders, wrong recipients, altered ciphertext/signatures, expired timestamps and previously recorded transfer IDs. Accepted plaintext is re-encrypted under the local vault key before storage.
7. Select the incoming row to read it or export its signed receipt. Move the receipt back to the sender and choose **Import signed receipt**. The sender verifies the recipient signature and the exact encrypted-envelope hash before recording acknowledgment.

Use **Re-export selected transfer** to recover a file after an export/write problem. Acceptance, encrypted inbox persistence and audit recording share one SQLite transaction. Sender state `exported` means an encrypted transfer record was prepared; it does not prove the file was copied successfully. Only a valid imported recipient receipt changes it to `acknowledged`. A receipt proves vault acceptance, not that a human read or acted on the message.

Limits: UTF-8 text up to 65536 bytes, input exchange JSON files up to 250 KB, message lifetime up to seven days (UI uses one hour), and correctly synchronized device clocks. Public routing fingerprints, times, sizes and identifiers remain visible. Contact revocation is local; key rotation is not implemented. There is no network listener, anti-rollback hardware, forward secrecy or post-compromise healing. Live folder intake automates local file delivery while enabled. Private keys remain in process memory while unlocked. The protocol composition remains experimental and has not received external security review or novelty assessment.

Temporary demo vaults are suitable for exploring controls; their identities disappear when closed. Use persistent vaults for repeatable file exchange.

## New in v0.4: post-quantum envelopes and evidence

New messages use ML-KEM-768 to encapsulate a fresh recipient secret, HKDF-SHA384 to derive an AES-256-GCM message key bound to the header, and ML-DSA-65 to sign the complete header, capsule, nonce and ciphertext with an application context. The receiver checks its locally pinned signing identity before decapsulation. This experimental composition is not a standardized or independently audited messaging protocol.

Separate recipient ML-KEM private seeds and the local ML-DSA signing seed are AES-GCM wrapped under the passphrase-derived vault key, with key names authenticated as associated data. All keys remain inside one local vault. Existing version-1 records retain their original AES-only protection. The security status dialog reports envelope version counts and the signing identity fingerprint.

Each new message adds a 1088-byte ML-KEM capsule and a 3309-byte ML-DSA signature before Base64/JSON expansion. Typical short envelopes exceed 6 KB. Scheduling counts actual sizes; default delivery capacity is 16384 bytes and planner capacity is 8192 bytes per window.

Export PQC-signed evidence and verify against a signer fingerprint previously obtained through a trusted independent channel:

```powershell
python verify_evidence.py pqc-signed-evidence.json YOUR_PINNED_SHA256_FINGERPRINT
```

The verifier checks the ML-DSA signature against that pinned fingerprint. Copying a fingerprint only from the untrusted evidence file does not establish trust. Signatures authenticate snapshots, not completeness, freshness, external time or rollback resistance. Preserve trusted signed snapshots separately. The internal audit chain remains unkeyed.

## New in v0.3: continuity intelligence

Open the continuity intelligence lab to allocate queued messages to future delivery windows before their deadlines. Enter bytes per window, spacing in seconds, and window count. The lab compares baseline capacity, double capacity, and loss of the first window, with a graphical comparison and explanations for unscheduled messages. This is read-only; use existing delivery controls separately for simulated execution.

The bounded exact solver maximizes urgent delivery count, then standard count, then bulk count. It handles indivisible encrypted envelopes and uses authenticated actual envelope sizes. This objective can prefer two small urgent messages over one large urgent message. It does not assess medical or operational importance beyond the priorities supplied by the user.

Limits: 12 queued messages, 1–6 windows, and 60,000 search states per scenario. If the search bound is reached, analysis stops without an optimality claim. Assumed capacity is bytes available for serialized envelopes; other transport overhead, retries, fragmentation and acknowledgment latency are not modeled. No world-first or patent novelty claim has been established.

Export an analysis and reproduce its feasibility and optimal priority counts independently of the vault:

```powershell
python verify_analysis.py continuity-analysis.json
```

The report contains authenticated input snapshots from the unlocked vault, SHA-256 input hashes, allocations and blocking explanations. Exported hashes are unkeyed; someone can replace inputs and recompute them. The independent command verifies consistency with the supplied model, not its origin or future real delivery. Message bodies and vault keys are excluded from analysis exports.

Launch directly into the demonstration lab with `python app.py --demo --lab`. Close the temporary demo to discard its state; the persistent vault remains separate.

## New in v0.2

Authenticated message inspection without consuming a receipt; cancellation of queued messages; non-mutating byte-budget delivery previews; event timeline and audit verification dialogs; packet quarantine before scheduling; delivery blocked on an invalid audit chain; actual authenticated envelope size enforced even if stored size metadata is changed.

Double-click `Start-Demo.cmd` for a temporary in-memory demo containing three sample support messages. It needs no password and saves nothing when closed. Use `Start-Aegis.cmd` for the persistent passphrase-protected vault. Delivery remains a local simulation in both modes.

A working local desktop research prototype for encrypted message continuity during intermittent connectivity. Intended first use: disaster response teams that must preserve urgent support requests through outages.

## Run on Windows

Requires Python 3.11+ with Tk and the cryptography package.

```powershell
cd "C:\Users\bhuva\OneDrive\Documents\ChatGPT\NULLMESH v0\aegis-relay"
python -m pip install -r requirements.txt
python app.py
```

Or double-click `Start-Aegis.cmd` after installing dependencies. Create a passphrase of at least 12 characters. Reuse it to unlock the same vault. Forgotten passphrases cannot be recovered.

Compose several messages, choose priority and lifetime, and queue them while offline. Enable the simulated link and run a delivery window with a byte budget. Urgent messages are considered first, then earliest expiry. Messages too large for the remaining budget stay queued; smaller messages may fit. Restart to verify persistence. Export the audit evidence as JSON.

## Implemented engineering

- AES-256-GCM encryption using a fresh random 96-bit nonce per message and authenticated routing metadata.
- Passphrase-derived vault key using scrypt, independent random vault salt, and encrypted unlock check.
- SQLite WAL queue, persistent recipient replay receipts, deadline expiry, and byte-budget scheduling using actual serialized envelope size.
- Atomic simulated acceptance and acknowledgment, with rollback on failure.
- SHA-256 linked audit events, chain verification, and portable JSON evidence export.
- Desktop UI displaying actual queue state. No cloud, API keys, or accounts required.

## Trust boundaries and limitations

The original queue and its offline/online switch remain a single-vault delivery simulation. The v0.5 exchange window is a separate real encrypted file workflow between independent vaults with manually pinned contacts and signed acceptance receipts. It has no automatic network transport, centralized identity service or multi-process coordination. Do not open the same vault in concurrent processes.

Message bodies are encrypted; recipients, priorities, timestamps, sizes and audit metadata are visible. Keys remain in process memory while unlocked. Python does not guarantee memory zeroization. The vault has no forward secrecy or post-compromise healing. ML-DSA signatures bind new messages to the locally pinned signing key; external sender identity remains unenrolled. Passphrase strength and host security remain essential; PQC does not prevent password guessing or protect an already compromised host.

The local unkeyed audit chain detects inconsistent edits but cannot prevent an attacker from rewriting the whole chain or truncating it. Store exported head hashes independently for a limited comparison anchor. This application is not military-certified, independently audited, unhackable, or proven novel.

## Differences from the supplied blueprint

The supplied Rust sample is a concept, not a complete secure protocol. A symmetric chain alone cannot recover security after its current state is compromised; recovery requires fresh secret material. It also needs authenticated session setup, directional keys, replay handling, loss/reordering semantics, bounded skipped-key storage, and crash-safe state management. Rust memory safety does not create a hardware enclave. Legacy Kyber/Dilithium crate names do not establish conformance to final ML-KEM/ML-DSA standards.

Future work: reviewed endpoint lifecycle with rotation/revocation, established authenticated network transport, external audit anchoring and adversarial protocol review before field use. Using standardized algorithms does not imply that this application or its cryptographic module has received FIPS certification.

## Verification

```powershell
python -m unittest -v
```

Tests cover restart persistence, offline queueing, authenticated metadata, replay rejection, priority/budget scheduling, expiry, wrong passphrases, audit edits and atomic rollback on acknowledgment failure.

## Primary references

- NIST FIPS 203, ML-KEM: https://csrc.nist.gov/pubs/fips/203/final
- PyCA ML-KEM: https://cryptography.io/en/50.0.2/hazmat/primitives/asymmetric/mlkem/
- PyCA ML-DSA: https://cryptography.io/en/50.0.2/hazmat/primitives/asymmetric/mldsa/
- PyCA authenticated encryption: https://cryptography.io/en/latest/hazmat/primitives/aead/

These references describe primitives and standards; they do not certify this application.
