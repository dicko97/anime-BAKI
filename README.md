# エラー / ERĀ

Psihološki anime triler u osam epizoda po 20 ± 2 minuta. Dečak na Božićno veče izgubi porodicu u napadu bande sa maskama zečeva. Dvanaest godina kasnije neko ubije i baku koja ga je podigla i uzme novac za njihovu kuću. Te noći u njemu proradi moć: dok nekoga dodiruje, bira šta će taj da vidi. Kreće po krivce i usput postaje zli lik.

## Uzorak 02: „Božićno veče" (početak prve epizode)

[`uzorci/uzorak02_bozicno_vece.mp4`](uzorci/uzorak02_bozicno_vece.mp4): 73 sekunde, 1344×768, 24 fps, japanski glas i srpski titl. Prvih 1:55 scenarija: porodica u tržnom centru, razglas, mrak, banda, majka koja štiti decu i Erin prvi glitch. Čuju se pucnji i ima naglih bljeskova.

## Uzorak 01: „Povratak u stan" (kraj prve epizode)

[`uzorci/uzorak01_povratak_u_stan.mp4`](uzorci/uzorak01_povratak_u_stan.mp4): 62 sekunde, 1344×768, 24 fps, japanski glas i srpski titl. Ovo je verzija 3: prvo što Erā ugleda je prazna kutija, a moć otkriva kroz viziju u kojoj njegova senka dodirne čoveka i čovek počne da se raspada. Ima naglih bljeskova i treperenja slike. Znak „HeyGen" u uglu dolazi od besplatnog paketa kojim su pravljeni snimci.

## Produkcijski paket

| Fajl | Sadržaj |
|---|---|
| [`paket/01-biblija-lika.md`](paket/01-biblija-lika.md) | Lik, porodica, moć i biografija, i šta dolazi iz scenarija |
| [`paket/02-serijal.md`](paket/02-serijal.md) | Logline, tok sezone i svih osam epizoda |
| [`paket/03-epizoda-01.md`](paket/03-epizoda-01.md) | Prva epizoda po scenariju, šest činova sa replikama na tri jezika |
| [`paket/04-storyboard.md`](paket/04-storyboard.md) | Storyboard uzoraka 02 i 01, i scena sa prolazom iz treće epizode |
| [`paket/05-promptovi.md`](paket/05-promptovi.md) | Promptovi za slike |

Oznaka `[RADNI IZBOR]` stoji uz odluke kojih nema u scenariju ni u promptovima.

## Slike

U [`slike/`](slike) su kadrovi uzorka 02 (`b*`), ključni kadrovi uzorka 01 (`k*`, `v*`) i skice za treću epizodu (`s*`): prolaznik, izlog i voz.

## Montaža

Za svaki uzorak postoje dve skripte u [`montaza/`](montaza): `*_montaza.py` slaže sliku i titlove, a `*_zvuk.py` pravi glasove i miks. `uzorak02_izrezi.py` iseca likove sa listova. Potrebni su Python, NumPy, Pillow, OpenCV i ffmpeg, a za uzorak 02 i Open JTalk. Izvorni snimci i crteži navedeni su na vrhu svake skripte i nisu svi u repozitorijumu.

## Potpisi

- Glasovi su sintetički. „Mei" (MMDAgent) i „NIT ATR503 M001", oba Nagoya Institute of Technology, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), obrađeni za ovaj projekat. U uzorku 01 tako je napravljen samo šapat 「見ろ」.
- „Tiha noć" je melodija F. K. Grubera iz 1818. i javno je dobro. Muzička kutija je sintetizovana u skripti.
- Slike su napravljene AI alatima.
