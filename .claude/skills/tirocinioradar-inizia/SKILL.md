---
name: tirocinioradar-inizia
description: "Configura TirocinioRadar partendo dal CV: estrae i fatti dal curriculum, propone ambiti e tipi di organizzazione adatti, fa poche domande (tipo di tirocinio, città, distanza, preferenze) e scrive cv-master.md e profilo.json. Usala quando dico \"inizia\", \"configura\", \"ecco il mio CV\", al primo avvio, o quando dati/profilo.json non esiste ancora."
---

# TirocinioRadar: inizia dal CV

Cartella del progetto come cartella di lavoro; comandi `python3 scripts/...`. Tutto ciò che scrivi va in `dati/`
(fuori da git). Valgono le regole di `.claude/skills/tirocinioradar/SKILL.md` ("Regole che valgono sempre").

Obiettivo: alla fine esistono `dati/cv-master.md`, `dati/profilo.json`, `dati/esempio-email.md` e
`dati/risposte.md`, e la persona sa cosa scrivere dopo ("cerca organizzazioni" o "prepara 5 candidature").

Se `dati/profilo.json` esiste già, chiedi se rifare tutto o cambiare solo qualcosa (e cambia solo quello).
Non sovrascrivere mai: sposta il file vecchio in `dati/_old/` con data e ora nel nome.

## 1. Il CV

1. Cerca un CV in `dati/` (`.pdf`, `.docx`, `.md`, `.txt`, escluso `cv-master.md`). Se non c'è, chiedi alla persona
   di metterlo in `dati/` o di indicarti il percorso. Non cercarlo altrove sul computer.
2. `python3 scripts/estrai_cv.py <cv> --out dati/cv-originale.txt`. Se risponde testo vuoto, dillo e chiedi un
   PDF esportato da Word o Google Docs, o il testo incollato.
3. Leggi `dati/cv-originale.txt` e scrivi `dati/cv-master.md` nel formato qui sotto. Copi i fatti, non li migliori:
   stesse voci, date, luoghi, competenze, lingue con il loro livello. Puoi solo riordinare, accorciare frasi lunghe e
   correggere refusi evidenti. Una data o un dato che manca resta `da verificare`. Niente competenze dedotte.

```
# Nome Cognome
titolo: <cosa sei oggi, per esempio "Studente di Economia">
sottotitolo: <i 2-3 ambiti in cui cerchi, dopo le domande>
email: <email del CV>
linkedin: <se c'è nel CV>

## Profilo
<3-4 righe, solo con fatti del CV>

## Esperienza
### Ruolo | mese anno – mese anno
Organizzazione, Città
- cosa hai fatto (dal CV)

## Istruzione
### Titolo di studio | anno – anno (o "in corso")
Ente, Città
- tesi, esami o progetti citati nel CV

## Aree di interesse
- ...
## Competenze
- ...
## Lingue
- Inglese (B2)
## Disponibilità
- <dalle risposte: periodo, ore, sede>

## Nota
Autorizzo il trattamento dei dati personali contenuti nel curriculum ai sensi del Regolamento (UE) 2016/679 e del D.Lgs. 196/2003.
```

   Le sezioni Aree di interesse, Competenze, Lingue e Disponibilità sono liste: il CV adattato potrà solo scegliere
   e riordinare i loro elementi, quindi scrivili completi. Se il CV originale ha già una nota privacy, usa quella.

## 2. Cosa cercare: proposte dal CV

Dal CV ricava, e tienile per le domande:
- **ambiti possibili** (4-6), ognuno legato a un fatto del CV (corso, tesi, esami, esperienze, competenze);
- **tipi di organizzazione** dove quegli ambiti si fanno davvero (per esempio studi di consulenza, uffici di una
  funzione aziendale, enti pubblici, laboratori universitari, startup, non profit);
- **città** che compaiono nel CV (residenza, università), da proporre come punto di partenza.

## 3. Le domande

