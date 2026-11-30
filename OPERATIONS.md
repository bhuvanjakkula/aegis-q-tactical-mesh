# Operationalization runbook — supervised pilot

This runbook describes a controlled synthetic-data pilot, not approval for sensitive deployment. Read SECURITY-REVIEW.md first. Assign a pilot owner who can stop processing and a security reviewer who did not implement the protocol. Record the devices, software release and intended data classification before beginning.

## 1. Prepare two endpoints

Use patched, separately controlled Windows user accounts/devices with working OS screen locks. Have the endpoint administrator verify full-disk encryption, directory access permissions, clock synchronization and endpoint protection. This project does not validate those settings. Use one process per vault. Do not share passphrases, copy private vaults between operators, or use a synchronized folder as the live vault directory.

After installing the pinned requirements, select a private local directory. Example for an operator to run in PowerShell:

```powershell
New-Item -ItemType Directory -Force "$env:LOCALAPPDATA\AegisRelay"
python preflight.py --vault "$env:LOCALAPPDATA\AegisRelay\vault.sqlite3" > preflight-report.json
python app.py --vault "$env:LOCALAPPDATA\AegisRelay\vault.sqlite3" --exchange
```

Run these from the project directory. `preflight.py` intentionally exits with status 2 and reports `NOT_APPROVED_FOR_SENSITIVE_USE`; its primitive self-tests and source hashes are evidence, not deployment approval. It does not create or unlock the vault. The path's privacy and sync status require manual verification. Use a different private directory/vault on the second endpoint. Demo mode does not provide persistent identity.

## 2. Establish identity and file flow

Export public cards from both vaults. Compare full fingerprints in person or using another independently trusted channel. Record which person/device each fingerprint represents and enroll only those verified cards. Use distinct, dedicated incoming and receipt-output directories. The monitor writes receipts into the output directory chosen by the operator. Choose the transfer mechanism explicitly: local/removable media for the pilot, with no assumption that cloud sync delivers confidentially or reliably.

## 3. Run acceptance exercises

Use synthetic messages only. Verify these on both endpoints:

1. Send a message; verify recipient plaintext and sender acknowledgment against the exact file.
2. Resubmit the same file; verify no second inbox record is created.
3. Alter ciphertext; verify rejection and no acceptance receipt.
4. Pause monitoring, enqueue several files, resume and verify eventual status changes.
5. Make receipt output temporarily unavailable; verify pending status and recovery without duplicate message acceptance.
6. Revoke the sender; verify new messages and pending receipts are blocked across restart.
7. Leave the application idle or lock manually; verify all windows close and reopening requires the passphrase.
8. Try opening the same vault in another process; verify exclusive-lease rejection.
9. Test a deliberately expired synthetic message and a future-dated test in a non-production test harness; verify timestamp diagnostics. Do not change a real endpoint's system clock just to test the application.

Keep signed evidence snapshots with independently recorded signer fingerprints. Record source SHA-256 values, runtime versions, test results, failures, operator actions and timestamps. Never put real passphrases or private-key seeds into reports.

## 4. Failure and incident response

- Invalid audit chain, missing trust-policy data or repeated malformed files: stop intake, preserve a closed-vault copy and relevant encrypted files, and investigate. Do not reset records to force a green status.
- Suspected lost/compromised contact: revoke locally on every peer that trusts it. This is a manual distribution process. Do not reactivate the compromised key; provision a new independent vault and verify its new card through a trusted channel.
- Wrong clocks: pause intake and have the administrator correct time through the organization's approved method. Do not bypass expiry or edit signed headers.
- Output failures: preserve pending transfers, correct disk/folder access or collisions, and retry. A prepared export is not evidence of delivery.
- Before backup: close the vault. Keep an encrypted backup under a documented restricted-access process, preserving the matching application version. Test restore on a separate isolated test path. Restores can roll back replay/revocation state; a restored vault must remain offline until those states are reconciled from independently trusted records. There is no automated safe-restore procedure implemented here.

## 5. Gate for sensitive operations

The accountable security owner must obtain an independent review of this exact version, resolve protocol and implementation findings, define and validate key rotation/recovery and anti-rollback requirements, complete dependency/build assurance, test durability on target devices, and approve a documented operating and incident-response process. Re-run validation after changes. If those requirements cannot be met, use an independently reviewed existing communications product for sensitive traffic rather than treating this pilot as certified.
