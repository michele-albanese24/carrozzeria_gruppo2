# Come iniziare a lavorare (per ognuno di voi)

Da fare una volta sola sul proprio computer.

## 1. Installare i programmi

| Programma | Windows | Mac |
|---|---|---|
| **Python** 3.10 o successivo | da python.org; durante l'installazione spuntare **"Add python.exe to PATH"** | da python.org |
| **Git** | da git-scm.com (lasciare le opzioni predefinite) | nel Terminale scrivere `git --version`: se non c'è, il Mac propone di installarlo |
| **Visual Studio Code** (editor, consigliato) | da code.visualstudio.com | da code.visualstudio.com |

## 2. Presentarsi a Git (comandi visti a lezione)
Nel terminale (su Windows "Git Bash" o PowerShell, su Mac "Terminale"):
```
git config --global user.name "Nome Cognome"
git config --global user.email "email-usata-su-GitHub"
```

## 3. Scaricare il progetto
Accettare prima l'invito a collaborare arrivato per email da GitHub. Poi, nella cartella dove volete tenere il
progetto:
```
git clone <link copiato dal pulsante verde "Code" su GitHub>
cd carrozzeria
```
La prima volta che Git chiede di accedere a GitHub: su Windows di solito si apre il browser e basta accedere; su Mac
può chiedere un "token" al posto della password.

## 4. Creare l'ambiente Python del progetto
Un "ambiente virtuale" è una cartella `.venv` con le librerie solo di questo progetto.

**Windows (PowerShell):**
```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
Se PowerShell blocca `activate`, scrivere una volta `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e riprovare.

**Mac (Terminale):**
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
Ogni volta che riaprite il terminale, riattivate l'ambiente con il comando `activate` corrispondente.

## 5. La chiave di Gemini
Copiate il file `.env.example` in un nuovo file chiamato `.env` e scriveteci la chiave:
```
GEMINI_API_KEY=la-vostra-chiave
```
Il file `.env` **non va mai su GitHub** (è già nel `.gitignore`). La chiave non va scritta nel codice né mandata in chat.

## 6. Il proprio branch
```
git switch -c foto          (Michele)      ← -c crea il branch e ci si sposta
git switch -c gemini        (Giulio)
git switch -c preventivo    (Alessandro)
git push -u origin <nome-del-branch>
```
Dalla volta successiva basta `git switch <nome-del-branch>`.

## 7. Avviare l'app o la pagina di prova
```
streamlit run prova_foto.py        (o prova_gemini.py, prova_preventivo.py, e alla fine app.py)
```
Si apre il browser con l'app. Per fermarla: Ctrl+C nel terminale.

**Su Mac**: i file e le cartelle che iniziano con il punto (`.gitignore`, `.env`) sono nascosti nel
Finder. Per vederli: Cmd+Maiusc+punto.
