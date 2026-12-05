**RupAI – Uočavanje Putnih oštećenja uz AI**
Inteligentni sistemi 2026/27, Elektronski fakultet u Nišu · Faza 2: Definisanje problema · 05.12.2026.
Tim: Nikola Begović (2396), Jovan Banković (2377)

---

## 1. Problem

Udarne rupe i pukotine na kolovozu oštećuju vozila i izazivaju nezgode. Najviše ih nastaje posle zime, kada se voda u pukotinama naizmenično smrzava i odmrzava, a nadležne službe za njih saznaju sporo:

- obilazak terena je skup i obavlja se povremeno;
- prijave građana su neujednačene, često bez tačne lokacije, fotografije i procene ozbiljnosti;
- bez ažurne slike stanja ulica popravke se ne raspoređuju po ozbiljnosti oštećenja i važnosti ulice.

**Ideja:** telefon u vozilu postaje senzor. Tokom obične vožnje snima put i beleži GPS poziciju i potrese (akcelerometar). Sistem na snimku prepoznaje oštećenja, potvrđuje ih i locira pomoću senzora, spaja nalaze iz više vožnji, boduje ih po ozbiljnosti i za najozbiljnija sam pravi prijavu nadležnima. Rezultat je veb mapa grada sa listom „šta prvo popraviti“.

## 2. Ciljne grupe korisnika

| Grupa | Ko | Šta dobija | Uloga u sistemu |
|---|---|---|---|
| **Primarni korisnik** | Služba za održavanje gradskih puteva (javno komunalno preduzeće, gradska uprava) | Ažurnu mapu oštećenja, listu prioriteta, gotove (i automatske) prijave | Koristi veb aplikaciju i menja statuse oštećenja (prijavljeno → u popravci → popravljeno) |
| **Izvor podataka** | Vozači koji svakodnevno prelaze grad: taksi, dostava, gradski prevoz, komunalna vozila, volonteri | Manje štete na vozilu na duži rok i osećaj doprinosa | Telefon u držaču snima vožnju preko veb stranice, bez instaliranja aplikacije |
| **Sekundarni korisnici** | Građani, biciklisti, vozači trotineta, lokalna samouprava, mediji | Uvid u stanje ulica i transparentnost održavanja | Pregled mape (samo čitanje) |

**Korisničke priče**
- Kao **dispečer službe održavanja**, želim listu oštećenja sortiranu po prioritetu, da bih ekipe slao tamo gde je najpotrebnije.
- Kao **dispečer**, želim da sistem sam napravi prijavu sa lokacijom, fotografijom i ocenom kad je oštećenje ozbiljno i potvrđeno, a da za ostala prijavu dobijem jednim klikom.
- Kao **dispečer**, želim da označim da je oštećenje popravljeno ili da je detekcija lažna, da mapa ostane tačna.
- Kao **rukovodilac**, želim da filtriram oštećenja po opštini i ozbiljnosti, da vidim gde je stanje najgore.
- Kao **vozač-volonter**, želim samo da vozim, a da se snimak sam obradi i nalazi ucrtaju na mapu.
- Kao **građanin**, želim da vidim da li je rupa u mojoj ulici već evidentirana.

## 3. Osnovne funkcionalnosti (bez AI)

- Snimanje vožnje telefonom u browser-u (video + GPS + akcelerometar) i automatsko slanje na server; alternativno, otpremanje gotovog snimka.
- Praćenje obrade vožnje i pregled vožnji (ruta na mapi, nalazi duž rute).
- Mapa oštećenja sa filterima (vrsta, ozbiljnost, status, opština) i lista prioriteta.
- Detalj oštećenja: fotografija sa označenim oštećenjem, lokacija, istorija nalaza.
- Upravljanje statusom: novo → prijavljeno → u popravci → popravljeno / odbačeno.
- Prijava nadležnima po šablonu (jednim klikom), uz kopiranje i preuzimanje teksta.

## 4. AI funkcionalnosti

