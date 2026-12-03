# TirocinioRadar

Trova il tirocinio giusto partendo dal tuo CV. TirocinioRadar funziona dentro
[Claude Code](https://claude.com/claude-code):
1. legge il tuo curriculum;
2. ti fa poche domande (che tirocinio cerchi, dove, in quali ambiti);
3. cerca e verifica organizzazioni adatte e le ordina con un punteggio motivato;
4. prepara per ognuna una scheda, un CV adattato, l'email di presentazione e la bozza pronta da aprire nel tuo
   programma di posta.

**Non invia mai niente.** Prepara bozze e compila moduli fermandosi prima dell'invio: l'invio resta sempre tuo.
**Non inventa niente.** Ogni fatto su di te viene dal tuo CV e ogni fatto su un'organizzazione ha una fonte con la
data. Alcuni script Python controllano CV ed email prima che tu li veda.

I tuoi dati (CV, profilo, tracker, candidature) restano sul tuo computer, nella cartella `dati/`, che è esclusa da
git. Durante l'uso, però, il loro contenuto passa da Claude come in qualsiasi conversazione.

## Cosa serve

- Claude Code (app desktop, scheda Code, o da terminale) con un piano che lo includa.
- Python 3.9 o successivo e tre librerie:
  ```bash
  python3 -m pip install --user -r requirements.txt
  ```
- Il tuo CV in PDF, DOCX, Markdown o testo. Un PDF scansionato (un'immagine) non si legge: esportalo da Word o
  Google Docs.

## Come si comincia

1. Scarica il progetto:
   ```bash
   git clone https://github.com/matolahub/TirocinioRadar.git
   ```
2. Metti il tuo CV nella cartella `dati/` (creala se non c'è).
3. Apri la cartella in Claude Code e scrivi **`inizia`**.

Claude estrae il testo del CV, lo trasforma nel tuo **CV master** (`dati/cv-master.md`, l'unica fonte dei fatti su
di te), ti propone gli ambiti che il tuo percorso giustifica e ti fa le domande. Alla fine scrive il tuo **profilo**
(`dati/profilo.json`): tipo di tirocinio, zone con i loro punti, ambiti con il loro peso, ricerche da fare,
preferenze e tono delle email. Puoi cambiarlo quando vuoi, a mano o scrivendo "cambia le zone", "aggiungi
l'ambito ...".

In `esempio/` trovi un CV, un profilo e un'email di una persona inventata, per vedere il formato.

## Come si usa

- **`cerca organizzazioni`**: cerca, verifica, assegna il punteggio ed elimina i duplicati. Ti dà un elenco con
  il punteggio di ognuna e la riga che lo spiega.
- **`prepara 5 candidature`**: fa tutta la catena per le migliori 5:
  - scheda dell'organizzazione;
  - CV adattato in PDF di una pagina;
  - email e bozza `.eml` con il CV allegato;
  - controlli, poi moduli web compilati fino a prima dell'invio;
  - tracker aggiornato e un riepilogo unico: cosa inviare, cosa rivedere, cosa manca.
- **`candidami a <organizzazione>`**: lo stesso, per una sola.
- **`inviata <organizzazione>`**: segna la candidatura come inviata e calcola la data del follow-up.
- **`controlla`**: follow-up scaduti con le bozze di sollecito, risposte arrivate (se colleghi la posta),
  promemoria.
- **`ho un colloquio con <organizzazione>`**: domande probabili legate a quella realtà e ai tuoi ambiti, con le
  tracce di risposta e le fonti.

### Il tracker

Tutto finisce in `dati/tracker.xlsx`, con due fogli: Organizzazioni e Candidature. Lo stato è colorato e il
punteggio ha la sua barra. A ogni modifica si rigenera anche `dati/tracker.html`: aprilo con un doppio clic per
vedere organizzazioni e candidature in una pagina sola, con i follow-up scaduti in evidenza. Per rigenerarlo a mano:
`python3 scripts/tracker.py vista dati/tracker.xlsx`.

### I punteggi

Da 0 a 100, sempre con una riga che li spiega:
- interesse delle attività rispetto ai tuoi ambiti, fino a 45;
- struttura e qualità formativa, fino a 30;
- probabilità che accolga tirocinanti, fino a 15;
- distanza secondo le tue zone, fino a 10;
- meno le penalità (le cose che vuoi evitare, l'ambito usato solo come etichetta, il canale sconosciuto).

Le organizzazioni sopra la soglia del profilo (70 se non la cambi) vanno in coda, le altre in riserva.
Dettagli in [`.claude/skills/tirocinioradar/references/ricerca.md`](.claude/skills/tirocinioradar/references/ricerca.md).

### Le bozze email

Ogni candidatura ha `bozza.eml` con il CV allegato: con un doppio clic si apre nel programma di posta.
L'intestazione `X-Unsent` chiede di aprirla come messaggio da inviare. Outlook per Windows lo fa; altri programmi
possono aprirla come messaggio ricevuto, e allora usa Inoltra o "Modifica come nuovo".
Lo stile segue `dati/esempio-email.md`: metti lì una tua email vera per dare a tutte il tuo tono.

## Dove stanno le cose

```
.claude/skills/tirocinioradar-inizia/     "inizia": dal CV al profilo, con le domande
.claude/skills/tirocinioradar/            "cerca" e "prepara N candidature" (+ references/)
.claude/skills/tirocinioradar-controlla/  "controlla": follow-up, risposte, colloqui
scripts/                                  estrazione del CV, tracker e sua vista HTML, controlli, CV in PDF, bozze .eml, robots.txt
esempio/                                  CV, profilo ed email di una persona inventata
tests/                                    test degli script
dati/                                     I TUOI DATI, fuori da git
```

## I controlli automatici

- **CV master** (`check_master.py`): segnala ogni parola di liste e voci, termine o numero che non è nel CV
  originale né nelle risposte che hai dato.
- **CV adattato** (`check_cv.py`): niente voci, date, luoghi o competenze che non siano nel master; contatti e nota
  privacy intatti; PDF di una pagina.
- **Email** (`check_email.py`): niente elenchi, Markdown, frasi fatte, trattini lunghi, emoji, caratteri invisibili;
  80-230 parole; l'organizzazione nominata e un motivo concreto; nessun fatto che non venga dal CV, dal profilo o
  dalla scheda dell'organizzazione.

```bash
python3 -m pytest -q
```

## Limiti voluti

- Nessun invio di email o moduli, nessun consenso, account, password o CAPTCHA.
- Niente LinkedIn e niente scraping; robots.txt controllato prima di aprire una pagina.
- Dei referenti si salvano solo nome e ruolo professionali pubblicati da fonti ufficiali, con fonte e data.
- Nessun fatto su di te che non sia nel CV master.

Sei responsabile di ciò che invii: rileggi sempre bozze e moduli prima di mandarli.

## Licenza

MIT, vedi [LICENSE](LICENSE). Alcune parti vengono da
[AutoInternshipClaude](https://github.com/pqthangv/AutoInternshipClaude) (MIT): vedi
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
