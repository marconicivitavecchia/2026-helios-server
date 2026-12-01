# Personalizzazioni Helios per l'IIS Marconi

Checklist di lavoro. Branch: `marconi` (fork di `benadida/helios-server`, remote `upstream`).
Aggiornare questo file a ogni passo e committarlo insieme alle modifiche.

## Fatto

- [x] Fork, branch `marconi`, remote `upstream`
- [x] Fuso orario: riportato a `UTC` (Helios lavora in UTC; con `Europe/Rome` falliva un test e i timestamp automatici risultavano sfasati)
- [x] `HELIOS_ADMIN_ONLY` configurabile da ambiente (creazione elezioni riservata agli admin)
- [x] Server `helios` (10.110.0.3): PostgreSQL, gunicorn, `db_worker`, nginx, haproxy davanti
- [x] Accesso admin con Google, email via SMTP Google, amministratori configurati
- [x] Prova di voto riuscita con votanti `password` e con votanti `google`

## 0. Ambiente locale sul Mac

- [X] `.env` locale (creato, escluso da git) e avvio con `uv run --env-file .env ...`
- [X] Provato il login con `devlogin` e un'elezione demo in locale
- [ ] (facoltativo) Email di prova via SMTP Google con una password per le app separata

## 1. Rimuovere "To stop receiving all emails from Helios"

- [x] Togliere il blocco dai 5 template email (`info_body`, `result_body`, `vote_body`, `simple_body`, `password_resend_body`)
- [x] Togliere da `helios/tasks.py` il calcolo del link di disiscrizione, se non serve piu
- [x] Adeguare il test in `helios/tests.py` che cerca quel testo
- [x] Pagine `/optout/` e `/optin/` lasciate com'erano (non piu linkate dalle email), per ridurre i conflitti con upstream
- [x] Test: 337 test OK (1 saltato) in un ambiente pulito
- [X] Commit, push, deploy sul server

## 2. Nuova logica di voto: una lista + fino a 1 o 2 preferenze della stessa lista

Dati di progetto (30/11/2026): fino a 4 liste, fino a circa 10 candidati per lista, fino a 2 preferenze
della stessa lista. Con il metodo "tutte le combinazioni" sono al massimo 1+10+45 = 56 risposte per lista,
cioe 224 risposte in totale: da qui la prova di prestazioni. Nessuna urgenza (prossime elezioni tra mesi).

- [x] Decisioni di progetto: una lista + fino a N (1-3) preferenze della stessa lista; scheda bianca e sola lista valide
- [x] Prova di prestazioni con 224 risposte (4 liste x 10 candidati, 2 preferenze), 30/11/2026, su PC (Chromium, 2 vCPU):
      cifratura nel seggio ~19 s (5 risposte: 1,3 s; 44 risposte: 4,9 s), scheda ~0,9 MB,
      verifica sul server ~11 s di CPU per scheda (44 risposte: 2,2 s), spoglio e decifrazione ~2 s
- [x] Prova da telefono con `crea_elezione_prova.py` (non committare quel file), 30/11/2026, cifratura nel seggio:
      224 risposte (4x10): Pixel 6a 20 s, Samsung SM-A202F 100 s;
      148 risposte (4x8): Pixel 6a 9 s, Samsung SM-A202F 67 s;
      88 risposte (4x6): Pixel 6a 6 s, Samsung SM-A202F 40 s
- [x] Decisione: strada delle combinazioni (nessuna modifica alla crittografia), massimo 300 risposte per domanda
- [x] Modello dati / tipo di domanda (`helios/list_preferences.py`, campo `list_preferences` nella domanda; il salvataggio rifiuta domande non coerenti)
- [x] Interfaccia amministratore: pagina "Aggiungi o modifica una domanda con liste e preferenze" (`/helios/elections/<uuid>/list_question`)
- [x] Seggio di voto (`heliosbooth`): scelta lista (radio) + preferenze (caselle limitate), scheda bianca, ripristino cambiando idea
- [ ] Verifica della scheda (`heliosverifier`): usa le etichette delle risposte ("Lista A: Anna e Carla"), da provare a mano
- [x] Risultati: voti di lista e preferenze per candidato (nessuna assegnazione dei seggi, solo conteggi)
- [x] Test automatici: `helios/test_list_preferences.py` (45 test); suite completa 382 test OK (1 saltato)
- [x] Prova nel browser (Chromium): lista+2 preferenze, sola lista, cambio lista, scheda bianca, ritorno dalla revisione; verifica e spoglio sul server corretti
- [X] Commit, push, deploy e prova sul server vero (anche da telefono)
- [x] Testi del seggio e dell'interfaccia lista in italiano

## 3. Traduzione in italiano

Registro scelto: "tu", diretto e semplice. Glossario: trustee = scrutatore, ballot = scheda, ballot tracker = codice di tracciamento della scheda, Ballot Tracking Center = Registro delle schede, fingerprint = impronta.

- [x] Percorso del votante: email, login, seggio, conferma voto, pagina elezione, risultati
- [x] Verificatore e pagina di verifica scheda
- [x] Area amministratore: elezioni, domande, votanti, scrutatori, spoglio, statistiche
- [x] Pagine statiche: about, faq, privacy, docs, 404, 500 (la privacy e la FAQ sono quelle del progetto Helios originale: valutare un'informativa della scuola)
- [x] Messaggi in Python (views, forms, models, errori, email di sistema)
- [x] `LANGUAGE_CODE = 'it'` e formato delle date
- [x] Test adeguati ai testi italiani (382 test, tutti verdi)
- [x] Controllo nel browser: cabina di voto e pagine amministrative, nessun errore JavaScript
- [X] Commit, push, deploy; dopo il deploy fare un ricaricamento forzato del browser (la cabina usa file in cache)
- [ ] Rilettura dei testi con occhi umani su una elezione di prova (refusi, tono)
- Lasciate in inglese di proposito: etichette del tipo di elezione nel modello (evita migrazioni), messaggi interni per sviluppatori (eccezioni, log)

## 4. Prima delle votazioni

- [ ] Prova su dispositivi reali (telefono, tablet, PC del laboratorio)
- [ ] Backup del database, tag git della versione, niente piu modifiche

## 5. FIXME & TODO

- [ ] FIXME: Nella mail, in <VOTER_NAME>, compare l'indirizzo email invece del nome
- [ ] FIXME: Se possibile rendere più chiaro nella schermata di `election_cast_confirm.html` che bisogna loggarsi, con il grassetto o magari aggiornando il logo di Google (è quello vecchio)
- [ ] TODO: Mettere in questo repo un testo email simple e altre istruzioni utili durante le elezioni