| # | Funkcionalnost | AI tehnika | Zašto je AI potreban |
|---|---|---|---|
| 1 | **Prepoznavanje oštećenja na snimku** (udarna rupa i tri vrste pukotina) | Detekcija objekata konvolucionom mrežom (YOLO), dotreniranom na javnom skupu slika oštećenja puteva | Ručni pregled sati snimaka nije izvodljiv |
| 2 | **Potvrda i lociranje nalaza** | Fuzija senzora: kamera + GPS + akcelerometar; detekcija udara u signalu | Kamera sama greši (senke, fleke, šahtovi, zakrpe); udar koji vozilo oseti kad pređe preko rupe je nezavisna potvrda i daje tačniju lokaciju |
| 3 | **Spajanje nalaza iz više vožnji** | Prostorno klasterovanje | Bez toga bi jedna rupa, viđena u više kadrova i vožnji, postala 20 tačaka na mapi |
| 4 | **Ocena ozbiljnosti, prioriteta i odluka o automatskoj prijavi** | Višekriterijumsko bodovanje (ekspertska pravila) i pravilo odlučivanja | Rangiranje kombinuje više nesigurnih signala (vrsta, veličina, jačina udara, broj potvrda, važnost ulice); sistem sam odlučuje šta je dovoljno ozbiljno **i** dovoljno pouzdano da se prijavi |

Kako to izgleda u jednoj vožnji:
1. Telefon snima put, a server iz snimka uzima nekoliko kadrova u sekundi i na svakom traži oštećenja.
2. Kamera vidi rupu nekoliko metara ispred vozila, pa se udar očekuje sekundu-dve kasnije. Ako ga akcelerometar zaista oseti, nalaz je **potvrđen**, a lokacija je mesto udara.
3. Ako na tom mestu (u krugu od oko 10 m) već postoji oštećenje iste vrste, nalaz se pripaja njemu; u suprotnom nastaje novo.
4. Svako oštećenje dobija ocenu ozbiljnosti 0–100 (vrsta, veličina na slici, jačina udara, broj vožnji), a prioritet se dobija kad se ocena pomnoži faktorom važnosti ulice.
5. Ako je oštećenje ozbiljno i potvrđeno (udarom ili sa bar dve vožnje), sistem sam pravi prijavu i označava ga kao „prijavljeno“.

## 5. Skica ekrana

![Skica glavnih ekrana: mapa, detalj oštećenja, vožnje, snimanje telefonom](img/skica-ekrana.svg)

*Slika 1. Mapa sa listom prioriteta, detalj oštećenja sa prijavom, vožnje i snimanje telefonom (podaci su ilustrativni).*

## 6. Scenario demonstracije (cilj MVP-a)

1. Mapa Niša sa oštećenjima i listom prioriteta.
2. Otpremanje snimka vožnje → praćenje obrade → nova oštećenja se pojavljuju na mapi.
3. Druga vožnja iste ulice → ista oštećenja dobijaju potvrdu, bez duplikata, a ocena raste.
4. Poređenje sa ručno popisanim rupama sa snimka: koliko je sistem našao, koliko je propustio i koliko je lažnih.
5. Detalj oštećenja sa kadrom, udarom i ocenom; automatski napravljena prijava za ozbiljno oštećenje i ručna prijava jednim klikom za manje ozbiljno.
6. Uživo: snimanje kratke vožnje telefonom i njena obrada.

## 7. Van opsega MVP-a

- **Nativna mobilna aplikacija** i snimanje u pozadini: snima se preko browser-a, koji daje kameru i senzore bez instalacije.
- **Detekcija u realnom vremenu na telefonu**: snimak se obrađuje naknadno na serveru.
- **Korisnički nalozi i uloge.**
- **Stvarno slanje prijava** i integracija sa gradskim sistemima: prijava se pravi i čuva, a šalje se ručno.
- **LLM asistent** za pitanja o stanju ulica na prirodnom jeziku: prijava ima fiksnu formu, pa je šablon pouzdaniji, besplatan i ne izmišlja podatke. Asistent je predviđen za dalji rad.
- **Merenje dubine rupe** i **stvarni podaci o saobraćaju**: umesto dubine koristimo veličinu na slici i jačinu udara, a umesto prometnosti tip puta iz OpenStreetMap-a.
