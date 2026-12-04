# Scaricare PDF da Moodle

Questo script Python visita una pagina Moodle autenticata e scarica i PDF
raggiungibili da quella pagina. Gestisce link diretti ai PDF, risorse Moodle di
tipo file/cartella e discussioni collegate nei forum. Non esplora automaticamente
tutte le sezioni del corso: scarica i file che riesce a raggiungere partendo
dall'URL fornito.

## Requisiti e installazione

Da Terminale:

```bash
cd ~
python3 -m venv .venv-moodle
source .venv-moodle/bin/activate
python -m pip install playwright
python -m playwright install chromium
```

## Avvio

Passa come argomento l'URL Moodle da cui iniziare:

```bash
cd ~
source .venv-moodle/bin/activate
python scarica_pdf_moodle.py "https://elearning.uniroma1.it/mod/forum/view.php?id=821858"
```

Si apre una finestra Chromium controllata dallo script. Accedi a Moodle nella
finestra, torna alla pagina indicata e attendi il caricamento; poi premi Invio
nel Terminale. Non inserire la password nello script o nella riga di comando.

## Dove finiscono i PDF

Per impostazione predefinita, i file vengono salvati nella cartella
`pdf_analisi1` sotto la directory corrente. Avviando il comando dopo `cd ~`,
il percorso è `~/pdf_analisi1` (ad esempio
`/Users/persicovincenzo/pdf_analisi1`).

Per scegliere un'altra cartella, usa `-o` o `--output`:

```bash
python scarica_pdf_moodle.py "URL_DEL_CORSO" --output ~/Documenti/Analisi1
```

Se nella cartella esiste già un file con lo stesso nome, lo script aggiunge un
numero al nuovo nome invece di sovrascriverlo.

## Sessione e limiti

Il profilo Chromium usato dallo script è conservato in
`~/.moodle-analisi1-playwright`, così in seguito potrebbe non essere necessario
effettuare di nuovo il login. È separato dal profilo del browser personale.

Lo script segue i link Moodle e i PDF sullo stesso host del link iniziale.
Per un forum, segue le discussioni collegate e le pagine dello stesso forum.
Non può scaricare file che non sono visibili all'account, né garantire di
trovare risorse nascoste dietro pagine o attività che non vengono raggiunte
seguendo questi link.
