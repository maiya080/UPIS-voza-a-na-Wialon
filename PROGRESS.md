# Stanje razvoja · 07.12.2026.

Cilj je uvoz rasporeda i provera dodela vozača preko Wialon Hosting API-ja.

Na grani development commit 64a3eed dodaje komponentu za pripremu Excela sa četiri zaglavlja, primerom i promptom za kopiranje. Prošla je proveru JavaScript sintakse. Test u pregledaču nije izvršen jer instalacija Chromium-a nema izvršni fajl. API upis nije testiran.

Sledeće: preuzeti aktuelni izvor postojeće aplikacije, proveriti njen parser, povezati komponentu na ekranu uvoza i proveriti stvarni XLSX. Za istorijske upise tumačiti lokalno vreme prema zoni rasporeda i pravilima letnjeg vremena za datum dodele. Proveriti nepostojeće i dvostruko lokalno vreme pri promeni sata.
