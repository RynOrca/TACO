"""TLS 加密：给「客户端（桥/命令行） ↔ 服务端」这条 TCP 链路加一层传输层加密。

设计取舍：
  - 浏览器 ↔ 本地桥仍是 ws://（只监听 127.0.0.1，回环不外露），
    真正需要加密的是桥 ↔ 服务端这段跨进程/可能跨机器的 TCP。
  - 服务端首次启动若证书不存在，用 cryptography 自动生成一张自签证书，
    免去用户手动 openssl 的步骤；生成失败则退回明文并在日志里明确提示。
  - 客户端默认「只加密、不校验证书」（CHAT_TLS_VERIFY=0），
    以免自签证书在跨机/换 IP 演示时因 SAN 不匹配连不上；
    需要严格校验时把 CHAT_TLS_VERIFY=1，并把同一张证书当 CA 用。
"""

import datetime
import ipaddress
from pathlib import Path

# 证书有效期（天）
CERT_VALID_DAYS = 3650


def ensure_certificate(cert_path: Path, key_path: Path,
                       common_name: str = "TACO-server", log=print) -> None:
    """证书或私钥缺任意一个就重新生成一张自签证书（仅本机自用）。"""
    cert_path, key_path = Path(cert_path), Path(key_path)
    if cert_path.is_file() and key_path.is_file():
        return

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    log(f"[TLS] 未找到证书，正在生成自签证书：{cert_path}")
    cert_path.parent.mkdir(parents=True, exist_ok=True)

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, common_name),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "TACO Course Design"),
    ])
    now = datetime.datetime.now(datetime.timezone.utc)
    # SAN 同时覆盖 localhost 和 127.0.0.1，客户端用这两种方式连都能通过校验
    san = x509.SubjectAlternativeName([
        x509.DNSName("localhost"),
        x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
    ])
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=CERT_VALID_DAYS))
        .add_extension(san, critical=False)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )

    key_path.write_bytes(key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ))
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    log(f"[TLS] 自签证书已生成（有效期 {CERT_VALID_DAYS} 天）")


def build_server_context(cert_path: Path, key_path: Path, log=print):
    """服务端 SSLContext：服务端身份 + 握手。"""
    import ssl

    ensure_certificate(Path(cert_path), Path(key_path), log=log)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))
    return ctx


def build_client_context(verify: bool, cert_path: Path):
    """客户端 SSLContext。

    verify=True  : 用服务端同一张自签证书当 CA 严格校验（主机名也校验）。
    verify=False : 只加密不校验（默认；跨机/换 IP 演示时最省事）。
    """
    import ssl

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    if verify:
        cert_path = Path(cert_path)
        if cert_path.is_file():
            ctx.load_verify_locations(cafile=str(cert_path))
        ctx.check_hostname = True
        ctx.verify_mode = ssl.CERT_REQUIRED
    else:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return ctx
