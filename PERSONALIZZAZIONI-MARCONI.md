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

- [ ] `.env` locale (creato, escluso da git) e avvio con `uv run --env-file .env ...`
- [ ] Provato il login con `devlogin` e un'elezione demo in locale
- [ ] (facoltativo) Email di prova via SMTP Google con una password per le app separata

## 1. Rimuovere "To stop receiving all emails from Helios"

- [x] Togliere il blocco dai 5 template email (`info_body`, `result_body`, `vote_body`, `simple_body`, `password_resend_body`)
- [x] Togliere da `helios/tasks.py` il calcolo del link di disiscrizione, se non serve piu
- [x] Adeguare il test in `helios/tests.py` che cerca quel testo
- [x] Pagine `/optout/` e `/optin/` lasciate com'erano (non piu linkate dalle email), per ridurre i conflitti con upstream
- [x] Test: 337 test OK (1 saltato) in un ambiente pulito
- [ ] Commit, push, deploy sul server

## 2. Nuova logica di voto: una lista + fino a 1 o 2 preferenze della stessa lista

Dati di progetto (30/11/2026): fino a 4 liste, fino a circa 10 candidati per lista, fino a 2 preferenze
della stessa lista. Con il metodo "tutte le combinazioni" sono al massimo 1+10+45 = 56 risposte per lista,
cioe 224 risposte in totale: da qui la prova di prestazioni. Nessuna urgenza (prossime elezioni tra mesi).

- [ ] Decisioni di progetto (vedi domande aperte in chat)
- [ ] Prova di prestazioni del seggio con molte risposte (telefono incluso)
- [ ] Modello dati / tipo di domanda
- [ ] Interfaccia amministratore per definire liste e candidati
- [ ] Seggio di voto (`heliosbooth`)
- [ ] Verifica della scheda (`heliosverifier`, verifica singola scheda)
- [ ] Risultati: voti di lista e preferenze per candidato
- [ ] Test automatici
- [ ] Elezione demo completa (voto, spoglio, risultati)

## 3. Traduzione in italiano

- [ ] Percorso del votante: email, login, seggio, conferma voto, pagina elezione, risultati
- [ ] Verificatore e pagina di verifica scheda
- [ ] Area amministratore: elezioni, votanti, scrutatori (trustee), spoglio
- [ ] Pagine statiche: about, faq, privacy, docs
- [ ] Messaggi in Python (views, forms, errori)
- [ ] `LANGUAGE_CODE = 'it'` e formato delle date
- [ ] Adeguare i test che controllano testi in inglese

## 4. Prima delle votazioni

- [ ] Prova su dispositivi reali (telefono, tablet, PC del laboratorio)
- [ ] Backup del database, tag git della versione, niente piu modifiche
