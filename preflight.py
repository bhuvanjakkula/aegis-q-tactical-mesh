"""Read-only environment report. This is not deployment approval or certification."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import cryptography
from cryptography.hazmat.backends.openssl.backend import backend
import pqc


def inspect_environment(vault_path):
    target = Path(vault_path).resolve()
    key = pqc.MLKEM768PrivateKey.generate()
    secret,capsule = key.public_key().encapsulate()
    kem_ok = key.decapsulate(capsule) == secret
    signing = pqc.MLDSA65PrivateKey.generate()
    signed = signing.sign(b'AEGIS-PREFLIGHT',b'AEGIS-PREFLIGHT-V1')
    signing.public_key().verify(signed,b'AEGIS-PREFLIGHT',b'AEGIS-PREFLIGHT-V1')
    source = Path(__file__).parent
    hashes = {file.name:hashlib.sha256(file.read_bytes()).hexdigest()
              for file in sorted(source.glob('*.py'))}
    synced = any(p.lower().startswith(('onedrive','dropbox')) for p in target.parts)
    return dict(version='0.8',decision='NOT_APPROVED_FOR_SENSITIVE_USE',
                runtime=dict(python=platform.python_version(),cryptography=cryptography.__version__,openssl=backend.openssl_version_text()),
                primitive_selftests=dict(mlkem768=kem_ok,mldsa65=True),
                target=dict(path=str(target),exists=target.exists(),parent_exists=target.parent.is_dir(),
                            recognized_sync_path=synced,note='Path heuristic only; arbitrary synchronization tools cannot be detected.'),
                source_sha256=hashes,
                blockers=['Independent review of protocol composition and implementation not completed.',
                          'No independently enforced anti-rollback or key-rotation lifecycle.',
                          'Host ACLs, disk encryption, patching, clock synchronization and recovery procedures not verified.',
                          'Dependency advisory and supply-chain review not completed.',
                          *(['Live vault path appears synchronized; select private local storage.'] if synced else [])],
                scope='Does not open or decrypt the target vault, modify its files, scan vulnerabilities, certify compliance or prove production readiness.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault',required=True)
    args = parser.parse_args()
    print(json.dumps(inspect_environment(args.vault),indent=2))
    raise SystemExit(2)
