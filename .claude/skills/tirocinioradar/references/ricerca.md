# Ricerca, verifica e punteggio

Leggi prima `dati/profilo.json`: tirocinio, base, zone, ambiti (con peso e prove), query, tipi di organizzazione,
preferenze, cose da evitare. Tutto ciò che segue si adatta a quei valori: non usare ambiti o zone che non ci sono.

## Dove cercare

Con WebSearch, query nella lingua del profilo, partendo da `query` del profilo e poi combinando
**ambito × zona × tipo di organizzazione**, per esempio:
- "<ambito> consulenza <città>", "<ambito> ufficio <funzione aziendale> azienda <città>",
- "tirocinio <tipo> <ambito> <città>", "stage <ambito>", "lavora con noi <ambito> <città>",
- grandi aziende della zona con una funzione dell'ambito (pagine carriere ufficiali),
- spin-off, laboratori e centri delle università della zona; enti pubblici (anche InPA per avvisi di tirocinio);
  non profit dell'ambito.
Se una query non dà niente di nuovo, cambiala: non ripetere la stessa ricerca.

Fonti buone: sito ufficiale dell'organizzazione (chi siamo, servizi, team, certificazioni, lavora con noi, contatti),
pagine dell'università, registri e albi pubblici, comunicati ufficiali, stampa locale o di settore. Non bastano:
directory di aziende generiche, recensioni, aggregatori di annunci copiati.
Non usare: linkedin.com, siti che vietano l'uso automatico. Portali di annunci: solo l'annuncio singolo trovato con
la ricerca, mai la navigazione dei risultati.

Prima di aprire una pagina con WebFetch: `python3 scripts/robots.py <url>`.

## Cosa verificare e salvare (per ogni organizzazione)

| Campo | Regola |
|---|---|
| nome | ragione sociale o nome come appare sul sito |
| citta, provincia, zona | sede operativa. Zona `Primaria` se è in una zona del profilo con almeno 8 punti, `Secondaria` se è in un'altra zona del profilo (o lavoro da remoto accettato), altrimenti `Fuori zona` |
| tipo_org | uno dei `tipi_organizzazione` del profilo, o una descrizione breve |
| sito | home page ufficiale |
| pertinenza | una o due frasi con i fatti che la rendono pertinente agli ambiti, presi dalle fonti |
| opportunita | Offerta se c'è un annuncio di tirocinio o stage aperto e pertinente (link in link_offerta), altrimenti Spontanea |
| canale, contatto | come candidarsi secondo il sito: email indicata per candidature o, in mancanza, email generale; modulo web (URL); portale. Altrimenti `Da verificare` |
| convenzione | solo se `tirocinio.convenzione_universita` è true: Sì solo con una fonte (elenco convenzioni dell'università, annuncio); se non trovi niente `Da verificare` |
| fonti | gli URL usati, separati da " ; " |
| verificato_il | data di oggi |

Un dato non verificabile si scrive `da verificare`, mai dedotto. L'email per candidarsi non si costruisce mai a
partire da un modello (nome.cognome@...).

## Punteggio (0-100) e la sua riga

Prima l'interesse delle attività, poi una struttura in cui imparare affiancati su progetti reali; la probabilità
di essere accolti e la distanza pesano meno. Somma i quattro blocchi, poi applica le penalità. Ogni punto deve
poggiare su un fatto delle fonti.

1. **Interesse delle attività (0-45)**. Base: il `peso` dell'ambito del profilo più forte che l'organizzazione
   documenta in concreto (servizi, team, progetti, annunci). Più 5 per ogni altro ambito del profilo documentato,
   fino a 45. Le parole chiave da sole non contano.
2. **Struttura e qualità formativa (0-30)**: team o funzione dell'ambito documentati (fino a 10); realtà strutturata
   con progetti reali e professionisti da affiancare (fino a 10); programma di stage, tutor o formazione per i
   giovani (fino a 10). Tieni conto di `preferenze` del profilo.
3. **Accoglienza (0-15)**: offerta di tirocinio aperta e pertinente 15; programma di stage documentato o offerte
   pertinenti recenti 10; nessun segnale 3.
4. **Distanza (0-10)**: i `punti` della zona del profilo in cui sta la sede; fuori zona 0.

Penalità: rientra in `da_evitare` del profilo −15 (o `Scartata` se è chiaramente così); ambito usato come etichetta
senza servizi, persone o progetti descritti −15; canale di candidatura `Da verificare` −5; cerca di solito un profilo
diverso dal mio (vedi `non_e` del profilo) −5; offerta aperta ma su attività fuori dai miei ambiti −5; tirocinio
curricolare e una fonte dice che non accolgono tirocinanti curricolari −10.

**Ottimo interesse**: punteggio ≥ `soglia_in_coda` del profilo (70 se manca), oppure interesse ≥ 40 con
struttura ≥ 20. Queste vanno `In coda`. Le altre verificate vanno in `Riserva`: restano nel tracker per dopo.

`punteggio_perche` è una riga sola, per esempio:
`80 = interesse 35 (team di controllo di gestione, reporting ESG) + struttura 25 (gruppo con 3 sedi, tutor) + accoglienza 10 + distanza 10; nessuna penalità`.

## Caso speciale

Un'organizzazione già contattata prima di usare TirocinioRadar va nel tracker come `Candidata` con una
candidatura `Inviata` e una nota: non va mai proposta di nuovo.
