"""VietQR utilities — bank BIN mapping and QR URL generation."""

from urllib.parse import quote

# Mapping of common Vietnamese bank short codes to VietQR BIN codes.
# Source: https://api.vietqr.io/v2/banks (cached to avoid runtime external calls).
BANK_BIN_MAP: dict[str, str] = {
    "VCB": "970436",    # Vietcombank
    "VIETCOMBANK": "970436",
    "TCB": "970407",    # Techcombank
    "TECHCOMBANK": "970407",
    "MB": "970422",     # MBBank
    "MBB": "970422",
    "MBBANK": "970422",
    "OCB": "970448",    # OCB
    "ACB": "970416",    # ACB
    "VPB": "970432",    # VPBank
    "VPBANK": "970432",
    "BIDV": "970418",   # BIDV
    "VTB": "970415",    # Vietinbank
    "CTG": "970415",
    "VIETINBANK": "970415",
    "AGRI": "970405",   # Agribank
    "AGRIBANK": "970405",
    "SCB": "970429",    # SCB
    "MSB": "970426",    # MSB (Maritime Bank)
    "TPB": "970423",    # TPBank
    "TPBANK": "970423",
    "SHB": "970443",    # SHB
    "VIB": "970441",    # VIB
    "STB": "970403",    # Sacombank
    "SACOMBANK": "970403",
    "HDB": "970437",    # HDBank
    "HDBANK": "970437",
    "SEABANK": "970440",
    "EIB": "970431",    # Eximbank
    "EXIMBANK": "970431",
    "NCB": "970419",
    "ABB": "970425",    # ABBank
    "ABBANK": "970425",
    "BAB": "970409",    # BacABank
    "BACABANK": "970409",
    "CAKE": "546034",   # CAKE by VPBank
    "UBANK": "546035",
    "LBANK": "970449",  # LienViet PostBank
    "LPB": "970449",
    "LIENVIETPOSTBANK": "970449",
    "GPBANK": "970408",
    "VBSP": "999999",   # Vietnam Bank for Social Policies
    "VIETBANK": "970433",
    "BAOVIETBANK": "970438",
    "PVCOMBANK": "970412",
    "KIENLONGBANK": "970452",
    "NAB": "970428",    # Nam A Bank
    "NAMABANK": "970428",
    "SAIGONBANK": "970400",
    "CBBank": "970444",
    "CBBANK": "970444",
    "BIDC": "970445",
    "VRB": "970421",
    "WOORIBANK": "970457",
    "SHINHANBANK": "970424",
    "PUBLICBANK": "970439",
    "INDOVINABANK": "970434",
}


def resolve_bank_bin(bank_short_code: str) -> str | None:
    """Return the VietQR BIN for a given bank short code. Case-insensitive."""
    return BANK_BIN_MAP.get(bank_short_code.upper())


def build_vietqr_url(
    bank_short_code: str,
    account_number: str,
    account_name: str,
    amount: int,
    add_info: str,
    template: str = "compact2",
) -> str | None:
    """Build the VietQR image URL for the given payment details.

    Returns None if the bank short code is not recognised.
    """
    bin_code = resolve_bank_bin(bank_short_code)
    if not bin_code:
        return None
    encoded_name = quote(account_name)
    encoded_info = quote(add_info)
    return (
        f"https://img.vietqr.io/image/{bin_code}-{account_number}-{template}.jpg"
        f"?amount={amount}&addInfo={encoded_info}&accountName={encoded_name}"
    )


def make_payment_content(room_number: str, month: int, year: int) -> str:
    """Generate a standardised transfer content string for a bill.

    SePay/webhook handlers use this same format to match incoming transfers.
    """
    return f"PHONG {room_number} T{month:02d}/{year}"
