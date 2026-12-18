"""Komut satırı yönetim araçları.

İlk admin hesabını vermek için (hesap önce siteden kayıt olunarak açılmalı):
    python -m server.yonetim admin-yap ornek@eposta.com
Admin yetkisini geri almak için:
    python -m server.yonetim kullanici-yap ornek@eposta.com
"""
import argparse
import sys

from sqlalchemy import select

from server.veritabani import Kullanici, OturumAc


def rol_ver(eposta: str, rol: str) -> int:
    with OturumAc.begin() as oturum:
        kullanici = oturum.scalars(select(Kullanici).where(Kullanici.eposta == eposta.strip().lower())).first()
        if kullanici is None:
            print(f"Bu e-postayla kayıtlı hesap yok: {eposta}", file=sys.stderr)
            return 1
        kullanici.rol = rol
        print(f"{kullanici.ad} <{kullanici.eposta}> artık {rol}.")
        return 0


def main(argv: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(prog="python -m server.yonetim", description="WattSmell yönetim komutları")
    alt = ayristirici.add_subparsers(dest="komut", required=True)
    for komut, aciklama in [("admin-yap", "Kullanıcıya admin rolü ver"), ("kullanici-yap", "Admin rolünü geri al")]:
        alt.add_parser(komut, help=aciklama).add_argument("eposta")
    args = ayristirici.parse_args(argv)
    return rol_ver(args.eposta, "admin" if args.komut == "admin-yap" else "user")


if __name__ == "__main__":
    raise SystemExit(main())
