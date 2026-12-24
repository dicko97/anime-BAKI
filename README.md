# エラー / ERĀ

Psihološki anime triler u osam epizoda po 20 ± 2 minuta. Erā zatekne praznu kutiju u kojoj je čuvao sav novac, a pored nje baku na podu. Te noći dobije moć: dok nekoga dodiruje, bira šta će taj da vidi. Kreće da nađe krivca i usput postaje zli lik.

## Uzorak 01: „Povratak u stan"

[`uzorci/uzorak01_povratak_u_stan.mp4`](uzorci/uzorak01_povratak_u_stan.mp4): 62 sekunde, 1344×768, 24 fps, japanski glas i srpski titl. Ovo je verzija 3: prvo što Erā ugleda je prazna kutija, a moć otkriva kroz viziju u kojoj njegova senka dodirne čoveka i čovek počne da se raspada. Ima naglih bljeskova i treperenja slike. Znak „HeyGen" u uglu dolazi od besplatnog paketa kojim su pravljeni snimci.

## Produkcijski paket

| Fajl | Sadržaj |
|---|---|
| [`paket/01-biblija-lika.md`](paket/01-biblija-lika.md) | Lik, biografija, drugi glas, šta je zadržano iz prvobitnih promptova |
| [`paket/02-serijal.md`](paket/02-serijal.md) | Logline, tok sezone i svih osam epizoda |
| [`paket/03-epizoda-01.md`](paket/03-epizoda-01.md) | Prva epizoda minut po minut |
| [`paket/04-storyboard.md`](paket/04-storyboard.md) | Storyboard uzorka 01 i predlog za uzorak 02 |
| [`paket/05-promptovi.md`](paket/05-promptovi.md) | Promptovi za slike |

Oznaka `[RADNI IZBOR]` stoji uz odluke kojih nije bilo u promptovima.

## Slike

U [`slike/`](slike) su ključni kadrovi uzorka 01 (`k*`), kadrovi verzija 2 i 3 (`v*`) i skice za sledeće scene (`s*`): prolaznik, izlog i voz.

## Montaža

[`montaza/uzorak01_montaza.py`](montaza/uzorak01_montaza.py) slaže sliku i titlove, a [`montaza/uzorak01_zvuk.py`](montaza/uzorak01_zvuk.py) pravi miks. Potrebni su Python, NumPy, Pillow, OpenCV i ffmpeg, kao i izvorni snimci navedeni na vrhu svake skripte. Oni nisu u repozitorijumu.

Šapat 「見ろ」 napravljen je programom [pyopenjtalk-plus](https://pypi.org/project/pyopenjtalk-plus/) i glasom „Mei" (Nagoya Institute of Technology, MMDAgent, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)), a zatim je izmenjen: oduzet mu je ton i spuštena visina.
