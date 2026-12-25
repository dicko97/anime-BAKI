# Montaža prvog čina

Sve se crta u Pythonu, kadar po kadar, 24 sličice u sekundi, 1920×1080. Nijedno lice i nijedno telo se ne krivi: pokret nastaje samo zamenom crteža i pomeranjem slojeva ispred naslikane pozadine.

| Korak | Komanda | Rezultat |
|---|---|---|
| Pregled jednog kadra | `PROBA=1.9,4.6 python3 cin1_montaza.py a24` | `proba/a24.jpg`, sličice u zadatim sekundama |
| Slika | `python3 cin1_montaza.py` | `role/*.mkv` i `role/*.json` sa vremenima koraka, pucnjeva i ostalih događaja |
| Zvuk i titl | `python3 cin1_zvuk.py` | `miks.wav`, `titl.ass` |
| Film | `./cin1_sklop.sh glavni` | `cin1_bozicno_vece.mp4` |

Pre poslednjeg koraka kadrovi se spoje redom u `role/sve.mkv` (`ffmpeg -f concat -c copy`).

U `alat/`:

| Skripta | Šta radi |
|---|---|
| `govor.py`, `uloge.py` | Japanski glasovi (Kokoro-82M) i boja glasa za svaku ulogu |
| `vrhovi.py` | Sažima zvuk tako da ni posle sažimanja nijedan pucanj ne pređe −1 dB |
| `provera_filma.sh`, `bljesak2.py` | Broj sličica, glasnoća, vrh i broj bljeskova u sekundi u gotovom filmu |
| `meri_miks.py`, `pomak.py` | Odnos glasa prema pozadini i poklapanje zvuka sa slikom |
| `pregled.py`, `slicice.py` | Pregledne slike kadrova |

Crteži (`hd/`), snimljeni glasovi (`glas/`), muzika (`muz/`) i efekti (`sfx/`) nisu u repozitorijumu. Promptovi za sve crteže su u [`paket/05-promptovi.md`](../../paket/05-promptovi.md).