Usa lo strumento AskUserQuestion: poche domande, con le tue proposte come opzioni (la persona può sempre scrivere
altro). Se lo strumento non c'è, falle in chat in un solo messaggio numerato. Due giri al massimo:

Primo giro:
1. **Che tirocinio cerchi?** curricolare (con ore richieste dal corso), extracurricolare, stage dopo la laurea,
   altro. Se curricolare, chiedi nella stessa risposta le ore e se serve la convenzione con l'università.
2. **Ambiti** (scelta multipla): le tue proposte del passo 2, nell'ordine in cui le ritieni più forti.
3. **Da dove parti e quanto lontano?** la città proposta; distanza: solo la mia città / fino a ~50 km / regione /
   anche da remoto.
4. **Quando?** periodo di inizio e disponibilità (tempo pieno o parziale).

Secondo giro (solo ciò che non sai già):
5. **Che tipo di realtà preferisci?** grandi aziende strutturate / studi e PMI / enti pubblici e ricerca / non importa.
6. **Cosa vuoi evitare?** (scelta multipla) mansioni solo amministrative, realtà senza un team dell'ambito,
   tirocini non retribuiti, sedi raggiungibili solo in auto.
7. **Tono delle email**: hai una tua email di presentazione da usare come modello? Se sì, incollala; se no, ne
   scrivi una tu con lo stile predefinito (cortese, semplice, 150-200 parole) e la mostri.

Scrivi le risposte, parola per parola, in `dati/risposte.md` con la data: sono una fonte valida per il CV master
(per esempio la disponibilità) e per il profilo.

## 4. Controllo del CV master

`python3 scripts/check_master.py dati/cv-master.md --originale dati/cv-originale.txt --risposte dati/risposte.md`.
Correggi tutto ciò che è sotto `fix`. Ogni voce di `review` è un fatto che non sta nel CV né nelle risposte:
toglilo, oppure chiedilo alla persona e, se lo conferma, aggiungilo a `dati/risposte.md`. Ripeti finché `ok`.

## 5. Il profilo

Scrivi `dati/profilo.json` partendo da `esempio/profilo.json` (stesse chiavi), con i dati della persona:
- `nome`, `email` dal CV; `firma`: nome e, se presente nel CV, il link LinkedIn.
- `situazione`, `universita`, `corso` dal CV.
- `tirocinio`: tipo, ore, periodo, `convenzione_universita` (true/false) dalle risposte.
- `base` e `zone`: la città di partenza e 2-4 zone in ordine di preferenza, ciascuna con i suoi `punti` per la
  distanza (la più vicina 10, poi a scendere; "da remoto" vale 6 se accettato). `remoto`: sì/no/ibrido.
- `ambiti`: quelli scelti, in ordine, ciascuno con `peso` (il primo 30, poi 28, 25, 20, 15) e `prove`: i fatti del
  CV che lo giustificano. `query`: 6-10 ricerche web in italiano, ambito × zona × tipo di organizzazione.
- `tipi_organizzazione`, `preferenze`, `da_evitare` dalle risposte; `non_e` se la persona ha chiarito cosa non è
  (per esempio "non studio Giurisprudenza").
- `stile_email`: apertura, chiusura, una `presentazione` in una frase con soli fatti del CV, `burocrazia` (la frase
  sugli aspetti amministrativi, se il tirocinio è curricolare), `cita_cv`: false (le esperienze stanno nel CV allegato).
- `followup_giorni` 14, `lotto_predefinito` 5, `soglia_in_coda` 70.

Poi `dati/esempio-email.md`: l'email della persona così com'è, o la tua bozza di esempio approvata.

## 6. Fine

(Il tracker `dati/tracker.xlsx` nasce da solo alla prima organizzazione aggiunta.)
Chiudi con un riepilogo breve: chi è (una riga), ambiti in ordine con il loro peso, zone, tipo di tirocinio,
cosa è rimasto `da verificare`, e i prossimi comandi: **"cerca organizzazioni"** per vedere le prime proposte
con il loro punteggio, **"prepara 5 candidature"** per andare fino alle bozze.
