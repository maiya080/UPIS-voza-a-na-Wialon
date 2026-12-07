# Almaks · Dodela vozača u pregledaču

Preuzmi Almaks_Dodela_vozaca.html i otvori ga u Chrome-u ili Edge-u. Šablon i AI prompt nalaze se u samoj aplikaciji. Učitavanje Excela radi lokalno. Za prijavu i istoriju potreban je internet. Ako prijavu blokira politika pregledača za lokalne fajlove, otvori odeljak „Pokretanje za API vezu“. Sačuvaj ponuđeni Windows pokretač pored HTML fajla i pokreni ga. Isti HTML tada se otvara preko lokalne adrese, a API koristi Wialon komunikacioni okvir. Pri postavljanju na interni web server dovoljan je HTML fajl.

## Prethodna desktop verzija

Lokalna Windows aplikacija za uvoz završenih smena iz Excela, pregled plana, grupni upis istorijskih dodela i proveru upisanih događaja u Wialon Hostingu.

## Pokretanje

Raspakuj ceo ZIP u direktorijum u koji možeš da pišeš. Potreban je Python 3.10 ili noviji za Windows, sa Tcl/Tk i Python Launcher-om. Otvori Pokreni.cmd. Prvi put pokretač preuzima zavisnosti u lokalni direktorijum .venv. Za ručno pokretanje u pripremljenom Python okruženju instaliraj requirements.txt i pokreni python app.py.

Aplikacija komunicira preko HTTPS sa standardnim Hosting endpointom. Ako kolega koristi drugi pouzdan Hosting endpoint, pre pokretanja može postaviti promenljivu okruženja WIALON_API_URL na njegovu kompletnu HTTPS API adresu. Token se unosi pri prijavi. Sesija se čuva u memoriji procesa. Dugme Odjava završava je na serveru.

## Nalog i vreme

Potreban je korisnik sa pristupom svim relevantnim resursima, pravom pregleda vozila, pravima za pregled i uređivanje vozača na resursu i pravom za zahtevanje izveštaja i poruka. Opseg tokena mora dozvoljavati korišćene operacije. Istorija van dostupnih resursa ne može se proveriti. Tokom upisa jedan operater treba da uređuje taj raspored. Dodela i odjava su dva odvojena API poziva.

Izaberi vremensku zonu u kojoj je napravljen raspored. Podrazumevana je Europe/Belgrade. Za isti prikaz u Wialonu korisnik treba da ima odgovarajuću zonu i pravilo letnjeg vremena. Izgled datuma u Wialonu može biti drugačiji od formata u Excelu.

## Rad

1. Otvori Sablon.xlsx ili u aplikaciji izaberi „Uputstvo i AI prompt“, pa „Kopiraj AI prompt“. Svaki red predstavlja jednu dodelu. Prvi list mora imati četiri jedinstvena zaglavlja: Vozilo, Vozač, Početak dodele i Kraj dodele. Redosled je slobodan. Upotrebi tačne nazive iz sistema. Datumi mogu biti Excel datumi sa vremenom ili tekst DD.MM.GGGG HH:MM:SS.
2. Podesi zonu i učitaj fajl. Poveži nalog tokenom. Klikni „Proveri plan“ za čitanje dostupnih vozila, vozača i istorije. Ovaj korak samo čita podatke.
3. Pregledaj svaki status. Klik na „Upiši spremne“ prikazuje broj intervala za potvrdu. Samo redovi sa statusom „Spremno“ ulaze u upis. Istorija se ponovo čita pre svakog intervala, zatim se proveravaju upisana dodela i odjava. Zeleni signal API poziva sam po sebi ne potvrđuje interval.
4. Ako obrada stane, izvezi pregled, proveri istoriju spornog reda i ponovo klikni „Proveri plan“. Posle prekida je moguć delimično upisan interval. Redovi koji su ostali „Spremno“ čekaju obradu. Potpuno identični već upisani intervali se preskaču.
5. Po završetku izvezi pregled ako je potreban i izaberi „Odjava“.

Intervali koji dele istu graničnu sekundu za isto vozilo ili vozača izdvajaju se za proveru zato što bi dva događaja imala isti timestamp. Dvosmisleni i nepostojeći lokalni sati pri promeni sata takođe zahtevaju proveru. Ograničenja uvoza su 10.000 redova i 32 MB raspakovanog sadržaja.

## Provera pre operativnog korišćenja

Pokreni python -m unittest -v. Na Windows računaru proveri pokretač, prikaz i kopiranje prompta. Na odobrenom testnom nalogu prvo proveri prava i pregled, zatim upiši jedan završen probni interval i proveri oba vremena u istoriji. Ponovni pregled istog fajla treba da prikaže „Već upisano“. Posebno proveri obim dostupne istorije i trajanje čitanja na ciljnom nalogu.
