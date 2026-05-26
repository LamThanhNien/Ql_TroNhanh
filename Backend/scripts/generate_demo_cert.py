"""Generate a self-signed PKCS#12 (.p12) cert for digital-signature demo.

Output: ``Backend/certs/demo-landlord.p12`` + ``Backend/certs/demo-landlord.txt``
(plain-text companion with the password and metadata, gitignored).

Usage (from repo root):

    python Backend/scripts/generate_demo_cert.py
    python Backend/scripts/generate_demo_cert.py --cn "Nguyen Van A" --password "mypw"

Then upload through the UI:  Settings → Chứng thư số → Upload .p12 +
enter the password printed below.
"""

from __future__ import annotations

import argparse
import datetime
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID


def build_cert(
    cn: str,
    org: str,
    country: str,
    days_valid: int,
) -> tuple[rsa.RSAPrivateKey, x509.Certificate]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, country),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, org),
        x509.NameAttribute(NameOID.COMMON_NAME, cn),
    ])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(days=days_valid))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=True,
                key_encipherment=True,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([
                x509.ExtendedKeyUsageOID.CLIENT_AUTH,
                x509.ExtendedKeyUsageOID.EMAIL_PROTECTION,
            ]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    return key, cert


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cn", default="Landlord Demo")
    parser.add_argument("--org", default="QuanLyTro Demo")
    parser.add_argument("--country", default="VN")
    parser.add_argument("--days", type=int, default=825)
    parser.add_argument("--password", default="demo1234")
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parents[1] / "certs" / "demo-landlord.p12"),
    )
    args = parser.parse_args()

    key, cert = build_cert(args.cn, args.org, args.country, args.days)

    out_p12 = Path(args.out)
    out_p12.parent.mkdir(parents=True, exist_ok=True)

    encryption = serialization.BestAvailableEncryption(args.password.encode("utf-8"))
    p12_bytes = pkcs12.serialize_key_and_certificates(
        name=args.cn.encode("utf-8"),
        key=key,
        cert=cert,
        cas=None,
        encryption_algorithm=encryption,
    )
    out_p12.write_bytes(p12_bytes)

    info = (
        f"file: {out_p12.name}\n"
        f"password: {args.password}\n"
        f"CN: {args.cn}\n"
        f"O: {args.org}\n"
        f"C: {args.country}\n"
        f"serial: {cert.serial_number:x}\n"
        f"valid_from: {cert.not_valid_before_utc.isoformat()}\n"
        f"valid_to: {cert.not_valid_after_utc.isoformat()}\n"
    )
    (out_p12.with_suffix(".txt")).write_text(info, encoding="utf-8")

    print(f"OK — wrote {out_p12}")
    print(info)


if __name__ == "__main__":
    main()
