# Automatski nastavak grupnog upisa · 07.12.2026.

Pri ručnom ponavljanju korisnik vidi potvrđene redove. Uzrok ponašanja na živom nalogu nije potvrđen. Grupni upis sada koristi isti kraj vremenskog opsega kao Proveri plan i kod nepotvrđenih granica čita istoriju do pet puta. Nema dodatnih pokušaja pisanja. Simulirani test writePlan pokrio je dva uzastopna reda sa zakašnjenjem istorije, izostalu odjavu sa zaustavljanjem i preskakanje već upisanog prvog intervala. Živi grupni upis ovom verzijom nije izvršen.

# Provera posle upisa · 07.12.2026.

Na korisničkom snimku red 2 je već upisan, a obrada je stala na redu 3 posle odgovora na oba zahteva. Stvarni događaji za taj red nisu dostupni u snimku. Čitanje sada traži i narednu sekundu, dok poređenje i dalje završava tačno na kraju intervala. Posle neusaglašenosti jednom se ponavlja samo čitanje, a status navodi da li su pronađeni dodela i odjava. Četiri simulirane provere obuhvataju potvrđen interval, kasnije vidljivu odjavu, izostalu odjavu i oba izostala događaja. Na korisničkom nalogu nije vršen dodatni upis.

# Dijagnostika prijave · 07.12.2026.

Verzija 364f66b proverava /health posle greške lokalnog zahteva. Dugme za rezervnu prijavu koristi zvanični Wialon komunikacioni okvir. Parsiranje parametara u PowerShell pokretaču koristi IndexOf umesto preopterećenog Split. Pokretač vraća HTTP 500 pri internoj grešci. Provereni su odgovor /health i prijava sa namerno nevažećim tokenom kroz Chromium i PowerShell 7 do stvarnog Hosting API-ja. Rezultat je greška 4 WRONG_TOKEN_LENGTH. Uzrok na konkretnom Windows računaru nije potvrđen. Prijava na korisnički nalog i upis nisu izvršeni.

# Prijava preko lokalnog pokretača · 07.12.2026.

HTML i Otvori_Almaks.cmd (3c4b7ad) koriste lokalnu HTTP adresu i kontrolisan server-side POST do Hosting endpointa. Excel ostaje u pregledaču. Kod pokretača ograničava adresu slušanja, Host, Origin, zaglavlje aplikacije, veličinu zahteva i dostupne metode. U Chromium-u sa lokalnim PowerShell 7 procesom i stvarnim Wialon API-jem probna prijava sa namerno nevažećim tokenom vratila je HTTP 200 i API kod 4 (WRONG_TOKEN_LENGTH). Prijava sa važećim tokenom, upis i dvoklik na Windowsu ostaju za proveru na ciljnoj mašini.

# HTML aplikacija · 07.12.2026. · development

Revizija aplikacije ae8af9f sadrži jedan HTML, ugrađen SheetJS 0.20.3, Excel šablon i prompt. U Chromium-u je testirano otvaranje lokalnog fajla, učitavanje pravog XLSX, prepoznavanje dvosmislenog vremena i akcija kopiranja. Simulirani API je prošao prijavu, pregled, upis obe granice, ponovnu proveru već upisanog intervala i odjavu. Isti scenario prošao je kroz zvanični Wialon post.html u dva browser origin-a sa simuliranim API odgovorima. Prethodni pokušaj testa tog scenarija imao je pogrešan tip odgovora u simulatoru, što je ispravljeno u testu. Potvrđen je identičan Git blob lokalnog HTML-a i razvojne grane.

Sledeće: proveriti pokretač na ciljnom Windows računaru i pristup, prava i jedan interval na odobrenom testnom nalogu. Pravi token i produkcioni upis nisu korišćeni.

# Stanje razvoja · 07.12.2026. · development

Cilj je grupni upis istorijskih dodela vozača iz pripremljenog Excela.

Implementirana je lokalna aplikacija za Windows sa XLSX uvozom, šablonom, AI promptom, mapiranjem tačnih naziva, proverom plana, potvrdom grupnog upisa, proverom oba događaja, CSV izvozom i odjavom. Polazna razvojna revizija je 86d9e19. Prethodna zasebna HTML aplikacija nije dostupna za poređenje.

Prošlo je sedam automatizovanih testova sa stvarnim probnim XLSX fajlovima i simuliranim API-jem. Pokrivene su sezonske razlike i prelazi sata, zaglavlja, preklapanja, postojeći i delimični upis i obrada sesije. Provera sintakse app.py i engine.py je prošla.

Grafički test nije mogao da se izvrši jer okruženje nema dostupan ekran. Prethodni pokušaj testa JS komponente takođe nije izvršen zbog nedostupnog Chromium-a. Lokalni desktop ekran koristi isti tekst prompta. Nisu proverene stvarne dozvole, trajanje čitanja istorije, Windows pokretač i upis na živom Wialon nalogu.

Sledeće: Windows provera i jedna odobrena testna dodela sa nezavisnom proverom u istoriji. Upoznati operatera sa mogućim delimičnim upisom kod timeout-a. Nije produkciono objavljeno.
