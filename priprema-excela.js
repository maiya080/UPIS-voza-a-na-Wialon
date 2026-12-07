// Uključiti kao lokalni script, pa postaviti <ff-priprema-excela> pored uvoza.
(() => {
  const columns = ['Vozilo', 'Vozač', 'Početak dodele', 'Kraj dodele'];
  const prompt = [
    'Od priložene tabele napravi Excel fajl (.xlsx) za uvoz dodela vozača. Vrati fajl za preuzimanje.',
    'Na prvom radnom listu stavi u prvi red ova četiri zaglavlja tačno kako su napisana: ' + columns.join(' | ') + '. Znak | ovde razdvaja nazive kolona.',
    'Svaki sledeći red predstavlja jednu dodelu jednog vozača jednom vozilu. Prepiši oznaku vozila i ime vozača tačno iz izvora, uključujući dijakritiku i vodeće nule.',
    'Početak i kraj upiši kao tekst u izvornom lokalnom vremenu, u formatu DD.MM.GGGG HH:MM:SS. Ne menjaj vremensku zonu i ne preračunavaj vreme u UTC. Ako izvor navodi sat i minut, upiši 00 za sekunde. Kraj mora biti posle početka.',
    'Koristi samo podatke iz izvora. Ako nedostaje podatak, datum ima dvosmislen redosled dana i meseca, podaci mešaju različite vremenske zone ili je interval dvosmislen, izdvoji broj izvornog reda i razlog u poruci uz fajl. Ne nagađaj i ne uključuj takav red u uvoz.',
    'Prijavi identične duplikate i preklapanja dodela istog vozila ili vozača u poruci uz fajl. Ne rešavaj ih samostalno. Bez formula, spojenih ćelija, naslova iznad zaglavlja i dodatnih kolona.',
  ].join('\n\n');

  class PripremaExcela extends HTMLElement {
    connectedCallback() {
      if (this.shadowRoot) return;
      const root = this.attachShadow({mode: 'open'});
      root.innerHTML = `
        <style>
          :host { display:block; font:inherit; color:inherit }
          details { padding:.8rem; border:1px solid currentColor; border-radius:.5rem }
          summary,button { cursor:pointer; font:inherit }
          textarea { display:block; width:100%; box-sizing:border-box; margin:.5rem 0; font:inherit }
          button { padding:.4rem .8rem }
        </style>
        <details>
          <summary>Kako pripremiti Excel za uvoz</summary>
          <p>Prvi red prvog lista sadrži zaglavlja. Svaki naredni red predstavlja jednu dodelu.</p>
          <p class="columns"></p>
          <p>Format datuma u fajlu je DD.MM.GGGG HH:MM:SS. Zadrži lokalno vreme iz izvora. Za upis je potrebna vremenska zona na koju se raspored odnosi.</p>
          <p>Primer reda sa izmišljenim podacima<br>BG TEST-01 | Ana Primer | 07.12.2026 08:00:00 | 07.12.2026 16:00:00</p>
          <label>Prompt za AI alat<textarea readonly rows="6"></textarea></label>
          <button type="button">Kopiraj prompt</button>
          <span role="status"></span>
        </details>`;
      root.querySelector('.columns').textContent = columns.join(' | ');
      const field = root.querySelector('textarea');
      field.value = prompt;
      const status = root.querySelector('[role=status]');
      root.querySelector('button').addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(prompt);
          status.textContent = 'Prompt je kopiran.';
        } catch {
          field.focus();
          field.select();
          status.textContent = 'Tekst je označen. Kopiraj ga pomoću Ctrl+C ili opcije Kopiraj.';
        }
      });
    }
  }
  if (!customElements.get('ff-priprema-excela')) customElements.define('ff-priprema-excela', PripremaExcela);
})();

