# Stanje razvoja · 07.12.2026. · development

Cilj je grupni upis istorijskih dodela vozača iz pripremljenog Excela.

Implementirana je lokalna aplikacija za Windows sa XLSX uvozom, šablonom, AI promptom, mapiranjem tačnih naziva, proverom plana, potvrdom grupnog upisa, proverom oba događaja, CSV izvozom i odjavom. Polazna razvojna revizija je 86d9e19. Prethodna zasebna HTML aplikacija nije dostupna za poređenje.

Prošlo je sedam automatizovanih testova sa stvarnim probnim XLSX fajlovima i simuliranim API-jem. Pokrivene su sezonske razlike i prelazi sata, zaglavlja, preklapanja, postojeći i delimični upis i obrada sesije. Provera sintakse app.py i engine.py je prošla.

Grafički test nije mogao da se izvrši jer okruženje nema dostupan ekran. Prethodni pokušaj testa JS komponente takođe nije izvršen zbog nedostupnog Chromium-a. Lokalni desktop ekran koristi isti tekst prompta. Nisu proverene stvarne dozvole, trajanje čitanja istorije, Windows pokretač i upis na živom Wialon nalogu.

Sledeće: Windows provera i jedna odobrena testna dodela sa nezavisnom proverom u istoriji. Upoznati operatera sa mogućim delimičnim upisom kod timeout-a. Nije produkciono objavljeno.
