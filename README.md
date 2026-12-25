# エラー / ERĀ

Psihološki anime triler u osam epizoda po 20 ± 2 minuta. Dečak na Božićno veče izgubi porodicu u napadu bande sa maskama zečeva. Dvanaest godina kasnije neko ubije i baku koja ga je podigla i uzme novac za njihovu kuću. Te noći u njemu proradi moć: dok nekoga dodiruje, bira šta će taj da vidi. Kreće po krivce i usput postaje zli lik.

## Prva epizoda, prvi čin: „Božićno veče"

[`uzorci/cin1_bozicno_vece.mp4`](uzorci/cin1_bozicno_vece.mp4): 4 minuta i 34 sekunde, 1920×1080, 24 fps, japanski glas i srpski titl. Ceo prvi čin po scenariju, od 00:00 do 04:30, pa naslov epizode. Porodica u tržnom centru, razglas, banda sa maskama zečeva, otac ustaje, majka beži sa decom, helikopter i inspektor. Čuju se pucnji i ima naglih bljeskova.

Pokret je crtan po fazama, kao u klasičnom animeu: hod i trčanje imaju svoje crteže, a lica se menjaju samo novim crtežom. Od ovog čina pa nadalje epizoda se radi po činovima, ne više po uzorcima od jednog minuta.

## Uzorak 01: „Povratak u stan" (kraj prve epizode)

[`uzorci/uzorak01_povratak_u_stan.mp4`](uzorci/uzorak01_povratak_u_stan.mp4): 62 sekunde, 1344×768, 24 fps, japanski glas i srpski titl. Ovo je verzija 3: prvo što Erā ugleda je prazna kutija, a moć otkriva kroz viziju u kojoj njegova senka dodirne čoveka i čovek počne da se raspada. Ima naglih bljeskova i treperenja slike. Znak „HeyGen" u uglu dolazi od besplatnog paketa kojim su pravljeni snimci.

## Produkcijski paket

| Fajl | Sadržaj |
|---|---|
| [`paket/01-biblija-lika.md`](paket/01-biblija-lika.md) | Lik, porodica, moć i biografija, i šta dolazi iz scenarija |
| [`paket/02-serijal.md`](paket/02-serijal.md) | Logline, tok sezone i svih osam epizoda |
| [`paket/03-epizoda-01.md`](paket/03-epizoda-01.md) | Prva epizoda po scenariju, šest činova sa replikama na tri jezika |
| [`paket/04-storyboard.md`](paket/04-storyboard.md) | Storyboard prvog čina (54 kadra) i uzorka 01, i scena sa prolazom iz treće epizode |
| [`paket/05-promptovi.md`](paket/05-promptovi.md) | Promptovi za slike |

Oznaka `[RADNI IZBOR]` stoji uz odluke kojih nema u scenariju ni u promptovima.

## Slike

U [`slike/`](slike) su kadrovi prvog čina ([`slike/cin1/`](slike/cin1), po jedan iz svakog kadra), ključni kadrovi uzorka 01 (`k*`, `v*`), prva verzija božićne večeri (`b*`) i skice za treću epizodu (`s*`): prolaznik, izlog i voz.

## Montaža

Prvi čin je u [`montaza/cin1/`](montaza/cin1):

| Fajl | Šta radi |
|---|---|
| `motor.py` | Kamera, svetlo, senke, dim, sneg, glitch i smenjivanje crteža |
| `s1.py` do `s4.py` | Svih 54 kadra, svaki kao jedna funkcija |
| `cin1_montaza.py` | Pušta kadrove i pravi pregledne sličice |
| `zalat.py`, `cin1_zvuk.py` | Glasovi, muzika, efekti, miks i titl. Zvuk se vezuje za događaje koje su kadrovi upisali |
| `cin1_sklop.sh` | Spaja sliku, zvuk i titl u video |

Za uzorke 01 i 02 postoje po dve skripte: `*_montaza.py` slaže sliku i titlove, a `*_zvuk.py` pravi glasove i miks. `uzorak02_izrezi.py` iseca likove sa listova. Potrebni su Python, NumPy, SciPy, Pillow, OpenCV i ffmpeg. Izvorni snimci, crteži, glasovi i muzika navedeni su na vrhu svake skripte i nisu svi u repozitorijumu.

## Starija verzija za poređenje

[`uzorci/uzorak02_bozicno_vece.mp4`](uzorci/uzorak02_bozicno_vece.mp4): uzorak 02, prvih 1:55 scenarija sabijeno u 73 sekunde. Zamenio ga je ceo prvi čin.

## Potpisi

- **Glasovi u prvom činu** su sintetički, model [Kokoro-82M](https://github.com/hexgrad/kokoro) (hexgrad, Apache 2.0), sa promenjenom visinom i bojom za svaku ulogu. Deo japanskih glasova tog modela učen je na čitanjima spikera televizije [Television Nishinippon (TNC)](https://www.tnc.co.jp/) iz zbirke [Koniwa](https://github.com/koniwa/koniwa), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
- **Glasovi u uzorcima 01 i 02** su „Mei" (MMDAgent) i „NIT ATR503 M001", oba Nagoya Institute of Technology, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), obrađeni za ovaj projekat. U uzorku 01 tako je napravljen samo šapat 「見ろ」.
- **Muzika i efekti u prvom činu** su iz HeyGen kataloga. Muzika je tamo potpisana kao „Astral Generated Music" i napravljena je AI alatom. Pre prodaje ili javnog emitovanja treba proveriti njihove uslove.
- **„Tiha noć"** je melodija F. K. Grubera iz 1818. i javno je dobro. Muzička kutija je sintetizovana u skripti.
- **Slike** su napravljene AI alatima, a pokret je složen u skriptama.
